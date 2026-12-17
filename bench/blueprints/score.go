package main
import("io";"os";"fmt")
type Stats struct{n uint64}
func(s *Stats)add(x,z,y byte){s.n+=3*uint64(x)+5*uint64(y)+7*uint64(z)}
func main(){b,_:=io.ReadAll(os.Stdin);s:=Stats{};for len(b)>=3{s.add(b[0],b[2],b[1]);b=b[3:]};fmt.Println(s.n)}
