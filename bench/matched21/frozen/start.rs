#[no_mangle]
pub unsafe extern "C" fn rill_rebate(o:*mut u16,x:*const u16,k:u16,n:u64){
 for i in 0..n as usize { *o.add(i)=(*x.add(i)).wrapping_sub(k); }
}
#[no_mangle]
pub unsafe extern "C" fn rill_audit(x:*const u16,n:u64)->u64 {
 (0..n as usize).map(|i|*x.add(i) as u64*7).fold(0,u64::wrapping_add)
}
