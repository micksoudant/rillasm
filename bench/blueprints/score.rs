use std::io::Read;
struct Stats{n:u64}
impl Stats{fn add(&mut self,x:u8,z:u8,y:u8){self.n+=3*x as u64+5*y as u64+7*z as u64}}
fn main(){let mut b=vec![];std::io::stdin().read_to_end(&mut b).unwrap();let mut s=Stats{n:0};for p in b.chunks_exact(3){s.add(p[0],p[2],p[1])}println!("{}",s.n)}
