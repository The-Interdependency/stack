#![allow(dead_code)]
use std::io::{self, Read, Write};

fn take() -> u8 {
    static INPUT: std::sync::OnceLock<std::fs::File> = std::sync::OnceLock::new();
    let mut input = INPUT.get_or_init(|| {
        let stdin = io::stdin();
        #[cfg(unix)]
        let handle = {
            use std::os::fd::AsFd;
            stdin.as_fd().try_clone_to_owned().unwrap()
        };
        #[cfg(windows)]
        let handle = {
            use std::os::windows::io::AsHandle;
            stdin.as_handle().try_clone_to_owned().unwrap()
        };
        std::fs::File::from(handle)
    });
    let mut byte = [0_u8];
    match input.read_exact(&mut byte) {
        Ok(()) => byte[0],
        Err(error) if error.kind() == io::ErrorKind::UnexpectedEof => 0,
        Err(error) => panic!("{}", error),
    }
}

fn put(value: u8) -> u8 {
    let mut output = io::stdout().lock();
    output.write_all(&[value]).unwrap();
    output.flush().unwrap();
    value
}

fn diff(left: u8, right: u8) -> u8 {
    left.wrapping_sub(right)
}

fn main() {
    put(diff(put(take()), put(take())));
    put(take());
}
