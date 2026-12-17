use std::os::fd::AsFd;
use std::fs::File;
use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let mut input = File::from(io::stdin().as_fd().try_clone_to_owned()?);
    let mut output = File::from(io::stdout().as_fd().try_clone_to_owned()?);
    let mut buf = [0u8; 65536];
    loop {
        let n = input.read(&mut buf)?;
        if n == 0 { return output.flush(); }
        for b in &mut buf[..n] {
            let letter = b.wrapping_sub(65) & 223;
            *b = if letter < 13 { b.wrapping_add(13) }
                 else if letter < 26 { b.wrapping_sub(13) } else { *b };
        }
        output.write_all(&buf[..n])?;
    }
}
