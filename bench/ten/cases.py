"""Frozen byte oracles for the ten-task study. Every index starts at zero."""
from collections import Counter
from functools import lru_cache
from itertools import accumulate
import random
import re
import struct

BRIEF={
    1: "Start h=7. For each input byte x in order set h=(257*h+x+1) modulo 2^64. Return h. Caller prints decimal and LF.",
    2: "Read complete little-endian u16 words, ignoring a final odd byte. Rotate each word left within 16 bits by its zero-based word index modulo 16. Return the XOR of all results (initial 0). Caller prints unsigned decimal and LF.",
    3: "Write a streaming CLI. Count maximal runs of ASCII digits 0-9 in raw stdin, including runs crossing read boundaries. Print the count in decimal and LF. Read blocks of at most 4096 bytes, constant memory.",
    4: "Write a streaming CLI. For each raw stdin byte, output that byte XOR the previous input byte, using 0 before the first byte. Carry state across reads. Read blocks of at most 4096 bytes, constant memory. Raw stdout, no trailer.",
    5: "Repair the frame counter. A frame is a one-byte unsigned length L, L payload bytes, then one checksum byte. Count frames whose checksum equals the payload sum modulo 256. Advance past the full frame even on mismatch. Stop at a truncated tail. Return the count. Caller prints decimal and LF.",
    6: "Implement the sibling module. Map each unsigned byte x to min(255,3*x+2) in input order. Caller writes raw bytes.",
    7: "Fix the grayscale renderer. Input consists of complete 32-byte rows. Reverse the pixels within each row and invert each unsigned pixel x to 255-x. Preserve row order. Caller writes raw bytes.",
    8: "Update in place, in increasing order from i=1. Replace byte i with (original byte i + already updated byte i-1) modulo 256. Leave byte 0 unchanged if present. Caller writes raw bytes.",
    9: "Repair the record aggregation. For each byte x, add x to sum and 1 to n of bin x%16. All 16 bins start zeroed. Return the sum over zero-based bins i of sum*(i+1)+n*n modulo 2^64. Caller prints the result, then sum and n for each bin in order, one unsigned decimal number per line with LF after every number.",
    10: "Update samples in place. At zero-based i the input byte is value, tag=i%7 and weight=i%5+1. Replace value with (value+tag)*weight modulo 256. Preserve tag and weight. Caller writes updated value, tag, weight as three raw bytes per sample in order.",
}

SIZE=2**21
MASK=2**64-1


def decimal(n):
    return f"{n}\n".encode("ascii")


