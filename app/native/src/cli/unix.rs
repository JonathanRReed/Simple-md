use std::{
    fs,
    io::{self, Read},
    os::{
        fd::{AsRawFd, FromRawFd},
        unix::{
            ffi::OsStrExt,
            fs::{MetadataExt, OpenOptionsExt},
            net::UnixStream,
        },
    },
    path::{Path, PathBuf},
    time::{Duration, Instant},
};
pub fn runtime_dir() -> Result<PathBuf, String> {
    #[cfg(target_os = "macos")]
    let base = {
        // SAFETY: A null buffer and zero size request the required length.
        let length =
            unsafe { libc::confstr(libc::_CS_DARWIN_USER_TEMP_DIR, std::ptr::null_mut(), 0) };
        if length == 0 {
            return Err("Cannot locate per-user temporary directory".into());
        }
        let mut bytes = vec![0u8; length];
        // SAFETY: The buffer is writable for bytes.len() bytes.
        let written = unsafe {
            libc::confstr(
                libc::_CS_DARWIN_USER_TEMP_DIR,
                bytes.as_mut_ptr().cast(),
                bytes.len(),
            )
        };
        if written == 0 || written > bytes.len() {
            return Err("Cannot locate per-user temporary directory".into());
        }
        bytes.truncate(written - 1);
        use std::os::unix::ffi::OsStringExt;
        PathBuf::from(std::ffi::OsString::from_vec(bytes))
    };
    #[cfg(not(target_os = "macos"))]
    let base = std::env::var_os("XDG_RUNTIME_DIR")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .or_else(|| std::env::var_os("HOME").map(|p| PathBuf::from(p).join(".cache/simplemd-cli")))
        .ok_or("Cannot locate per-user runtime directory")?;
    Ok(base.join(format!("smd-{}", uid())))
}
fn uid() -> u32 {
    // SAFETY: geteuid has no arguments or caller-owned state.
    unsafe { libc::geteuid() }
}

#[derive(Debug)]
pub enum ConnectError {
    Absent(io::Error),
    Busy(io::Error),
    Invalid(String),
}

impl std::fmt::Display for ConnectError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Absent(error) => write!(f, "CLI endpoint unavailable: {error}"),
            Self::Busy(error) => write!(f, "CLI endpoint busy: {error}"),
            Self::Invalid(error) => write!(f, "Invalid CLI runtime: {error}"),
        }
    }
}

fn path_error(error: io::Error) -> ConnectError {
    match error.kind() {
        io::ErrorKind::NotFound => ConnectError::Absent(error),
        _ => ConnectError::Invalid(error.to_string()),
    }
}

fn socket_error(error: io::Error) -> ConnectError {
    match error.kind() {
        io::ErrorKind::ConnectionRefused => ConnectError::Absent(error),
        io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut => ConnectError::Busy(error),
        _ => path_error(error),
    }
}

pub fn validate_runtime(dir: &Path) -> Result<(), ConnectError> {
    let meta = fs::symlink_metadata(dir).map_err(path_error)?;
    if !meta.is_dir() || meta.uid() != uid() || meta.mode() & 0o777 != 0o700 {
        return Err(ConnectError::Invalid("Unsafe CLI runtime directory".into()));
    }
    Ok(())
}

pub fn read_state(dir: &Path) -> Result<(serde_json::Value, fs::Metadata), ConnectError> {
    let mut file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(dir.join("state.json"))
        .map_err(path_error)?;
    let meta = file.metadata().map_err(path_error)?;
    if !meta.is_file() || meta.uid() != uid() || meta.mode() & 0o777 != 0o600 || meta.len() > 4096 {
        return Err(ConnectError::Invalid("Unsafe CLI connection state".into()));
    }
    let mut bytes = vec![];
    file.by_ref()
        .take(4097)
        .read_to_end(&mut bytes)
        .map_err(path_error)?;
    if bytes.len() > 4096 {
        return Err(ConnectError::Invalid(
            "Oversize CLI connection state".into(),
        ));
    }
    let state = serde_json::from_slice(&bytes).map_err(|e| ConnectError::Invalid(e.to_string()))?;
    Ok((state, meta))
}

fn socket_address(path: &Path) -> Result<(libc::sockaddr_un, libc::socklen_t), ConnectError> {
    // SAFETY: sockaddr_un contains only integer scalars and an integer array.
    let mut address: libc::sockaddr_un = unsafe { std::mem::zeroed() };
    let bytes = path.as_os_str().as_bytes();
    let limit = address.sun_path.len() - 1;
    if bytes.len() > limit || bytes.contains(&0) {
        return Err(ConnectError::Invalid(format!(
            "CLI socket path must use at most {limit} bytes and contain no NUL"
        )));
    }
    address.sun_family = libc::AF_UNIX as libc::sa_family_t;
    for (to, from) in address.sun_path.iter_mut().zip(bytes) {
        *to = *from as libc::c_char;
    }
    let len =
        (std::mem::offset_of!(libc::sockaddr_un, sun_path) + bytes.len() + 1) as libc::socklen_t;
    #[cfg(target_os = "macos")]
    {
        address.sun_len = len as u8;
    }
    Ok((address, len))
}

