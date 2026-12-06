#[cfg(unix)]
#[test]
fn reports_file_errors_for_non_unicode_paths() {
    use std::{ffi::OsStr, os::unix::ffi::OsStrExt, process::Command};
    let output = Command::new(env!("CARGO_BIN_EXE_simplemd-helper"))
        .args(["--move-no-replace", "/dev/null/nonexistent"])
        .arg(OsStr::from_bytes(b"invalid-\xff.md"))
        .output()
        .unwrap();
    assert_eq!(output.status.code(), Some(1));
    assert!(String::from_utf8_lossy(&output.stderr).starts_with("MOVE_FAILED: "));
}
