use serde_json::{Value, json};
use std::{
    env,
    io::{self, Read, Write},
    path::{Path, PathBuf},
    process::Command,
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
#[cfg(any(windows, test))]
mod deadline;
#[cfg(unix)]
mod unix;
#[cfg(windows)]
mod windows;
#[cfg(unix)]
use unix as platform;
#[cfg(windows)]
use windows as platform;

pub const FRAME_CAP: usize = 1024 * 1024;
pub const STDIN_CAP: usize = 10 * 1024 * 1024;
pub const FOLLOW_CHUNK_CAP: usize = 32 * 1024;
const UNREADABLE_REPLY: &str =
    "SimpleMD sent a reply this command cannot read. Restart SimpleMD and try again.";
const HELP: &str = "Usage: simplemd [--wait] [--stdin-name NAME] [--] FILE[:LINE|#SLUG]... | -\n       simplemd --follow [--stdin-name NAME] [--] FILE[:LINE|#SLUG] | -\n       simplemd export FILE --format html|pdf -o OUTPUT [--force]\n       simplemd --help | --version\nExit codes: 0 success, 1 operational failure, 2 usage error.";
#[derive(Debug, PartialEq)]
pub struct OpenTarget {
    path: PathBuf,
    line: Option<u32>,
    heading: Option<String>,
}
#[derive(Debug, PartialEq)]
pub enum Action {
    Open {
        path: PathBuf,
        line: Option<u32>,
        heading: Option<String>,
        wait: bool,
        follow: bool,
    },
    OpenMany {
        files: Vec<OpenTarget>,
        wait: bool,
    },
    Stdin {
        name: String,
        wait: bool,
    },
    Follow {
        name: String,
    },
    Export {
        path: PathBuf,
        output: PathBuf,
        format: String,
        overwrite: bool,
    },
    Help,
    Version,
}
// The command ships inside the app and carries the app's version.
fn version() -> String {
    serde_json::from_str::<Value>(include_str!("../../../package.json"))
        .ok()
        .and_then(|package| package["version"].as_str().map(String::from))
        .unwrap_or_default()
}
fn absolute(value: &str, cwd: &Path) -> PathBuf {
    let p = Path::new(value);
    if p.is_absolute() {
        p.to_owned()
    } else {
        cwd.join(p)
    }
}
pub fn parse(
    args: &[String],
    cwd: &Path,
    exists: impl Fn(&Path) -> bool,
) -> Result<Action, String> {
    parse_inner(args, cwd, &exists)
}
fn parse_inner(
    args: &[String],
    cwd: &Path,
    exists: &dyn Fn(&Path) -> bool,
) -> Result<Action, String> {
    if args.is_empty()
        || args == ["--help"]
        || args == ["-h"]
        || args == ["export", "--help"]
        || args == ["export", "-h"]
    {
        return Ok(Action::Help);
    }
    if args == ["--version"] || args == ["-V"] {
        return Ok(Action::Version);
    }
    let export = args.first().is_some_and(|v| v == "export");
    let mut wait = false;
    let mut follow = false;
    let mut name = None;
    let mut format = None;
    let mut output = None;
    let mut overwrite = false;
    let mut literal = false;
    let mut files = vec![];
    let mut stdin = false;
    let mut i = usize::from(export);
    while i < args.len() {
        let arg = &args[i];
        if literal {
            files.push(arg.as_str());
        } else if let Some((opt, val)) = arg.split_once('=')
            && matches!(opt, "--stdin-name" | "--format" | "--output")
        {
            let value = val.to_owned();
            match opt {
                "--stdin-name" if !export && name.is_none() => name = Some(value),
                "--format" if export && format.is_none() => format = Some(value),
                "--output" if export && output.is_none() => output = Some(value),
                _ => return Err("Unexpected or repeated option".into()),
            }
        } else {
            match arg.as_str() {
                "--" => literal = true,
                "--wait" if !export && !wait => wait = true,
                "--follow" if !export && !follow => follow = true,
                "--force" if export && !overwrite => overwrite = true,
                "--stdin-name" | "--format" | "-o" | "--output" => {
                    i += 1;
                    let value = args.get(i).ok_or("Missing option value")?.clone();
                    match arg.as_str() {
                        "--stdin-name" if !export && name.is_none() => name = Some(value),
                        "--format" if export && format.is_none() => format = Some(value),
                        "-o" | "--output" if export && output.is_none() => output = Some(value),
                        _ => return Err("Unexpected or repeated option".into()),
                    }
                }
                "-" if !stdin => stdin = true,
                "-" => return Err("Stdin requires a single input".into()),
                v if v.starts_with('-') => return Err(format!("Unknown option: {v}")),
                _ => files.push(arg),
            }
        }
        i += 1;
    }
    if follow && wait {
        return Err("--follow cannot be combined with --wait".into());
    }
    if stdin {
        if export || !files.is_empty() {
            return Err("Stdin requires a single input".into());
        }
        let name = name.unwrap_or_else(|| "stdin.md".into());
        if name.is_empty() || name.len() > 255 || name.contains(['/', '\\', '\0', '\r', '\n']) {
            return Err("Invalid stdin name".into());
        }
        return Ok(if follow {
            Action::Follow { name }
        } else {
            Action::Stdin { name, wait }
        });
    }
    if files.is_empty() || export && files.len() != 1 {
        return Err(HELP.into());
    }
    if files.len() > 1 {
        if follow {
            return Err("--follow accepts a single file or stdin (-)".into());
        }
        if name.is_some() {
            return Err("Stdin requires a single input".into());
        }
        let mut targets = Vec::new();
        for file in files {
            match parse_inner(&["--".into(), file.into()], cwd, exists)? {
                Action::Open {
                    path,
                    line,
                    heading,
                    ..
                } => targets.push(OpenTarget {
                    path,
                    line,
                    heading,
                }),
                _ => return Err("Expected a file".into()),
            }
        }
        return Ok(Action::OpenMany {
            files: targets,
            wait,
        });
    }
    let file = files[0];
    #[cfg(windows)]
    if [Some(file), output.as_deref()]
        .into_iter()
        .flatten()
        .any(|v| {
            v.starts_with(['\\', '/'])
                && v.as_bytes()
                    .get(1)
                    .is_some_and(|b| *b == b'\\' || *b == b'/')
        })
    {
        return Err("UNC and device paths are forbidden".into());
    }
    if export {
        let format = format
            .filter(|v| v == "html" || v == "pdf")
            .ok_or("Choose --format html or pdf")?;
        let output = output
            .filter(|v| !v.is_empty())
            .ok_or("Specify -o OUTPUT")?;
        return Ok(Action::Export {
            path: absolute(file, cwd),
            output: absolute(&output, cwd),
            format,
            overwrite,
        });
    }
    if name.is_some() {
        return Err("--stdin-name requires stdin (-)".into());
    }
    let mut file = file;
    let mut line = None;
    let mut heading = None;
    if !exists(&absolute(file, cwd)) {
        if let Some((base, slug)) = file.rsplit_once('#') {
            if base.is_empty() || slug.is_empty() || slug.len() > 4096 {
                return Err("Invalid heading slug".into());
            }
            file = base;
            heading = Some(slug.to_owned());
        } else if let Some((head, last)) = file.rsplit_once(':')
            && !last.is_empty()
            && last.bytes().all(|v| v.is_ascii_digit())
        {
            if !exists(&absolute(head, cwd))
                && let Some((base, line_number)) = head.rsplit_once(':')
                && !line_number.is_empty()
                && line_number.bytes().all(|v| v.is_ascii_digit())
            {
                if base.is_empty() {
                    return Err("Invalid file path".into());
                }
                last.parse::<u32>()
                    .ok()
                    .filter(|v| *v > 0)
                    .ok_or("Invalid column number")?;
                line = Some(
                    line_number
                        .parse::<u32>()
                        .ok()
                        .filter(|v| *v > 0)
                        .ok_or("Invalid line number")?,
                );
                file = base;
            } else {
                if head.is_empty() {
                    return Err("Invalid file path".into());
                }
                line = Some(
                    last.parse::<u32>()
                        .ok()
                        .filter(|v| *v > 0)
                        .ok_or("Invalid line number")?,
                );
                file = head;
            }
        }
    }
    Ok(Action::Open {
        path: absolute(file, cwd),
        line,
        heading,
        wait,
        follow,
    })
}

pub fn write_frame(stream: &mut impl Write, bytes: &[u8], cap: usize) -> io::Result<()> {
    if bytes.is_empty() || bytes.len() > cap {
        return Err(io::Error::other("Frame exceeds limit"));
    }
    stream.write_all(&(bytes.len() as u32).to_be_bytes())?;
    stream.write_all(bytes)?;
    stream.flush()
}
pub fn read_frame(stream: &mut impl Read, cap: usize) -> io::Result<Vec<u8>> {
    let mut header = [0; 4];
    stream.read_exact(&mut header)?;
    let length = u32::from_be_bytes(header) as usize;
    if length == 0 || length > cap {
        return Err(io::Error::other("Frame exceeds limit"));
    }
    let mut bytes = vec![0; length];
    stream.read_exact(&mut bytes)?;
    Ok(bytes)
}
pub fn secret_matches(expected: &str, value: &str) -> bool {
    expected.len() == 64
        && value.len() == 64
        && expected
            .bytes()
            .zip(value.bytes())
            .fold(0, |diff, (a, b)| diff | (a ^ b))
            == 0
}
fn runtime_dir() -> Result<PathBuf, String> {
    #[cfg(any(debug_assertions, feature = "cli-test-hooks"))]
    if let Some(dir) = env::var_os("SMD_CLI_RUNTIME") {
        return Ok(PathBuf::from(dir));
    }
    platform::runtime_dir()
}
#[cfg(unix)]
fn launch() -> Result<Option<std::process::Child>, String> {
    #[cfg(any(debug_assertions, feature = "cli-test-hooks"))]
    if let Some(executable) = env::var_os("SMD_CLI_APP") {
        let mut command = Command::new(executable);
        if let Some(root) = env::var_os("SMD_CLI_APP_ROOT") {
            command.arg(root);
        }
        spawn_launcher(command.arg("--background"), "development app")?;
        return Ok(None);
    }
    #[cfg(target_os = "macos")]
    let child = {
        let mut command = Command::new("/usr/bin/open");
        command.arg("-g");
        if let Some(app) = env::current_exe()
            .ok()
            .and_then(|exe| enclosing_mac_app(&exe))
        {
            command.arg("-a").arg(app);
        } else {
            command.args(["-b", "com.jonathanreed.simplemd"]);
        }
        command.args(["--args", "--background"]);
        spawn_launcher(&mut command, "/usr/bin/open")?
    };
    #[cfg(target_os = "linux")]
    let child = {
        let executable = env::current_exe().map_err(|error| error.to_string())?;
        if let Some(app) = adjacent_linux_app(&executable) {
            spawn_launcher(
                Command::new(&app).arg("--background"),
                &app.display().to_string(),
            )?;
            return Ok(None);
        }
        spawn_launcher(Command::new("gtk-launch").arg("simplemd"), "gtk-launch")?
    };
    Ok(Some(child))
}

#[cfg(unix)]
fn spawn_launcher(command: &mut Command, name: &str) -> Result<std::process::Child, String> {
    command
        .env_remove("ELECTRON_RUN_AS_NODE")
        .stdin(std::process::Stdio::null())
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::null())
        .spawn()
        .map_err(|error| format!("Could not launch SimpleMD with {name}: {error}"))
}

