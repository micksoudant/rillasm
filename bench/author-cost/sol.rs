#[no_mangle]
pub unsafe extern "C" fn toll(p: *const u16, n: i32, k: u16) -> u64 {
    let samples = unsafe { core::slice::from_raw_parts(p, n as usize) };
    let cutoff = i32::from(k) - 1;
    samples.iter().fold(0u64, |total, &sample| {
        let d = (i32::from(sample) - cutoff).max(0) as u64;
        total + d * d
    })
}
