// Same last-byte filter and complete-line batches as the RillASM implementation.
use std::ffi::c_void;
use std::io::{self, Read, Write};
use std::os::unix::ffi::OsStrExt;

extern "C" {
    fn memchr(p: *const c_void, c: i32, n: usize) -> *const c_void;
    fn memrchr(p: *const c_void, c: i32, n: usize) -> *const c_void;
}
fn find(b: &[u8], x: u8, backward: bool) -> Option<usize> {
    let f = if backward { memrchr } else { memchr };
    // libc receives exactly the slice extent, and returns null or a pointer within it.
    let p = unsafe { f(b.as_ptr().cast(), x as i32, b.len()) };
    (!p.is_null()).then(|| p as usize - b.as_ptr() as usize)
}
fn hits(b: &[u8], key: &[u8]) -> u64 {
    if key.is_empty() {
        return b.iter().filter(|&&c| c == 10).count() as u64
            + u64::from(!b.is_empty() && b.last() != Some(&10));
    }
    let k = key.len() - 1;
    let mut i = k;
    let mut n = 0;
    while i < b.len() {
        let Some(delta) = find(&b[i..], key[k], false) else {
            break;
        };
        i += delta;
        if b[i - k] == key[0] && &b[i - k..=i] == key {
            n += 1;
            let Some(lf) = find(&b[i..], 10, false) else {
                break;
            };
            i += lf + k;
        }
        i += 1;
    }
    n
}
fn main() -> io::Result<()> {
    let arg = std::env::args_os().nth(1).unwrap();
    let mut input = io::stdin().lock();
    let mut b = vec![0; 131072];
    let mut used = 0;
    let mut count = 0;
    loop {
        if used == b.len() {
            b.resize(used * 2, 0)
        }
        let n = match input.read(&mut b[used..]) {
            Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
            result => result?,
        };
        let end = if n == 0 {
            used
        } else if let Some(pos) = find(&b[used..used + n], 10, true) {
            used + pos + 1
        } else {
            used += n;
            continue;
        };
        count += hits(&b[..end], arg.as_bytes());
        if n == 0 {
            break;
        }
        b.copy_within(end..used + n, 0);
        used += n;
        used -= end;
    }
    writeln!(io::stdout().lock(), "{count}")?;
    if count == 0 {
        std::process::exit(1)
    }
    Ok(())
}
