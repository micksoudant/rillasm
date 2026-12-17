use std::io::{self, Read, Write};
fn number(b: &[u8], i: &mut usize) -> usize {
    loop {
        match b[*i] {
            b'#' => {
                while b[*i] != 10 {
                    *i += 1
                }
            }
            0..=32 => *i += 1,
            _ => break,
        }
    }
    let start = *i;
    let mut v = 0;
    while b[*i].is_ascii_digit() {
        assert!(v <= 10000000);
        v = v * 10 + usize::from(b[*i] - 48);
        *i += 1;
    }
    assert!(start < *i);
    v
}
fn main() -> io::Result<()> {
    let mut b = Vec::new();
    io::stdin().read_to_end(&mut b)?;
    assert!(b.starts_with(b"P6"));
    let mut i = 2;
    let w = number(&b, &mut i);
    let h = number(&b, &mut i);
    assert!(w > 0 && h > 0 && number(&b, &mut i) == 255 && b[i] <= 32);
    let src = &b[i + 1..];
    assert_eq!(src.len(), w * h * 3);
    let mut dst = vec![0; src.len()];
    for by in (0..h).step_by(32) {
        for bx in (0..w).step_by(32) {
            for y in by..h.min(by + 32) {
                for x in bx..w.min(bx + 32) {
                    let s = (y * w + x) * 3;
                    let d = (x * h + y) * 3;
                    dst[d..d + 3].copy_from_slice(&src[s..s + 3]);
                }
            }
        }
    }
    let mut out = io::stdout().lock();
    write!(out, "P6\n{h} {w}\n255\n")?;
    out.write_all(&dst)
}