pub fn validate_endpoint(dir: &Path) -> Result<(), ConnectError> {
    socket_address(&dir.join("ipc.sock")).map(|_| ())
}

#[cfg(target_os = "macos")]
fn listener_error(
    error: io::Error,
    owner: Option<u64>,
    state_written: std::time::SystemTime,
) -> ConnectError {
    // Darwin reports ECONNREFUSED when a live Unix listener's backlog is full.
    if error.kind() == io::ErrorKind::ConnectionRefused
        && let Some(pid) = owner
            .and_then(|pid| libc::pid_t::try_from(pid).ok())
            .filter(|pid| *pid > 0)
        && let Some(started) = process_start(pid)
        // The server publishes state while it is alive. A later start means the
        // kernel reused the recorded PID. Use the metadata of the same opened file.
        && started <= state_written
    {
        return ConnectError::Busy(error);
    }
    socket_error(error)
}

#[cfg(target_os = "macos")]
fn process_start(pid: libc::pid_t) -> Option<std::time::SystemTime> {
    let mut info = std::mem::MaybeUninit::<libc::proc_bsdinfo>::uninit();
    let size = std::mem::size_of::<libc::proc_bsdinfo>() as libc::c_int;
    // SAFETY: info has the size and alignment required by PROC_PIDTBSDINFO.
    let read = unsafe {
        libc::proc_pidinfo(
            pid,
            libc::PROC_PIDTBSDINFO,
            0,
            info.as_mut_ptr().cast(),
            size,
        )
    };
    if read != size {
        return None;
    }
    // SAFETY: proc_pidinfo reported writing the complete structure.
    let info = unsafe { info.assume_init() };
    if info.pbi_uid != uid() {
        return None;
    }
    std::time::UNIX_EPOCH.checked_add(
        Duration::from_secs(info.pbi_start_tvsec) + Duration::from_micros(info.pbi_start_tvusec),
    )
}

pub fn connect(
    dir: &Path,
    deadline: Instant,
    #[cfg(target_os = "macos")] owner: Option<u64>,
    #[cfg(target_os = "macos")] state_written: std::time::SystemTime,
) -> Result<UnixStream, ConnectError> {
    let file = dir.join("ipc.sock");
    let (address, len) = socket_address(&file)?;
    let meta = fs::symlink_metadata(&file).map_err(path_error)?;
    use std::os::unix::fs::FileTypeExt;
    if !meta.file_type().is_socket() || meta.uid() != uid() {
        return Err(ConnectError::Invalid("Unsafe CLI endpoint".into()));
    }
    // SAFETY: The three constants request a new Unix stream socket.
    let fd = unsafe { libc::socket(libc::AF_UNIX, libc::SOCK_STREAM, 0) };
    if fd < 0 {
        return Err(socket_error(io::Error::last_os_error()));
    }
    // SAFETY: A successful socket call returns a fresh descriptor we now own.
    let stream = unsafe { UnixStream::from_raw_fd(fd) };
    // SAFETY: The stream owns fd, and F_SETFD takes the integer flag argument.
    if unsafe { libc::fcntl(fd, libc::F_SETFD, libc::FD_CLOEXEC) } < 0 {
        return Err(socket_error(io::Error::last_os_error()));
    }
    stream.set_nonblocking(true).map_err(socket_error)?;
    // SAFETY: address is initialized and len covers the family and terminated path.
    let connected = unsafe { libc::connect(fd, (&raw const address).cast(), len) };
    if connected < 0 {
        let error = io::Error::last_os_error();
        if error.raw_os_error() != Some(libc::EINPROGRESS) {
            #[cfg(target_os = "macos")]
            return Err(listener_error(error, owner, state_written));
            #[cfg(not(target_os = "macos"))]
            return Err(socket_error(error));
        }
        await_connection(&stream, deadline)?;
    }
    stream.set_nonblocking(false).map_err(socket_error)?;
    stream
        .set_read_timeout(Some(Duration::from_secs(30)))
        .map_err(socket_error)?;
    stream
        .set_write_timeout(Some(Duration::from_secs(15)))
        .map_err(socket_error)?;
    Ok(stream)
}

