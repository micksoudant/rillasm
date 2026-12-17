#![no_std]
use core::slice::{from_raw_parts as read, from_raw_parts_mut as write};

#[no_mangle]
pub unsafe extern "C" fn rill_dot(x: *const u32, y: *const u32, n: usize) -> u32 {
    read(x,n).iter().zip(read(y,n)).fold(0, |s,(a,b)| s.wrapping_add(a.wrapping_mul(*b)))
}

#[no_mangle]
pub unsafe extern "C" fn rill_clip(o: *mut u32, x: *const u32, k: u32, n: usize) {
    for (out,&v) in write(o,n).iter_mut().zip(read(x,n)) { *out = v.min(k); }
}

#[no_mangle]
pub unsafe extern "C" fn rill_gain(x: *const u16, o: *mut u16, m: u16, b: u16, n: usize) {
    for (out,&v) in write(o,n).iter_mut().zip(read(x,n)) {
        *out = v.wrapping_mul(m).wrapping_add(b);
    }
}