#[cfg(any(target_os = "macos", all(test, unix)))]
fn enclosing_mac_app(cli: &Path) -> Option<PathBuf> {
    let resolved = std::fs::canonicalize(cli).unwrap_or_else(|_| cli.to_path_buf());
    for ancestor in resolved.ancestors().skip(1) {
        if ancestor.extension().is_some_and(|ext| ext == "app") && ancestor.is_dir() {
            return Some(ancestor.to_path_buf());
        }
    }
    None
}

#[cfg(any(target_os = "linux", all(test, unix)))]
fn adjacent_linux_app(cli: &Path) -> Option<PathBuf> {
    let app = cli.parent()?.parent()?.parent()?.join("simplemd-app");
    app.is_file().then_some(app)
}

#[cfg(unix)]
fn connect_or_launch(
    dir: &Path,
    deadline: Instant,
) -> Result<(std::os::unix::net::UnixStream, Value), String> {
    use unix::ConnectError;
    unix::validate_endpoint(dir).map_err(|error| error.to_string())?;
    let connect = || {
        if Instant::now() >= deadline {
            return Err(ConnectError::Busy(io::ErrorKind::TimedOut.into()));
        }
        unix::validate_runtime(dir)?;
        let (state, _metadata) = unix::read_state(dir)?;
        validate_state(&state).map_err(ConnectError::Invalid)?;
        unix::connect(
            dir,
            deadline,
            #[cfg(target_os = "macos")]
            state["pid"].as_u64(),
            #[cfg(target_os = "macos")]
            _metadata
                .modified()
                .map_err(|error| ConnectError::Invalid(error.to_string()))?,
        )
        .map(|stream| (stream, state))
    };
    let mut launcher: Option<std::process::Child> = None;
    let mut launched = false;
    loop {
        let error = match connect() {
            Ok(pair) => return Ok(pair),
            Err(ConnectError::Invalid(error)) => {
                return Err(format!("Invalid CLI runtime: {error}"));
            }
            Err(error) => error,
        };
        if Instant::now() >= deadline {
            if let Some(mut child) = launcher {
                let _ = child.kill();
            }
            return Err(format!("SimpleMD startup timed out: {error}"));
        }
        if !launched && matches!(error, ConnectError::Absent(_)) {
            launcher = launch()?;
            launched = true;
        }
        if let Some(child) = launcher.as_mut()
            && let Some(status) = child.try_wait().map_err(|error| error.to_string())?
        {
            if !status.success() {
                return Err(format!("Could not launch SimpleMD: {status}"));
            }
            launcher = None;
        }
        thread::sleep(
            Duration::from_millis(25).min(deadline.saturating_duration_since(Instant::now())),
        );
    }
}