fn await_connection(stream: &UnixStream, deadline: Instant) -> Result<(), ConnectError> {
    let mut watched = libc::pollfd {
        fd: stream.as_raw_fd(),
        events: libc::POLLOUT,
        revents: 0,
    };
    loop {
        let timeout = deadline.saturating_duration_since(Instant::now());
        if timeout.is_zero() {
            return Err(ConnectError::Busy(io::ErrorKind::TimedOut.into()));
        }
        let millis = timeout.as_millis().min(i32::MAX as u128) as i32;
        // SAFETY: watched points to one live pollfd. The stream keeps its fd open.
        match unsafe { libc::poll(&mut watched, 1, millis.max(1)) } {
            0 => return Err(ConnectError::Busy(io::ErrorKind::TimedOut.into())),
            -1 => {
                let error = io::Error::last_os_error();
                if error.kind() != io::ErrorKind::Interrupted {
                    return Err(socket_error(error));
                }
            }
            _ => {
                return match stream.take_error().map_err(socket_error)? {
                    Some(error) => Err(socket_error(error)),
                    None => Ok(()),
                };
            }
        }
    }
}

pub type Connection = UnixStream;

pub fn follow_ready(stream: &Connection) -> Result<bool, String> {
    let mut watched = libc::pollfd {
        fd: stream.as_raw_fd(),
        events: libc::POLLIN,
        revents: 0,
    };
    // SAFETY: watched is one pollfd and the stream owns the descriptor.
    match unsafe { libc::poll(&mut watched, 1, 0) } {
        result if result >= 0 => Ok(result > 0),
        _ => {
            let error = io::Error::last_os_error();
            if error.kind() == io::ErrorKind::Interrupted {
                Ok(false)
            } else {
                Err(error.to_string())
            }
        }
    }
}

pub fn wait_forever(stream: &UnixStream) -> Result<(), String> {
    stream.set_read_timeout(None).map_err(|e| e.to_string())
}
pub fn interrupt_handler() -> Result<(), String> {
    extern "C" fn interrupted(_: libc::c_int) {
        // SAFETY: _exit is async-signal-safe and does not run destructors.
        unsafe { libc::_exit(1) }
    }
    // SAFETY: The C ABI handler accepts the signal number and lives for the process.
    let previous =
        unsafe { libc::signal(libc::SIGINT, interrupted as *const () as libc::sighandler_t) };
    if previous == libc::SIG_ERR {
        return Err(format!(
            "Cannot register SIGINT handler: {}",
            io::Error::last_os_error()
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn socket_limit_counts_bytes_before_connect() {
        let max = if cfg!(target_os = "macos") { 103 } else { 107 };
        let valid = format!("/{}", "a".repeat(max - 1));
        assert!(socket_address(Path::new(&valid)).is_ok());
        assert!(matches!(
            socket_address(Path::new(&(valid + "é"))),
            Err(ConnectError::Invalid(_))
        ));
    }

    #[test]
    fn distinguishes_absent_busy_and_invalid_connection_errors() {
        assert!(matches!(
            socket_error(io::ErrorKind::ConnectionRefused.into()),
            ConnectError::Absent(_)
        ));
        assert!(matches!(
            socket_error(io::ErrorKind::WouldBlock.into()),
            ConnectError::Busy(_)
        ));
        assert!(matches!(
            socket_error(io::ErrorKind::PermissionDenied.into()),
            ConnectError::Invalid(_)
        ));
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn darwin_full_backlog_is_busy_without_relaunching() {
        use std::os::unix::net::UnixListener;
        let dir = PathBuf::from(format!("/tmp/smd-backlog-{}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let endpoint = dir.join("ipc.sock");
        let listener = UnixListener::bind(&endpoint).unwrap();
        // SAFETY: The UnixListener owns a live listening descriptor.
        assert_eq!(unsafe { libc::listen(listener.as_raw_fd(), 1) }, 0);
        let _queued = UnixStream::connect(&endpoint).unwrap();
        let deadline = Instant::now() + Duration::from_millis(200);
        assert!(matches!(
            connect(
                &dir,
                deadline,
                Some(u64::from(std::process::id())),
                std::time::SystemTime::now(),
            ),
            Err(ConnectError::Busy(_))
        ));
        drop(listener);
        assert!(matches!(
            connect(&dir, deadline, None, std::time::SystemTime::now()),
            Err(ConnectError::Absent(_))
        ));
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn runtime_is_private_user_storage() {
        let dir = super::runtime_dir().unwrap();
        assert_ne!(dir.parent().unwrap(), std::path::Path::new("/tmp"));
        #[cfg(target_os = "macos")]
        assert_eq!(
            std::fs::canonicalize(dir.parent().unwrap()).unwrap(),
            std::fs::canonicalize(
                String::from_utf8(
                    std::process::Command::new("/usr/bin/getconf")
                        .arg("DARWIN_USER_TEMP_DIR")
                        .output()
                        .unwrap()
                        .stdout,
                )
                .unwrap()
                .trim_end()
            )
            .unwrap()
        );
    }
}
