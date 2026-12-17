use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let mut input = io::stdin().lock();
    let mut buf = [0; 65536];
    let mut lines = 0u64;
    loop {
        let n = match input.read(&mut buf) {
            Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
            result => result?,
        };
        if n == 0 {
            break;
        }
        lines += buf[..n].iter().filter(|&&b| b == 10).count() as u64;
    }
    writeln!(io::stdout().lock(), "{lines}")
}