def expected(i,data):
    if i==1:
        h=7
        for x in data:
            h=(h*257+x+1)&MASK
        return decimal(h)
    if i==2:
        result=0
        for index,(word,) in enumerate(struct.iter_unpack("<H",data[:len(data)&~1])):
            shift=index%16
            result^=((word<<shift)|(word>>(16-shift)))&65535
        return decimal(result)
    if i==3:
        return decimal(sum(1 for _ in re.finditer(rb"[0-9]+",data)))
    if i==4:
        return bytes(a^b for a,b in zip(data,b"\0"+data))
    if i==5:
        good=pos=0
        while pos<len(data):
            end=pos+1+data[pos]
            if end>=len(data):
                break
            good+=sum(data[pos+1:end])%256==data[end]
            pos=end+1
        return decimal(good)
    if i==6:
        return data.translate(bytes(min(255,3*x+2) for x in range(256)))
    if i==7:
        if len(data)%32:
            raise ValueError("partial row")
        return b"".join(data[p:p+32][::-1] for p in range(0,len(data),32)).translate(bytes(range(255,-1,-1)))
    if i==8:
        return bytes(x%256 for x in accumulate(data))
    if i==9:
        histogram=Counter(data)
        counts=[sum(histogram[x] for x in range(j,256,16)) for j in range(16)]
        total=sum(n*x*(x%16+1) for x,n in histogram.items())
        sums=[sum(x*histogram[x] for x in range(j,256,16)) for j in range(16)]
        return decimal((total+sum(n*n for n in counts))&MASK)+b"".join(
            decimal(s)+decimal(n) for s,n in zip(sums,counts))
    if i==10:
        result=bytearray(3*len(data))
        result[::3]=bytes((v+j%7)*(j%5+1)%256 for j,v in enumerate(data))
        result[1::3]=bytes(range(7))*(len(data)//7)+bytes(range(len(data)%7))
        result[2::3]=bytes(range(1,6))*(len(data)//5)+bytes(range(1,len(data)%5+1))
        return bytes(result)
    raise ValueError(i)


def frame(payload,bad=False):
    return bytes([len(payload)])+payload+bytes([(sum(payload)+bad)%256])


PUBLIC={
    1: [b"\x00",b"AB",b"\xff\x01\x80"],
    2: [b"\x00\x80",b"\x01\x00\x01\x80",b"\x11\x22\xff"],
    3: [b"123",b"a0b12!",b"abc"],
    4: [b"abc",b"\xff\xff\x00",b"\x01\x02\x03"],
    5: [frame(b"A"),frame(b"xy",True)+frame(b""),frame(b"\xff\x04")+b"\x04Q"],
    6: [b"\x00\x01",bytes((84,85,255)),b"xy"],
    7: [bytes(range(32)),b"\xff"*32,bytes(range(64))],
    8: [bytes((1,2,3)),bytes((255,2,4)),b"a"],
    9: [b"\x01",bytes((1,17,1)),bytes((2,15,0))],
    10: [b"\x02",bytes((0,3,7)),b"\xff"*8],
}


def hidden(i,rng):
    yield b""
    if i==5:
        for raw in [b"\0",b"\0\0",b"\x00\x01",b"\x01\0",b"\xff"+b"x"*255,
                    frame(bytes(range(255))),frame(b"\xff"*255,True)+frame(b"x"),
                    frame(b"\x00\x01\xff")*300,frame(b"\x00",True)+frame(b"")*2,
                    frame(b"\xff")*2+b"\xff\0\0"]:
            yield raw
        for n in [3,15,31,64,257,1025]:
            yield b"".join(frame(rng.randbytes(rng.randrange(256)),j%3==0) for j in range(n))+b"\x04\x00"
    elif i==7:
        yield bytes(range(255,-1,-1))
        yield b"\x00"*32+b"\x80"*32
        yield b"\xff"+b"\0"*62+b"\x01"
        for rows in [1,2,3,7,15,16,31,32,127,128,129,512,2049]:
            yield rng.randbytes(rows*32)
    else:
        yield bytes(range(256))
        yield bytes(range(255,-1,-1))
        if i==3:
            yield b"0"*8193
            yield b"\x00"*4095+b"99"+b"\xff"*4095
            yield b" :0/9:0\x009\r\n" + "١٢３".encode()
            yield b"1a"*32769
        elif i==2:
            yield b"\xff"
            yield b"\x01\x80"*17
            yield b"\x00\x80"*15+b"\x01\0"
            yield b"\xff\xff"*256+b"\x01"
        else:
            yield b"\xff"*65537
            yield b"\x00"*4097
            yield b"\x01\x80\xff\0"*256
            yield b"\0"*4095+b"\xff\x03\x02\x01"
        for n in [1,2,7,31,32,33,4095,4096,4097,65539]:
            yield rng.randbytes(n)


def inputs(i,group):
    rng=random.Random(310481+i)
    if group=="public":
        yield from PUBLIC[i]
    elif group=="hidden":
        yield from hidden(i,rng)
    elif group=="speed":
        rng.seed(726047+i)
        if i==5:
            data=bytearray()
            while len(data)<SIZE:
                data.extend(frame(rng.randbytes(rng.randrange(256)),rng.randrange(4)==0))
            yield bytes(data[:SIZE])
        else:
            yield rng.randbytes(SIZE)
    else:
        raise ValueError(group)


@lru_cache(maxsize=30)
def _pairs(i,group):
    return tuple((data,expected(i,data)) for data in inputs(i,group))


def cases(i,group):
    yield from _pairs(i,group)