#[cfg(unix)]
fn startup_budget() -> Duration {
    #[cfg(any(debug_assertions, feature = "cli-test-hooks"))]
    if let Some(ms) = env::var("SMD_CLI_STARTUP_MS")
        .ok()
        .and_then(|value| value.parse().ok())
    {
        return Duration::from_millis(ms);
    }
    Duration::from_secs(15)
}

fn validate_state(state: &Value) -> Result<(), String> {
    if state["version"] != 1
        || state["secret"]
            .as_str()
            .is_none_or(|value| !secret_matches(value, value))
    {
        return Err("Invalid connection state".into());
    }
    Ok(())
}

#[cfg(windows)]
fn launch() -> Result<(), String> {
    #[cfg(any(debug_assertions, feature = "cli-test-hooks"))]
    if let Some(executable) = env::var_os("SMD_CLI_APP") {
        let mut command = Command::new(executable);
        if let Some(root) = env::var_os("SMD_CLI_APP_ROOT") {
            command.arg(root);
        }
        command
            .arg("--background")
            .env_remove("ELECTRON_RUN_AS_NODE")
            .stdin(std::process::Stdio::null())
            .stdout(std::process::Stdio::null())
            .stderr(std::process::Stdio::null())
            .spawn()
            .map_err(|e| e.to_string())?;
        return Ok(());
    }
    let result = {
        let exe = env::current_exe().map_err(|e| e.to_string())?;
        let app = exe
            .parent()
            .and_then(Path::parent)
            .and_then(Path::parent)
            .ok_or("Cannot locate installed app")?
            .join("SimpleMD.exe");
        Command::new(app)
            .arg("--background")
            .env_remove("ELECTRON_RUN_AS_NODE")
            .stdin(std::process::Stdio::null())
            .stdout(std::process::Stdio::null())
            .stderr(std::process::Stdio::null())
            .spawn()
            .map(|_| std::process::ExitStatus::default())
    };
    if result.map_err(|e| e.to_string())?.success() {
        Ok(())
    } else {
        Err("Could not launch SimpleMD".into())
    }
}
fn check_export_destination(action: &Action) -> Result<(), String> {
    if let Action::Export {
        output, overwrite, ..
    } = action
    {
        match std::fs::symlink_metadata(output) {
            Ok(_) if !overwrite => {
                return Err(format!(
                    "Export destination already exists: {}. Use --force to replace it.",
                    output.display()
                ));
            }
            Ok(stat) if !stat.is_file() => {
                return Err("Export can replace only a regular file.".into());
            }
            Err(error) if error.kind() != io::ErrorKind::NotFound => return Err(error.to_string()),
            _ => {}
        }
    }
    Ok(())
}

