#![no_std]
#[no_mangle]
pub extern "C" fn x(a:u64,b:u64)->u64{((a as u128*b as u128)>>64)as u64}
