#[no_mangle]
pub unsafe extern "C" fn toll(p: *const u16, n: i32, k: u16) -> u64 {
    let mut total = 0u64;
    for &x in std::slice::from_raw_parts(p, n as usize) {
        if x >= k {
            let d = u64::from(x - k) + 1;
            total += d * d;
        }
    }
    total
}
