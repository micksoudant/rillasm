#![no_std]
use core::slice::from_raw_parts as view;

// All inputs are initialized, disjoint slices of length n, including at n=0.
#[no_mangle]
pub unsafe extern "C" fn rust_rill_dot(a: *const u32, b: *const u32, n: usize) -> u32 {
    view(a, n)
        .iter()
        .zip(view(b, n))
        .fold(0, |s, (&x, &y)| s.wrapping_add(x.wrapping_mul(y)))
}
#[no_mangle]
pub unsafe extern "C" fn rust_rill_mix(
    out: *mut u32,
    a: *const u32,
    b: *const u32,
    gain: u32,
    n: usize,
) {
    for ((o, &x), &y) in core::slice::from_raw_parts_mut(out, n)
        .iter_mut()
        .zip(view(a, n))
        .zip(view(b, n))
    {
        *o = x.wrapping_mul(gain).wrapping_add(y)
    }
}
#[no_mangle]
pub unsafe extern "C" fn rust_rill_distance(a: *const u32, b: *const u32, n: usize) -> u32 {
    view(a, n).iter().zip(view(b, n)).fold(0, |s, (&x, &y)| {
        let d = x.wrapping_sub(y);
        s.wrapping_add(d.wrapping_mul(d))
    })
}
#[no_mangle]
pub unsafe extern "C" fn rust_rill_checksum(a: *const u32, n: usize) -> u32 {
    view(a, n).iter().fold(0, |s, &x| {
        s.wrapping_add((x ^ 2654435769).wrapping_mul(16777619))
    })
}
