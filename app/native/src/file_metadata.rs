use std::{io, path::Path};

pub fn run(source: &Path, target: &Path) -> io::Result<()> {
    copy(source, target)
}

#[cfg(target_os = "macos")]
fn copy(source: &Path, target: &Path) -> io::Result<()> {
    use std::{
        ffi::{CString, c_char, c_int, c_void},
        os::unix::ffi::OsStrExt,
    };
    unsafe extern "C" {
        fn copyfile(
            source: *const c_char,
            target: *const c_char,
            state: *mut c_void,
            flags: u32,
        ) -> c_int;
    }
    let source = CString::new(source.as_os_str().as_bytes())?;
    let target = CString::new(target.as_os_str().as_bytes())?;
    // COPYFILE_ACL | COPYFILE_XATTR | COPYFILE_NOFOLLOW.
    // Copy only ACLs and xattrs to the caller's temp file, never data or BSD flags.
    // SAFETY: The paths are live CStrings. NULL requests internal copyfile state.
    let result = unsafe {
        copyfile(
            source.as_ptr(),
            target.as_ptr(),
            std::ptr::null_mut(),
            5 | (1 << 18) | (1 << 19),
        )
    };
    if result == 0 {
        Ok(())
    } else {
        Err(io::Error::last_os_error())
    }
}

#[cfg(not(target_os = "macos"))]
fn copy(_source: &Path, _target: &Path) -> io::Result<()> {
    Err(io::Error::new(
        io::ErrorKind::Unsupported,
        "macOS metadata copy only",
    ))
}
