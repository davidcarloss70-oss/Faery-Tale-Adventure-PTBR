"""Compilador da tradução de The Faery Tale Adventure, Mega Drive."""
from pathlib import Path
import json
import hashlib
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
HASH = "3041ea2a9e62ed8896f925b7d52c829ff86ac08df2f6ab78f70cfc749c34db94"
OUT = ROOT / "ROM/Faery-PTBR.bin"
PATCH = ROOT / "Patches/Faery-PTBR-previa.ips"
TEXT = ROOT / "Textos/pt-BR.json"
GROUPS = [('itens',0x1b666,0x1b7b8),('viagem',0x1c088,0x1c1a6),('loja',0x1c1da,0x1c2de),('eventos',0x1c2fa,0x1c7c0),('lugares',0x1c88a,0x1cb6a),('interiores',0x1cb6a,0x1cdd8),('falas',0x1d3e2,0x1e742)]
TABLE = 0x1cdee
END = 0x1d3e2
# Os deslocamentos são relativos ao operando. Redistribuímos espaço entre
# mensagens contíguas sem deslocar o código.
MOVED = {0x9cb8: (0x875a, 0x9cba), 0x9e06: (0x9d46, 0x9e08),
         0x9dc4: (0x9d8e, 0x9dca), 0x9dca: (0x9d7e, 0x9dd6),
         0x9dd0: (0x9d6e, 0x9de0)}
FIXED = frozenset("52d0 5300 530c 5324 7478 7480 7cd0 7cd8 987e 98a4 98b8 98c4 98de 9900 9916 992c 9942 9974 9984 99ac 99cc 9a10 9a20 9a54 9a86 9ab0 9ade 9af6 9b20 9b62 9b9a 9bd8 9c12 9c34 9c60 9c6a 9c6e 9c74 9c7e 9c84 9c88 9ca8 9cac 9cb0 9cb8 9cc0 9cc4 9cc8 9cd2 9cd6 9ce6 9cf2 9cfa 9d10 9dbc 9dc4 9dca 9dd0 9de8 9e00 9e06 9e0c a0ba a104 a178 a1c0 a224 a26e a2bc a322 a384 a800 a80e af38 af44 af50 af5c af66 af72 b65c bac6 bae0 bc7c bc8a bcd0 c46c e654 e66e e688 e6bc fb6e fb88 fba2 10160 10812 10830 1083c 1085c 1086a 11832 11848 118a6 118c8 118e6 11902 11918 1193a 11958 119a0 119b6 119d0".split())
# As bordas [\]^, a seta, os algarismos e o marcador % ficam intocados.
ACCENTS = dict(zip("áàâãéêíóôõúç", "$*+&/;<=>@#"+chr(96)))
FONT = 0x12ac2

def read_rom():
    for file in (ROOT / "ROM").iterdir():
        if file.is_file() and file.stat().st_size == 524288:
            data = file.read_bytes()
            if hashlib.sha256(data).hexdigest() == HASH:
                return data
    raise ValueError("Coloque a ROM original compatível em ROM/.")

def glyph(c):
    return FONT + ord(c) - 32 - int(c > 'O')

def write_font(out):
    for c, slot in ACCENTS.items():
        base = "aaaaeeiooouc"["áàâãéêíóôõúç".index(c)]
        pos = glyph(base)
        pixels = bytearray(out[pos:pos+720:90])
        if c == "ç":
            pixels[6:8] = bytes([0x3e,0x18])
        elif c == "í":
            pixels[:] = bytes.fromhex('0c18003818183c00')
        else:
            if c in "ãõ": mark = (0x32, 0x4c)
            elif c in "âêô": mark = (0x18, 0x24)
            elif c == "à": mark = (0x30, 0x18)
            else: mark = (0x0c, 0x18)
            pixels[:2] = bytes(mark)
        idx = glyph(slot)
        out[idx:idx+720:90] = pixels

def encode(s):
    if any(c in ACCENTS.values() or (c != '\r' and not 32 <= ord(c) <= 122 and c not in ACCENTS) for c in s):
        raise ValueError(f"Caractere sem glifo em {s!r}")
    return ''.join(ACCENTS.get(c,c) for c in s).encode('ascii')

def put(out, a, b, data, name):
    if len(data) > b-a:
        raise ValueError(f"{name} excede o espaço em {len(data)-(b-a)} byte(s)")
    out[a:b] = data.ljust(b-a,b'\0')

