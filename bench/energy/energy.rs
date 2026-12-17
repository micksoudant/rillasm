use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let mut input = io::stdin().lock();
    let mut buf = [0u8; 65536];
    let mut total = 0u64;
    loop {
        let n = input.read(&mut buf)?;
        if n == 0 { break; }
        for &x in &buf[..n] {
            total = total.wrapping_add((x as u64) * (x as u64));
        }
    }
    writeln!(io::stdout().lock(), "{}", total)
}
