"""Texto do livro. Quatro páginas em colunas de 8 pixels com quatro planos."""
import struct
from itertools import groupby

BOOK = 0x65abc
LIMIT = 0x715be
# Limites da capitular, posição da primeira linha, tinta e sombra.
PAGES = [(42,56,45,9,10),(43,56,44,7,5),(40,63,50,7,15),(40,65,52,4,11)]

def unpack(src,p):
    raw=bytearray()
    while len(raw)<14400:
        code=src[p]
        p+=1
        if code<128:
            raw+=src[p:p+code+1]
            p+=code+1
        elif code>128:
            raw.extend([src[p]]*(257-code))
            p+=1
    if len(raw)!=14400:
        raise ValueError("Tamanho de página incorreto")
    return raw

def pack(data):
    out=bytearray()
    for start in range(0,len(data),200):
        run=bytearray()
        def flush():
            while run:
                n=min(127,len(run))
                out.append(n-1)
                out.extend(run[:n])
                del run[:n]
        for val,series in groupby(data[start:start+200]):
            n=len(list(series))
            if n>=3 or (n==2 and not run):
                flush()
                while n>=2:
                    z=min(128,n)
                    out.extend((257-z,val))
                    n-=z
            run.extend([val]*n)
        flush()
    return out

def read(buf,x,y):
    addr=(x//8)*800+y
    return sum(((buf[addr+200*j]>>(7-x%8))&1)<<j for j in range(4))

def write(buf,x,y,color):
    addr=(x//8)*800+y
    mask=128>>(x%8)
    for j in range(4):
        p=addr+200*j
        buf[p]=(buf[p]&~mask) | (mask if color&(1<<j) else 0)

def render(buf,params,lines,font):
    end,bottom,y0,ink,shade=params
    for y in range(28,164):
        for x in range(8,135):
            if x<=end and y<=bottom:
                continue
            if read(buf,x,y)>3:
                write(buf,x,y,3)
    for row,line in enumerate(lines):
        y=y0+row*17
        x=end+3 if row==0 else 12
        if y>177: raise ValueError("Página muito longa")
        dots=set()
        for c in line:
            if c==' ':
                x+=5
                continue
            pixels=[(i,j) for j,byte in enumerate(font(c)) for i in range(8) if byte&(128>>i)]
            left=min(i for i,j in pixels)
            right=max(i for i,j in pixels)
            for i,j in pixels:
                dots.add((x+i-left,y+j+(j>=3)+(j>=6)))
                if j in (2,5): dots.add((x+i-left,y+j+1+(j>=3)))
            x+=right-left+2
        if x>134: raise ValueError(f"Linha muito longa no livro: {line} ({x})")
        for i,j in dots: write(buf,i,j+1,shade)
        for i,j in dots: write(buf,i,j,ink)

def compile_book(data,out,lines,font):
    starts=[BOOK+struct.unpack_from('>I',data,BOOK+4*i)[0] for i in range(8)]+[LIMIT]
    if len(lines)!=4: raise ValueError("O livro precisa de quatro páginas")
    for n,params in enumerate(PAGES):
        k=2*n+1
        a,b=starts[k:k+2]
        buf=unpack(data,a)
        render(buf,params,lines[n],font)
        payload=pack(buf)
        if len(payload)>b-a: raise ValueError(f"Página {n+1} excede o limite em {len(payload)-(b-a)} bytes")
        if unpack(payload,0)!=buf: raise ValueError("Falha ao recomprimir página")
        out[a:b]=payload.ljust(b-a,b'\0')