fn execute(action: Action) -> Result<(), String> {
    check_export_destination(&action)?;
    let dir = runtime_dir()?;
    let mut stdin = Vec::new();
    if matches!(action, Action::Stdin { .. }) {
        io::stdin()
            .take((STDIN_CAP + 1) as u64)
            .read_to_end(&mut stdin)
            .map_err(|e| e.to_string())?;
        if stdin.len() > STDIN_CAP {
            return Err("Stdin exceeds 10 MiB".into());
        }
        if stdin.contains(&0) {
            return Err("Stdin contains a NUL byte".into());
        }
        std::str::from_utf8(&stdin).map_err(|_| "Stdin must be UTF-8")?;
    }
    #[cfg(unix)]
    let (mut stream, state) = connect_or_launch(&dir, Instant::now() + startup_budget())?;
    #[cfg(windows)]
    let (mut stream, state) = {
        let connect = || -> Result<_, String> {
            platform::validate_runtime(&dir)?;
            let state = platform::read_state(&dir)?;
            validate_state(&state)?;
            let stream = platform::connect(&dir)?;
            Ok((stream, state))
        };
        match connect() {
            Ok(pair) => pair,
            Err(_) => {
                launch()?;
                let deadline = Instant::now() + Duration::from_secs(15);
                loop {
                    match connect() {
                        Ok(pair) => break pair,
                        Err(error) if Instant::now() >= deadline => {
                            return Err(format!("Cannot connect to SimpleMD: {error}"));
                        }
                        Err(_) => thread::sleep(Duration::from_millis(40)),
                    }
                }
            }
        }
    };
    let id = format!(
        "{}-{}",
        std::process::id(),
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(|e| e.to_string())?
            .as_nanos()
    );
    let mut request = json!({"version":1, "id":id, "secret":state["secret"]});
    let wait = match action {
        Action::Open {
            path,
            line,
            heading,
            wait,
            follow,
        } => {
            request["command"] = json!("open");
            request["path"] = json!(path);
            request["line"] = json!(line);
            request["heading"] = json!(heading);
            request["wait"] = json!(wait);
            request["create"] = json!(true);
            if follow {
                request["follow"] = json!(true);
            }
            wait
        }
        Action::OpenMany { files, wait } => {
            request["command"] = json!("open-many");
            request["files"] = json!(files.into_iter().map(|file| json!({"path":file.path,"line":file.line,"heading":file.heading,"create":true})).collect::<Vec<_>>());
            request["wait"] = json!(wait);
            wait
        }
        Action::Stdin { name, wait } => {
            request["command"] = json!("stdin");
            request["name"] = json!(name);
            request["length"] = json!(stdin.len());
            request["wait"] = json!(wait);
            wait
        }
        Action::Follow { name } => {
            request["command"] = json!("follow");
            request["name"] = json!(name);
            true
        }
        Action::Export {
            path,
            output,
            format,
            overwrite,
        } => {
            request["command"] = json!("export");
            request["path"] = json!(path);
            request["output"] = json!(output);
            request["format"] = json!(format);
            request["overwrite"] = json!(overwrite);
            false
        }
        Action::Help | Action::Version => return Ok(()),
    };
    write_frame(
        &mut stream,
        &serde_json::to_vec(&request).map_err(|e| e.to_string())?,
        FRAME_CAP,
    )
    .map_err(|e| e.to_string())?;
    // An empty stdin has no second frame.
    if request["command"] == "stdin" && !stdin.is_empty() {
        write_frame(&mut stream, &stdin, STDIN_CAP).map_err(|e| e.to_string())?;
    }
    let mut accepted = false;
    loop {
        let response = read_response(&mut stream, &id)?;
        match response["status"].as_str() {
            Some("accepted") if !accepted => {
                if !wait {
                    return Ok(());
                }
                accepted = true;
                platform::wait_forever(&stream)?;
                if request["command"] == "follow" {
                    return follow_stream(&mut stream, &id);
                }
            }
            Some("closed") if wait && accepted => return Ok(()),
            _ => return Err(UNREADABLE_REPLY.into()),
        }
    }
}

