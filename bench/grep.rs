use std::io::{self, BufRead, BufReader, Write};
use std::os::unix::ffi::OsStrExt;
fn main() -> io::Result<()> {
    let arg = std::env::args_os().nth(1).unwrap();
    let needle = arg.as_bytes();
    let mut r = BufReader::with_capacity(131072, io::stdin().lock());
    let mut b = Vec::new();
    let mut count = 0u64;
    while r.read_until(b'\n', &mut b)? != 0 {
        if needle.is_empty() || b.windows(needle.len()).any(|x| x == needle) {
            count += 1;
        }
        b.clear();
    }
    writeln!(io::stdout().lock(), "{count}")?;
    if count == 0 {
        std::process::exit(1)
    }
    Ok(())
}