def groups(data, out, tr):
    for k,a,b in GROUPS:
        original = data[a:b].split(b'\0')
        values = tr[k]
        if original[-1] or len(values)!=sum(bool(v) for v in original):
            raise ValueError("Número de entradas incorreto em "+k)
        rows = iter(values)
        block = bytearray()
        for src in original[:-1]:
            if src:
                s = next(rows)
                if not s or s.count('%') != src.count(b'%') or s.count('\r') != src.count(b'\r'):
                    raise ValueError(f"Marcador alterado em {s}")
                if k in ('viagem','loja'):
                    price = src[20:24].decode() if k=='loja' and src[20:22].strip().isdigit() else '    '
                    s = '^  '+s.ljust(17)+price+'^'
                    if len(s)!=25: raise ValueError(s)
                if len(s.replace('%','Phillip'))>199 or any(len(w)>20 for w in s.split()):
                    raise ValueError(s)
                block.extend(encode(s))
            block.append(0)
        put(out,a,b,block,k)

def scenes(data,out,tr):
    block = bytearray(38)
    if len(tr)!=19: raise ValueError("Quantidade de cenas alterada")
    for i, lines in enumerate(tr):
        old = TABLE+int.from_bytes(data[TABLE+2*i:TABLE+2*i+2],'big')
        src = data[old:data.index(0,old)].split(b'\x80')
        coords = [b''] if src[0] else []
        coords += [b'\x80'+item[:2] for item in src[1:]]
        if len(lines)!=len(coords): raise ValueError(f"Linhas da cena {i}")
        struct.pack_into('>H',block,2*i,len(block))
        for j,(xy,s) in enumerate(zip(coords,lines)):
            x = xy[1] if xy else {9:15,10:23,12:15,15:15,16:23,18:16}[i]
            if x+len(s)>34: raise ValueError(f"Cena {i} linha {j} extensa: {s}")
            block.extend(xy+encode(s))
        block.append(0)
    put(out,TABLE,END,block,'Cenas')

def checksum_ea(data):
    # Soma de longwords até o início da rotina de validação, exceto 0x18C.
    return (sum(x[0] for x in struct.iter_unpack(">I",data[:0x7ee38]))
            - struct.unpack_from(">I",data,0x18c)[0]) & 0xffffffff

def checksum(data):
    return sum(x[0] for x in struct.iter_unpack(">H",data[512:])) & 65535

def build(data,tr):
    if hashlib.sha256(data).hexdigest()!=HASH:
        raise ValueError("ROM incompatível")
    out=bytearray(data)
    write_font(out)
    from livro import compile_book
    def font(c):
        p=glyph(chr(encode(c)[0]))
        return out[p:p+720:90]
    compile_book(data,out,tr['livro'],font)
    groups(data,out,tr)
    scenes(data,out,tr['cenas'])
    for old,(operand,new) in MOVED.items():
        if operand+struct.unpack_from('>h',data,operand)[0]!=old:
            raise ValueError("Ponteiro inesperado")
        struct.pack_into('>h',out,operand,new-operand)
    if set(tr['fixos'])!=FIXED:
        raise ValueError("Lista de endereços de texto alterada")
    for key,s in tr['fixos'].items():
        a=int(key,16)
        b=data.index(0,a)+1
        src=data[a:b-1]
        if b%2 and data[b]==0: b+=1
        if src.count(b'%')!=s.count('%') or (src.startswith(b'^') and (len(s)!=25 or s[0]+s[-1]!='^^')):
            raise ValueError(f"Marcadores em {key}")
        a=MOVED.get(a,(0,a))[1]
        b=MOVED.get(b,(0,b))[1]
        put(out,a,b,encode(s)+b'\0',key)
    if len(out)!=len(data): raise ValueError("Tamanho alterado")
    import credito
    credito.aplicar(out, 0x7f000)
    struct.pack_into('>I',out,0x7ee54,checksum_ea(out))
    struct.pack_into('>H',out,398,checksum(out))
    return bytes(out)

def ips(data,out):
    buf=bytearray(b'PATCH')
    i=0
    while i<len(data):
        if data[i]==out[i]:
            i+=1
            continue
        a=i
        while i<len(data) and data[i]!=out[i] and i-a<65535:
            i+=1
        buf+=a.to_bytes(3,'big')+(i-a).to_bytes(2,'big')+out[a:i]
    return bytes(buf+b'EOF')

def main():
    tr=json.loads(TEXT.read_text(encoding='utf-8-sig'))
    data=read_rom()
    out=build(data,tr)
    patch=ips(data,out)
    if '--verificar' not in sys.argv:
        if OUT.exists() and OUT.read_bytes()==data: raise ValueError("Saída contém a ROM original")
        OUT.write_bytes(out)
        PATCH.write_bytes(patch)
    print(sum(len(l) for l in tr.values()),"entradas. Checksum %04X. IPS %d bytes."%(checksum(out),len(patch)))
    print(hashlib.sha256(out).hexdigest())

if __name__=='__main__':
    main()
