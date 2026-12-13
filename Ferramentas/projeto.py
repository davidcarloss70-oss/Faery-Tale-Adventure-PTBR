"""Modelo de edição. O jogo e o patch distribuído são sempre somente leitura."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unicodedata
import compilar as c

FROZEN = getattr(sys, 'frozen', False)
ROOT = Path(sys.executable).parent if FROZEN else c.ROOT
BASE = Path(sys._MEIPASS)/'Textos/pt-BR.json' if FROZEN else c.TEXT
LABELS = dict(falas='Diálogos', eventos='Eventos', itens='Itens', loja='Loja',
              viagem='Viagem', lugares='Lugares', interiores='Interiores',
              livro='Livro', cenas='Cenas', fixos='Mensagens fixas')
COLUMNS = {k:b-a for k,a,b in c.GROUPS}
TERMINATORS = dict(itens=37, eventos=40, lugares=28, interiores=24, falas=65)
# Capacidades medidas na revisão original após o remanejamento feito pelo compilador.
LIMITS = dict(zip(sorted(c.FIXED, key=lambda h:int(h,16)), [
    47,11,23,39,7,7,7,7,37,19,11,25,33,21,21,21,49,15,39,31,
    67,15,51,49,41,45,23,41,65,55,61,57,33,43,9,3,5,9,5,3,
    31,3,3,9,5,3,3,9,3,13,11,7,21,15,13,11,9,7,23,7,3,7,
    73,115,71,99,73,77,101,97,87,13,11,11,11,11,9,11,13,
    11,11,5,13,9,9,77,25,25,25,21,25,25,25,5,29,11,29,13,
    11,21,21,33,29,27,21,33,29,21,21,25,21], strict=True))
# Há seis continuações de texto logo após um nome variável.
CONT = {9:15,10:23,12:15,15:15,16:23,18:16}
CAPS = "OTPG"

def norm(s):
    return ''.join(x for x in unicodedata.normalize('NFD',s.casefold())
                   if not unicodedata.combining(x))

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)

def text(tr, key):
    k,i = key
    v = tr[k][i]
    return '\n'.join(v) if isinstance(v,list) else v.replace('\r','\n')

def title(key):
    k,i=key
    return LABELS[k]+'  '+(f'{i+1:02d}' if isinstance(i,int) else '0x'+i.upper())

def check_shape(base,tr):
    if not isinstance(tr,dict) or set(base)!=set(tr):
        raise ValueError("O JSON precisa conter todas as categorias do Faery Tale.")
    for k,items in base.items():
        group=tr[k]
        if type(group)!=type(items) or len(group)!=len(items):
            raise ValueError("Quantidade ou formato incorreto em "+LABELS[k])
        if isinstance(items,dict) and set(group)!=set(items):
            raise ValueError("Os endereços fixos foram alterados.")
        for v in group.values() if isinstance(group,dict) else group:
            if k in ('livro','cenas'):
                if not isinstance(v,list) or not v or not all(isinstance(s,str) and '\n' not in s and '\r' not in s for s in v):
                    raise ValueError("Linhas inválidas em "+LABELS[k])
            elif not isinstance(v,str) or '\n' in v:
                raise ValueError("Texto inválido em "+LABELS[k])

def references(data):
    en={}
    for k,a,b in c.GROUPS:
        index=0
        for raw in data[a:b].split(b'\0'):
            if raw:
                en[k,index]=raw.decode('ascii').replace('\r','\n')
                index+=1
    for addr in c.FIXED:
        a=int(addr,16)
        en['fixos',addr]=data[a:data.index(0,a)].decode('ascii')
    for i in range(19):
        addr=c.TABLE+2*i
        p=c.TABLE+int.from_bytes(data[addr:addr+2],'big')
        parts=data[p:data.index(0,p)].split(b'\x80')
        lines=([parts[0]] if parts[0] else [])+[part[2:] for part in parts[1:]]
        en['cenas',i]='\n'.join(line.decode('ascii') for line in lines)
    return en

class Project:
    def __init__(self, root=ROOT):
        self.root=root
        self.folder=root/'Edicoes'
        self.file=self.folder/'pt-BR.json'
        self.base=load(BASE)
        self.keys=[(k,i) for k in LABELS for i in
                   (sorted(c.FIXED,key=lambda h:int(h,16)) if k=='fixos' else range(len(self.base[k])))]
        self.en={}
        self.rom=None
        self.rom_name=''
        self.tr=copy.deepcopy(self.base)
        self.snapshot=self.file.read_bytes() if self.file.exists() else None
        if self.snapshot is not None:
            self.import_json(self.file)
        self.saved=copy.deepcopy(self.tr)
        directory=root/'ROM'
        if directory.is_dir():
            for path in directory.iterdir():
                try:
                    if path.is_file() and path.stat().st_size==524288:
                        self.open_rom(path)
                        break
                except (OSError, ValueError):
                    pass

    def import_json(self,path):
        tr=load(path)
        check_shape(self.base,tr)
        self.tr=tr

    def open_rom(self,path):
        if path.stat().st_size!=524288:
            raise ValueError("Use a ROM original descompactada de 524.288 bytes.")
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=c.HASH:
            raise ValueError("ROM incompatível. Use a edição original USA/Europe, CRC32 963F4969.")
        self.en=references(data)
        self.rom=data
        self.rom_name=path.name

    def set(self,key,s):
        k,i=key
        self.tr[k][i]=s.split('\n') if k in ('cenas','livro') else s.replace('\n','\r')

    def capacity(self,k):
        if k in TERMINATORS:
            return COLUMNS[k]-TERMINATORS[k]-sum(map(len,self.tr[k]))
        if k=='cenas':
            return c.END-c.TABLE-38-19-3*(sum(map(len,self.base[k]))-len(CONT))-sum(
                len(s) for lines in self.tr[k] for s in lines)

    def info(self,key):
        k,i=key
        s=text(self.tr,key)
        old=text(self.base,key)
        room=self.capacity(k)
        if k=='fixos':
            return f'{len(s)} / {LIMITS[i]} caracteres'
        if k in ('viagem','loja'):
            return f'{len(s)} / 17 caracteres'
        if k=='livro':
            return f'Inicial fixa “{CAPS[i]}”   ·   {len(self.tr[k][i])} linhas   ·   Confira a largura com a ROM'
        return f'{len(s)} caracteres   ·   {room} bytes livres na categoria'

    def problem(self,key):
        k,i=key
        s,old=text(self.tr,key),text(self.base,key)
        if s==old:
            return ''
        if not old.strip():
            return "Este controle é protegido."
        if not s.strip():
            return "Preencha o texto."
        if s.count('%')!=old.count('%'):
            return "Preserve o sinal % que insere o nome do herói."
        if k!='livro' and s.count('\n')!=old.count('\n'):
            return "Mantenha a quantidade original de linhas."
        if k in ('cenas','fixos'):
            for line,ref in zip(s.split('\n'),old.split('\n')):
                if not ref and line:
                    return "Mantenha a linha reservada para o nome do herói."
                if ref and (line.startswith(' ')!=ref.startswith(' ') or line.endswith(' ')!=ref.endswith(' ')):
                    return "Mantenha os espaços de junção no começo e no fim."
        if old.startswith('^') and (len(s)!=25 or s[0]+s[-1]!='^^'):
            return "A janela precisa de 25 caracteres, incluindo as duas bordas ^."
        for ch in '[]\\^':
            if ch in s and (not old.startswith('^') or ch!='^' or s.count(ch)!=2):
                return "Os sinais de borda são reservados."
        for ch in set(s)-{'\n'}:
            try:
                c.encode(ch)
            except ValueError:
                return f'A fonte não possui o caractere “{ch}”.'
        if k=='fixos' and len(s)>LIMITS[i]:
            return f'Limite de {LIMITS[i]} caracteres neste endereço.'
        if k=='fixos' and i in ('7478','7480','7cd0','7cd8') and len(s)!=6:
            return "Use seis caracteres no menu, completando com espaços."
        if k in ('viagem','loja') and len(s)>17:
            return "Use até 17 caracteres para preservar as bordas e os preços."
        if k=='cenas':
            for n,line in enumerate(self.tr[k][i]):
                start=CONT[i] if i in CONT and not n else (10 if i in (6,7) else 8)
                if i==5 and n==2: start=13
                if i==17: start=12 if n==0 else 9
                if i==18 and n==1: start=9
                if len(line)+start>34:
                    return f'Linha {n+1} excede o limite de {34-start} caracteres.'
        if k in TERMINATORS or k=='fixos':
            if len(s.replace('%','Phillip'))>199 or any(len(w)>20 for w in s.split()):
                return "Reduza o texto ou uma palavra com mais de 20 caracteres."
        free=self.capacity(k)
        if free is not None and free<0:
            return f'Faltam {-free} bytes nesta categoria. Encurte uma ou mais entradas.'
        return ''

    def issues(self):
        return {key:v for key in self.keys if (v:=self.problem(key))}

    def verify(self):
        issues=self.issues()
        if issues:
            key=next(iter(issues))
            raise ValueError(title(key)+' — '+issues[key])
        if self.rom is None:
            raise ValueError("Selecione a ROM original para concluir a validação.")
        return c.build(self.rom,self.tr)

    def save(self):
        check_shape(self.base,self.tr)
        raw=(json.dumps(self.tr,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
        previous=self.file.read_bytes() if self.file.exists() else None
        if previous!=self.snapshot:
            raise ValueError("O JSON mudou em outro programa. Exporte uma cópia antes de reabrir.")
        if previous is not None and previous!=raw:
            atomic(self.folder/'pt-BR.anterior.json',previous)
        atomic(self.file,raw)
        self.snapshot=raw
        self.saved=copy.deepcopy(self.tr)

    def outputs(self):
        return self.folder/'Faery-PTBR.bin', self.folder/'Faery-PTBR.ips'

    def generate(self):
        data=self.verify()
        rom,patch=self.outputs()
        for path in (rom,patch):
            if path.exists() and path.stat().st_size==524288 and path.read_bytes()==self.rom:
                raise ValueError("O destino contém uma ROM original. Mova-a para ROM antes de gerar.")
        blob=c.ips(self.rom,data)
        self.save()
        atomic(rom,data)
        atomic(patch,blob)
        return rom,patch
