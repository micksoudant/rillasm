"""Pure Python Skylark reference. Paint opaque layers from back to front."""
from array import array
from functools import lru_cache
from math import isqrt
import sys

W,H=480,270
INK,CREAM,GOLD,RED,MINT=0xff191632,0xfffff4d0,0xffffc054,0xffed564c,0xff79ffe3

# Seven 5-bit rows, top to bottom. Only the label and score characters are used.
ROWS=dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",map(bytes.fromhex, """
0e11111f111111 1e11111e11111e 0f10101010100f 1e11111111111e
1f10101e10101f 1f10101e101010 0f10101711110f 1111111f111111
0e04040404040e 0702020212120c 11121418141211 1010101010101f
111b1515111111 11191513111111 0e11111111110e 1e11111e101010
0e11111115120d 1e11111e141211 0f10100e01011e 1f040404040404
1111111111110e 11111111110a04 11111115151b11 11110a040a1111
11110a04040404 1f01020408101f 0e11131519110e 040c040404040e
1e01010e10101f 1e01010e01011e 02060a121f0202 1f10101e01011e
0e10101e11110e 1f010204080808 0e11110e11110e 0e11110f01010e
""".split()),strict=True))


def div(x,n):
    return x//n if x>=0 else -((-x)//n)


def wave(x,n):
    return n-abs(x%(2*n)-n)


def stripe(a,b,q):
    # Interpolate each channel separately.
    return 0xff000000 + sum((((a>>s & 255)*(256-q)+(b>>s & 255)*q)//256)<<s
                            for s in (0,8,16))


def rect(p,x,y,w,h,c):
    left=max(0,x)
    size=min(x+w,W)-left
    if size<=0 or h<=0: return
    row=array("I",[c])*size
    for j in range(max(y,0),min(y+h,H)):
        start=j*W+left
        p[start:start+size]=row


@lru_cache(maxsize=1)
def sky():
    p=array("I")
    for r in range(H):
        c=(stripe(0xff211c50,0xffa04e89,256*r//94) if r<94 else
           stripe(0xffa04e89,0xffff995a,256*min(92,r-94)//92))
        p.extend(array("I",[c])*W)
    for i in range(110):
        x,y=(23*i*i+57*i+51)%W,(41*i*i+97*i+7)%112
        if i%13:
            p[y*W+x]=0xffdfaec9
        else:
            rect(p,x-1,y,3,1,CREAM)
            rect(p,x,y-1,1,3,CREAM)
    for j in range(1,120):
        if j>=54 and j%7<=(j-54)//16: continue
        radius=isqrt(3599-(j-60)**2)+1
        rect(p,356-radius,85+j,2*radius,1,stripe(0xffffef9a,0xfffd7252,2*j))
    for j in range(12):
        x,y=83*j%463-26,98+37*j%85
        rect(p,x,y,36+7*j%43,1,0xffed8883)
        rect(p,x+7,y-2,22,2,0xffed8883)
    return p


@lru_cache(maxsize=32)
def ridge(layer,start):
    return tuple(132+25*layer+wave(x+73*layer,96)//2+wave(x+28*layer,47)//3+
                 wave(x+30,17)//3+wave(x+39*layer,7)//3
                 for x in range(start,start+W+1))


@lru_cache(maxsize=2)
def terrain(t):
    p=sky()[:]
    for layer,(speed,color,light) in enumerate(((14,0xff91447a,0xffbf5d7e),
                                                (9,0xff562f68,0xff72386e),
                                                (4,0xff302252,None))):
        line=ridge(layer,div(t,speed))
        column=array("I",[color])*H
        for x,y in enumerate(line[:-1]):
            top=x+W*y
            p[top::W]=column[y:]
            if light and line[x+1]>y:
                p[top]=p[top+W]=p[top+2*W]=light
    for i in range(65):
        j=i+div(t,16)
        x=8*j-div(t,2)
        y=238+wave(2*j,16)
        h=8+wave(41*j,17)+wave(17*j,13)
        rect(p,x-4,y,8,40,INK)
        rect(p,x-1,y-h,2,h+2,INK)
        for k,radius in enumerate((3,5,7)):
            for b in range(radius):
                rect(p,x-b,y-h+k*h//4+2*b,2*b+1,2,INK)
    return p


def ring(p,x,y,t):
    width=3+wave(t,28)//7
    for dy in range(-25,26):
        a=width-width*dy**2//625
        for offset,n,c in ((-a-2,4,0xffe25644),(a-1,4,0xffdb4c4a),
                           (-a-1,2,GOLD),(a,2,CREAM)):
            rect(p,x+offset,y+dy,n,1,c)
    for k in range(3):
        cx=x-19+17*k
        cy=y+wave(t+15*k,65)-32
        rect(p,cx-2,cy,5,1,GOLD)
        rect(p,cx,cy-2,1,5,CREAM)


def plane(p,y,t):
    for i in range(20):
        rect(p,67-3*i,y-1+wave(div(t,4)+i,4),2,2,CREAM if i<6 else 0xfff49e86)
    for i in range(34):
        h=33-i
        top=y-10+i*10//33
        rect(p,74+i,top,1,2+14*h//33,INK)
        if 2<=i<=31:
            rect(p,74+i,top+1,1,1+12*h//33,CREAM)
            rect(p,74+i,y-1,1,1+5*h//33,RED)
    for i in range(13):
        rect(p,84+i,y+1,1,12-i,INK)
        if i<11: rect(p,85+i,y,1,10-i,0xfff18b59)
    rect(p,76,y-7,5,2,RED)
    rect(p,80,y-5,4,2,RED)


def label(p,s,x,y,scale,c):
    for ch in s:
        for j,row in enumerate(ROWS.get(ch,())):
            for i in range(5):
                if row & (16>>i):
                    rect(p,x+i*scale,y+j*scale,scale,scale,c)
        x+=6*scale


def frame(t,y,points,best,lives,mode):
    """Render one 480 x 270 BGRA image given the post-update state with y in pixels."""
    p=terrain(t)[:]
    start=div(t,160)
    for i in range(start,start+4):
        x=140+160*i-t
        if -18<=x<500:
            target=74+wave(73*i+29,97)
            ring(p,x,max(119,target) if mode==0 else target,t)
    plane(p,y,t)
    score=f"{points%10000:04d}"
    if mode==0:
        for top,c in ((38,INK),(35,RED),(32,CREAM)):
            label(p,"SKYLARK",28,top,5,c)
        label(p,"FLY THROUGH THE GOLDEN RINGS",30,81,1,CREAM)
    else:
        for x,title,value in ((16,"RINGS",score),(394,"BEST",f"{best%10000:04d}")):
            label(p,title,x,13,1,MINT)
            label(p,value,x,24,2,CREAM)
        for i in range(3):
            rect(p,211+21*i,17,16,5,GOLD if i<lives else 0xff654064)
    if mode in (2,3):
        rect(p,132,88,216,79,INK)
        rect(p,132,88,216,2,GOLD)
        title,x=("PAUSED",188) if mode==3 else ("FLIGHT OVER",142)
        label(p,title,x,104,3,CREAM)
        label(p,score,217,137,2,MINT)
    if mode in (0,2):
        rect(p,158,219,164,23,0xff9a4059)
        rect(p,158,216,164,23,GOLD)
        label(p,"SPACE TO FLY",169,221,2,INK)
    label(p,"HOLD TO CLIMB",15,254,1,CREAM)
    label(p,"P PAUSE    ESC EXIT",352,254,1,CREAM)
    if sys.byteorder!="little": p.byteswap()
    return p.tobytes()
