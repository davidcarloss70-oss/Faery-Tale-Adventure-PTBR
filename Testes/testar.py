import copy
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"Ferramentas"))
import compilar as c
import livro

def apply(data, ips):
    assert ips[:5]==b"PATCH"
    result=bytearray(data)
    p=5
    while ips[p:p+3]!=b'EOF':
        addr=int.from_bytes(ips[p:p+3],"big")
        size=int.from_bytes(ips[p+3:p+5],"big")
        assert 0<size<=len(data)-addr
        p+=5
        result[addr:addr+size]=ips[p:p+size]
        p+=size
    assert p+3==len(ips)
    return result

class Teste(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=c.read_rom()
        cls.tr=json.loads(c.TEXT.read_text(encoding='utf-8-sig'))
        cls.out=c.build(cls.data,cls.tr)

    def test_patch(self):
        self.assertEqual(apply(self.data,c.PATCH.read_bytes()),self.out)
        self.assertEqual(c.OUT.read_bytes(),self.out)
        self.assertEqual(len(self.out),524288)

    def test_somas(self):
        for data in (self.data,self.out):
            self.assertEqual(c.checksum(data),struct.unpack_from('>H',data,398)[0])
            self.assertEqual(c.checksum_ea(data),struct.unpack_from('>I',data,0x7ee54)[0])

    def test_runa_bordas_e_precos(self):
        self.assertEqual(self.out[0xcfd2:0xcff3],self.data[0xcfd2:0xcff3])
        self.assertEqual(self.out[0x1c1a6:0x1c1da],self.data[0x1c1a6:0x1c1da])
        for char in '[]^\\0123456789ABCDEFGHJKLMNPRSTVWXYZ':
            p=c.glyph(char)
            self.assertEqual(self.out[p:p+720:90],self.data[p:p+720:90])
        for p in list(range(0x1c088,0x1c1a6,26))+list(range(0x1c1da,0x1c2de,26)):
            self.assertEqual(self.out[p:p+1]+self.out[p+24:p+26],b'^^\0')
        for p in range(0x1c1da,0x1c2c4,26):
            self.assertEqual(self.out[p+20:p+24],self.data[p+20:p+24])
        self.assertEqual(self.out[0x1c2c4:0x1c2de],b'^  Nada, obrigado.      ^\0')

    def test_ponteiros(self):
        for old,(addr,target) in c.MOVED.items():
            self.assertEqual(addr+struct.unpack_from('>h',self.out,addr)[0],target)
            self.assertEqual(self.out[target:self.out.index(0,target)],c.encode(self.tr['fixos'][f'{old:x}']))
        for i in range(19):
            def coords(data):
                p=c.TABLE+struct.unpack_from('>H',data,c.TABLE+i*2)[0]
                self.assertTrue(c.TABLE+38<=p<c.END)
                return [line[:2] for line in data[p:data.index(0,p)].split(b'\x80')[1:]]
            self.assertEqual(coords(self.out),coords(self.data))

    def test_livro(self):
        for i in range(8):
            a=livro.BOOK+struct.unpack_from('>I',self.data,livro.BOOK+i*4)[0]
            b=livro.BOOK+struct.unpack_from('>I',self.data,livro.BOOK+i*4+4)[0] if i<7 else livro.LIMIT
            if i%2==0:
                self.assertEqual(self.out[a:b],self.data[a:b])
            else:
                before=livro.unpack(self.data,a)
                after=livro.unpack(self.out,a)
                self.assertNotEqual(before,after)
                x,y,*_=livro.PAGES[i//2]
                for col in range(x+1):
                    for row in range(y+1):
                        self.assertEqual(livro.read(before,col,row),livro.read(after,col,row))

    def test_limites(self):
        for key,val in [('falas','sem nome'),('itens','x'*21),('loja','x'*18)]:
            tr=copy.deepcopy(self.tr)
            tr[key][0]=val
            with self.assertRaises(ValueError):
                c.build(self.data,tr)
        with self.assertRaises(ValueError):
            c.build(self.out,self.tr)

if __name__=="__main__":
    unittest.main(verbosity=2)
