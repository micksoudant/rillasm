use std::arch::x86_64::*;
use std::io::{self, Read, Write};

fn energy(bytes: &[u8]) -> u64 {
    assert!(bytes.len() <= 65536);
    let mut chunks = bytes.chunks_exact(32);
    // Each load is in bounds. Baseline x86-64 includes SSE2.
    let whole = unsafe {
        let zero = _mm_setzero_si128();
        let mask = _mm_set1_epi16(255);
        let mut acc = [zero; 4];
        for chunk in &mut chunks {
            for i in 0..2 {
                let v = _mm_loadu_si128(chunk.as_ptr().add(16*i).cast());
                let lo = _mm_and_si128(v, mask);
                let hi = _mm_srli_epi16(v, 8);
                acc[2*i] = _mm_add_epi32(acc[2*i], _mm_madd_epi16(lo, lo));
                acc[2*i+1] = _mm_add_epi32(acc[2*i+1], _mm_madd_epi16(hi, hi));
            }
        }
        let a = _mm_add_epi32(acc[0], acc[1]);
        let b = _mm_add_epi32(acc[2], acc[3]);
        let mut lanes = [0u32; 4];
        _mm_storeu_si128(lanes.as_mut_ptr().cast(), _mm_add_epi32(a, b));
        lanes.iter().sum::<u32>()
    };
    whole as u64 + chunks.remainder().iter().map(|&x| (x as u64) * (x as u64)).sum::<u64>()
}

fn main() -> io::Result<()> {
    let mut input = io::stdin().lock();
    let mut buf = [0u8; 65536];
    let mut total = 0u64;
    loop {
        let n = input.read(&mut buf)?;
        if n == 0 { break; }
        total = total.wrapping_add(energy(&buf[..n]));
    }
    writeln!(io::stdout().lock(), "{}", total)
}