fn read_response(stream: &mut impl Read, id: &str) -> Result<Value, String> {
    let response: Value = serde_json::from_slice(&read_frame(stream, FRAME_CAP).map_err(|e| {
        match e.kind() {
            // An app that does not know a request closes without answering it.
            io::ErrorKind::UnexpectedEof => {
                "SimpleMD closed the connection. If you just updated it, quit and reopen SimpleMD."
                    .into()
            }
            _ => format!("Lost the connection to SimpleMD: {e}"),
        }
    })?)
    .map_err(|e| e.to_string())?;
    if response["version"] != 1 || response["id"] != id {
        return Err(UNREADABLE_REPLY.into());
    }
    if response["status"] == "error" {
        return Err(response["message"]
            .as_str()
            .unwrap_or("Request failed")
            .into());
    }
    Ok(response)
}

fn read_follow(mut stdin: impl Read, mut send: impl FnMut(Vec<u8>) -> bool) -> Result<(), String> {
    let mut bytes = [0; FOLLOW_CHUNK_CAP];
    let mut saved = 0;
    loop {
        let count = match stdin.read(&mut bytes[saved..]) {
            Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
            result => result.map_err(|error| error.to_string())?,
        };
        if count == 0 {
            if saved != 0 {
                return Err("Stdin must be UTF-8".into());
            }
            send(vec![0]);
            return Ok(());
        }
        let end = saved + count;
        let valid = match std::str::from_utf8(&bytes[..end]) {
            Ok(_) => end,
            Err(error) if error.error_len().is_none() => error.valid_up_to(),
            Err(_) => return Err("Stdin must be UTF-8".into()),
        };
        if bytes[..valid].contains(&0) {
            return Err("Stdin contains a NUL byte".into());
        }
        if valid != 0 && !send(bytes[..valid].to_vec()) {
            return Ok(());
        }
        saved = end - valid;
        bytes.copy_within(valid..end, 0);
    }
}

