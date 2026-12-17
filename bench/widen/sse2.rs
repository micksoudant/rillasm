use std::arch::x86_64::*;
use std::io::{self, Read, Write};

// SSE2 is in baseline x86-64. Both sums fit easily in u64 for one 64 KiB read.
fn count(bytes: &[u8]) -> u64 {
    let mut chunks = bytes.chunks_exact(16);
    let whole = unsafe {
        let high = _mm_set1_epi8(-128);
        let zero = _mm_setzero_si128();
        let mut sum = zero;
        for chunk in &mut chunks {
            let v = _mm_loadu_si128(chunk.as_ptr().cast());
            sum = _mm_add_epi64(sum, _mm_sad_epu8(_mm_and_si128(v, high), zero));
        }
        let mut lanes = [0u64; 2];
        _mm_storeu_si128(lanes.as_mut_ptr().cast(), sum);
        (lanes[0] + lanes[1]) >> 7
    };
    whole + chunks.remainder().iter().filter(|&&x| x > 127).count() as u64
}

fn main() -> io::Result<()> {
    let mut input = io::stdin().lock();
    let mut buf = [0u8; 65536];
    let mut total = 0u64;
    loop {
        let n = input.read(&mut buf)?;
        if n == 0 { break; }
        total = total.wrapping_add(count(&buf[..n]));
    }
    writeln!(io::stdout().lock(), "{}", total)
}
