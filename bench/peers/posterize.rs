use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let (mut input, mut output) = (io::stdin().lock(), io::stdout().lock());
    let mut buf = [0u8; 65536];
    loop {
        let n = input.read(&mut buf)?;
        if n == 0 { return output.flush(); }
        for b in &mut buf[..n] {
            *b = (*b >> 6) * 85;
        }
        output.write_all(&buf[..n])?;
    }
}