fn follow_stream(stream: &mut platform::Connection, id: &str) -> Result<(), String> {
    // The reader owns no IPC handle. Closing the window can end the process even
    // if its producer keeps stdin open without writing anything.
    let (sender, receiver) = std::sync::mpsc::sync_channel(1);
    thread::spawn(move || {
        if let Err(error) = read_follow(io::stdin().lock(), |chunk| sender.send(Ok(chunk)).is_ok())
        {
            let _ = sender.send(Err(error));
        }
    });
    loop {
        if platform::follow_ready(stream)? {
            return match read_response(stream, id)?["status"].as_str() {
                Some("closed") => Ok(()),
                _ => Err("Unexpected follow response".into()),
            };
        }
        match receiver.recv_timeout(Duration::from_millis(25)) {
            Ok(chunk) => {
                let chunk = chunk?;
                write_frame(stream, &chunk, FOLLOW_CHUNK_CAP).map_err(|e| e.to_string())?;
                match read_response(stream, id)?["status"].as_str() {
                    Some("closed") => return Ok(()),
                    Some("received") if chunk != [0] => (),
                    _ => return Err("Unexpected follow response".into()),
                }
            }
            Err(std::sync::mpsc::RecvTimeoutError::Timeout) => (),
            Err(std::sync::mpsc::RecvTimeoutError::Disconnected) => {
                return Err("Stdin ended without a completion frame".into());
            }
        }
    }
}
pub fn run() -> Result<(), (i32, String)> {
    #[cfg(unix)]
    platform::interrupt_handler().map_err(|error| (1, error))?;
    #[cfg(windows)]
    platform::interrupt_handler();
    let args: Vec<String> = env::args_os()
        .skip(1)
        .map(|v| {
            v.into_string()
                .map_err(|_| (2, "Arguments must be Unicode".into()))
        })
        .collect::<Result<_, _>>()?;
    #[cfg(windows)]
    if args.first().is_some_and(|v| v == "--ipc-broker") {
        return windows::broker().map_err(|e| (1, e));
    }
    #[cfg(windows)]
    if args.first().is_some_and(|v| v == "--runtime-info") {
        return windows::runtime_info().map_err(|e| (1, e));
    }
    #[cfg(windows)]
    if args.first().is_some_and(|v| v == "--write-state") {
        return windows::write_state().map_err(|e| (1, e));
    }
    let cwd = env::current_dir().map_err(|e| (1, e.to_string()))?;
    let action = parse(&args, &cwd, |p| p.exists()).map_err(|e| (2, e))?;
    match action {
        Action::Help => println!("{HELP}"),
        Action::Version => println!("simplemd {}", version()),
        action => return execute(action).map_err(|e| (1, e)),
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn args(values: &[&str]) -> Vec<String> {
        values.iter().map(|v| (*v).into()).collect()
    }
    #[test]
    fn follow_accepts_stdin_or_single_file() {
        let cwd = Path::new("/tmp");
        let parse_existing = |values: &[&str]| super::parse(&args(values), cwd, |_| true);
        let parse_missing = |values: &[&str]| super::parse(&args(values), cwd, |_| false);
        assert_eq!(
            parse_existing(&["--follow", "--stdin-name", "plan.mdx", "-"]).unwrap(),
            Action::Follow {
                name: "plan.mdx".into()
            }
        );
        assert_eq!(
            parse_existing(&["--follow", "PROGRESS.md"]).unwrap(),
            Action::Open {
                path: cwd.join("PROGRESS.md"),
                line: None,
                heading: None,
                wait: false,
                follow: true,
            }
        );
        assert_eq!(
            parse_missing(&["--follow", "PROGRESS.md:12"]).unwrap(),
            Action::Open {
                path: cwd.join("PROGRESS.md"),
                line: Some(12),
                heading: None,
                wait: false,
                follow: true,
            }
        );
        assert_eq!(
            parse_missing(&["--follow", "PROGRESS.md#status"]).unwrap(),
            Action::Open {
                path: cwd.join("PROGRESS.md"),
                line: None,
                heading: Some("status".into()),
                wait: false,
                follow: true,
            }
        );
        assert_eq!(
            parse_existing(&["--follow", "--", "-"]).unwrap(),
            Action::Open {
                path: cwd.join("-"),
                line: None,
                heading: None,
                wait: false,
                follow: true,
            }
        );
        for values in [
            &["--follow"][..],
            &["--follow", "--wait", "-"],
            &["--follow", "--wait", "PROGRESS.md"],
            &["--follow", "-", "plan.md"],
            &["--follow", "a.md", "b.md"],
            &["--follow", "--stdin-name", "plan.md", "PROGRESS.md"],
        ] {
            assert!(
                parse_existing(values).is_err(),
                "expected error for {values:?}"
            );
        }
    }

    #[test]
    fn follow_framing_keeps_split_unicode_and_original_line_endings() {
        struct OneByte<'a>(&'a [u8]);
        impl Read for OneByte<'_> {
            fn read(&mut self, out: &mut [u8]) -> io::Result<usize> {
                self.0.read(&mut out[..1])
            }
        }
        let source = "\u{feff}# Café 🐈\r\nSecond line\r";
        let mut sent = Vec::new();
        read_follow(OneByte(source.as_bytes()), |bytes| {
            if bytes != [0] {
                assert!(std::str::from_utf8(&bytes).is_ok());
            }
            sent.extend(bytes);
            true
        })
        .unwrap();
        assert_eq!(sent.pop(), Some(0));
        assert_eq!(sent, source.as_bytes());
        assert!(read_follow(&[0xe2, 0x82][..], |_| true).is_err());
        assert!(read_follow(&[0][..], |_| true).is_err());
    }

    #[test]
    fn a_bare_command_shows_help_and_version_names_the_app_release() {
        let cwd = env::temp_dir();
        assert_eq!(parse(&[], &cwd, |_| false), Ok(Action::Help));
        assert_eq!(
            parse(&args(&["--version"]), &cwd, |_| false),
            Ok(Action::Version)
        );
        assert!(version().starts_with(|c: char| c.is_ascii_digit()));
    }
    #[test]
    fn existing_export_preflight() {
        let dir = env::temp_dir().join(format!("smd-export-preflight-{}", std::process::id()));
        std::fs::create_dir(&dir).unwrap();
        let output = dir.join("out.html");
        let mut action = Action::Export {
            path: dir.join("input.md"),
            output: output.clone(),
            format: "html".into(),
            overwrite: false,
        };
        assert!(check_export_destination(&action).is_ok());
        std::fs::write(&output, "Original").unwrap();
        assert!(
            check_export_destination(&action)
                .unwrap_err()
                .contains("Use --force")
        );
        if let Action::Export { overwrite, .. } = &mut action {
            *overwrite = true;
        }
        assert!(check_export_destination(&action).is_ok());
        assert_eq!(std::fs::read_to_string(&output).unwrap(), "Original");
        std::fs::remove_file(&output).unwrap();
        std::fs::create_dir(&output).unwrap();
        assert!(
            check_export_destination(&action)
                .unwrap_err()
                .contains("regular file")
        );
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn linux_launcher_prefers_the_app_beside_bundled_resources() {
        let dir = env::temp_dir().join(format!("smd-adjacent-app-{}", std::process::id()));
        let cli = dir.join("resources/native/simplemd");
        std::fs::create_dir(&dir).unwrap();
        assert!(adjacent_linux_app(&cli).is_none());
        std::fs::write(dir.join("simplemd-app"), []).unwrap();
        assert_eq!(adjacent_linux_app(&cli).unwrap(), dir.join("simplemd-app"));
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn literal_dash_is_a_file_even_in_a_batch() {
        let cwd = Path::new("/tmp");
        let parse_args = |values: &[&str]| parse(&args(values), cwd, |_| true);
        assert!(matches!(parse_args(&["--", "-"]).unwrap(),
            Action::Open { path, .. } if path == cwd.join("-")));
        assert!(matches!(parse_args(&["note.md", "--", "-"]).unwrap(),
            Action::OpenMany { files, .. } if files.len() == 2 && files[1].path == cwd.join("-")));
        assert!(matches!(parse_args(&["-"]).unwrap(), Action::Stdin { .. }));
        assert!(parse_args(&["-", "note.md"]).is_err());
        assert!(
            matches!(parse_args(&["export", "--format", "html", "-o", "out", "--", "-"]).unwrap(),
            Action::Export { path, .. } if path == cwd.join("-"))
        );
    }

    #[test]
    fn path_suffixes_and_literals() {
        let cwd = Path::new("/tmp");
        for file in ["a:42", "a#heading", "colon:name.md", "-dash.md"] {
            let input = args(&["--", file]);
            assert_eq!(
                parse(&input, cwd, |_| true).unwrap(),
                Action::Open {
                    path: cwd.join(file),
                    line: None,
                    heading: None,
                    wait: false,
                    follow: false,
                }
            );
        }
        assert_eq!(
            parse(&args(&["a:42"]), cwd, |_| false).unwrap(),
            Action::Open {
                path: cwd.join("a"),
                line: Some(42),
                heading: None,
                wait: false,
                follow: false,
            }
        );
        assert_eq!(
            parse(&args(&["a#same-heading-1"]), cwd, |_| false).unwrap(),
            Action::Open {
                path: cwd.join("a"),
                line: None,
                heading: Some("same-heading-1".into()),
                wait: false,
                follow: false,
            }
        );
        assert!(parse(&args(&["a:0"]), cwd, |_| false).is_err());
        assert!(parse(&args(&["--stdin-name", "x", "a"]), cwd, |_| true).is_err());
        assert!(parse(&args(&["--wat", "a"]), cwd, |_| true).is_err());
        assert!(matches!(
            parse(
                &args(&["--wait", "--stdin-name", "note.mdx", "-"]),
                cwd,
                |_| false
            )
            .unwrap(),
            Action::Stdin { wait: true, .. }
        ));
        assert!(matches!(
            parse(
                &args(&["export", "x", "--format", "pdf", "-o", "out", "--force"]),
                cwd,
                |_| false
            )
            .unwrap(),
            Action::Export {
                overwrite: true,
                ..
            }
        ));
    }
    #[cfg(windows)]
    #[test]
    fn unc_paths_are_rejected_before_any_filesystem_probe() {
        for file in [
            r"\\host\share\note.md",
            "//host/share/note.md",
            r"\\?\C:\note.md",
            r"\\.\pipe\note.md",
        ] {
            assert!(
                parse(&args(&[file]), Path::new(r"C:\work"), |_| panic!(
                    "UNC path reached the filesystem"
                ))
                .is_err()
            );
        }
    }
    #[test]
    fn multiple_files_have_independent_locations_and_wait() {
        let cwd = Path::new("/tmp");
        assert_eq!(
            parse(
                &args(&["--wait", "a.md:12", "b.mdx#hello", "new-file.md"]),
                cwd,
                |_| false
            )
            .unwrap(),
            Action::OpenMany {
                wait: true,
                files: vec![
                    OpenTarget {
                        path: cwd.join("a.md"),
                        line: Some(12),
                        heading: None
                    },
                    OpenTarget {
                        path: cwd.join("b.mdx"),
                        line: None,
                        heading: Some("hello".into())
                    },
                    OpenTarget {
                        path: cwd.join("new-file.md"),
                        line: None,
                        heading: None
                    },
                ]
            }
        );
        assert!(parse(&args(&["-", "a.md"]), cwd, |_| false).is_err());
        assert!(
            parse(
                &args(&["--stdin-name", "draft.mdx", "a.md", "b.md"]),
                cwd,
                |_| false
            )
            .is_err()
        );
    }
    #[test]
    fn framing_and_caps() {
        let mut bytes = vec![];
        write_frame(&mut bytes, b"hello", FRAME_CAP).unwrap();
        assert_eq!(
            read_frame(&mut bytes.as_slice(), FRAME_CAP).unwrap(),
            b"hello"
        );
        for length in [0, FRAME_CAP + 1, STDIN_CAP + 1] {
            assert!(read_frame(&mut (length as u32).to_be_bytes().as_slice(), FRAME_CAP).is_err());
        }
        assert!(read_frame(&mut [0, 0, 0, 4, 1].as_slice(), FRAME_CAP).is_err());
        assert!(write_frame(&mut vec![], &vec![0; FRAME_CAP + 1], FRAME_CAP).is_err());
        let stdin = vec![b'a'; STDIN_CAP];
        let mut bytes = vec![];
        write_frame(&mut bytes, &stdin, STDIN_CAP).unwrap();
        assert_eq!(read_frame(&mut bytes.as_slice(), STDIN_CAP).unwrap(), stdin);
    }
    #[test]
    fn secrets() {
        assert!(secret_matches(&"a".repeat(64), &"a".repeat(64)));
        assert!(!secret_matches(&"a".repeat(64), &"b".repeat(64)));
        assert!(!secret_matches("", ""));
    }

    #[test]
    fn line_col_empty_base_and_option_aliases() {
        let cwd = Path::new("/tmp");
        // Empty base before :LINE or :LINE:COL must fail with usage error.
        assert!(parse(&args(&[":42"]), cwd, |_| false).is_err());
        assert!(parse(&args(&[":42:10"]), cwd, |_| false).is_err());
        // :LINE:COL parses line cleanly and rejects column 0.
        assert_eq!(
            parse(&args(&["note.md:42:10"]), cwd, |_| false).unwrap(),
            Action::Open {
                path: cwd.join("note.md"),
                line: Some(42),
                heading: None,
                wait: false,
                follow: false,
            }
        );
        assert!(parse(&args(&["note.md:42:0"]), cwd, |_| false).is_err());
        assert!(parse(&args(&["note.md:0:10"]), cwd, |_| false).is_err());
        // export --help / -h, --output alias, and --opt=val syntax.
        assert_eq!(
            parse(&args(&["export", "--help"]), cwd, |_| false),
            Ok(Action::Help)
        );
        assert_eq!(
            parse(&args(&["export", "-h"]), cwd, |_| false),
            Ok(Action::Help)
        );
        assert_eq!(
            parse(
                &args(&["export", "in.md", "--format=html", "--output=out.html"]),
                cwd,
                |_| false
            )
            .unwrap(),
            Action::Export {
                path: cwd.join("in.md"),
                output: cwd.join("out.html"),
                format: "html".into(),
                overwrite: false,
            }
        );
        assert_eq!(
            parse(
                &args(&["export", "in.md", "--format", "pdf", "--output", "out.pdf"]),
                cwd,
                |_| false
            )
            .unwrap(),
            Action::Export {
                path: cwd.join("in.md"),
                output: cwd.join("out.pdf"),
                format: "pdf".into(),
                overwrite: false,
            }
        );
        assert_eq!(
            parse(&args(&["--stdin-name=plan.md", "-"]), cwd, |_| false).unwrap(),
            Action::Stdin {
                name: "plan.md".into(),
                wait: false,
            }
        );
    }

    #[cfg(unix)]
    #[test]
    fn mac_launcher_prefers_enclosing_app_bundle() {
        let dir = env::temp_dir().join(format!("smd-mac-app-{}", std::process::id()));
        let bundle = dir.join("SimpleMD.app");
        let native = bundle.join("Contents/Resources/native");
        std::fs::create_dir_all(&native).unwrap();
        let cli = native.join("simplemd");
        std::fs::write(&cli, []).unwrap();
        let expected = std::fs::canonicalize(&bundle).unwrap();
        assert_eq!(enclosing_mac_app(&cli).unwrap(), expected);
        assert!(enclosing_mac_app(&dir.join("standalone")).is_none());
        std::fs::remove_dir_all(&dir).unwrap();
    }
}
