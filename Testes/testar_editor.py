"""Testes do editor em pastas temporárias, sem alterar os arquivos publicados."""
import copy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Ferramentas'))
import compilar as c
from projeto import Project, LIMITS, text
from editor import Editor
from testar import apply

class Revisao(TestCase):
    def setUp(self):
        work=TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.p=Project(self.root)

    def rom(self):
        self.p.open_rom(next(f for f in (c.ROOT/'ROM').iterdir()
                             if f.is_file() and f.read_bytes()==c.read_rom()))

    def test_rascunho(self):
        p=self.p
        p.set(('itens',0),'Faca')
        p.save()
        p.set(('itens',0),'Punhal')
        p.save()
        self.assertEqual(Project(self.root).tr['itens'][0],'Punhal')
        p.import_json(p.folder/'pt-BR.anterior.json')
        self.assertEqual(p.tr['itens'][0],'Faca')
        with self.assertRaises(ValueError): p.verify()
        p.file.write_text('{}')
        with self.assertRaises(ValueError): p.save()
        before=copy.deepcopy(p.tr)
        with self.assertRaises(ValueError): p.import_json(p.file)
        self.assertEqual(p.tr,before)

    def test_controles(self):
        for k,i,bad in [('eventos',0,'Fome'),('fixos','e654','sem bordas'),
                        ('cenas',8,'controle'),('loja',1,'A'*18),('falas',15,'Com % mas uma linha'),
                        ('itens',0,'Coração €'),('cenas',0,'\n'.join(['x'*30]*8))]:
            p=Project(self.root)
            p.set((k,i),bad)
            self.assertTrue(p.problem((k,i)),(k,i))
        with self.assertRaises(ValueError): self.p.open_rom(c.OUT)

    def test_espaco(self):
        self.rom()
        p=self.p
        self.assertFalse(p.issues())
        self.assertEqual(p.verify(),c.OUT.read_bytes())
        self.assertEqual(len(p.keys),341)
        self.assertEqual(len(p.en),337)
        for key,n in LIMITS.items():
            a=int(key,16)
            b=p.rom.index(0,a)+1
            if b%2 and not p.rom[b]: b+=1
            self.assertEqual(n,c.MOVED.get(b,(0,b))[1]-c.MOVED.get(a,(0,a))[1]-1)
        for k in ['itens','eventos','lugares','interiores','falas','cenas']:
            self.assertGreaterEqual(p.capacity(k),0)
        p.set(('itens',0),'a'*20)
        self.assertTrue(p.problem(('itens',0)))

    def test_geracao(self):
        self.rom()
        p=self.p
        p.set(('fixos','11832'),'Aperte START!')
        f,g=p.generate()
        self.assertEqual(apply(p.rom,g.read_bytes()),f.read_bytes())
        self.assertNotEqual(c.OUT.read_bytes(),f.read_bytes())
        self.assertEqual(f.read_bytes()[0x11832:0x1183f],b'Aperte START!')
        f.write_bytes(p.rom)
        with self.assertRaises(ValueError): p.generate()
        self.assertEqual(f.read_bytes(),c.read_rom())

    def test_janela(self):
        ui=Editor(self.root)
        ui.withdraw()
        self.addCleanup(ui.destroy)
        ui.update()
        self.assertEqual(len(ui.tree.get_children()),341)
        ui.category.set('Itens')
        ui.update()
        self.assertEqual(ui.key(),('itens',0))
        ui.edit.replace('1.0','end-1c','Faca')
        ui.tree.selection_set(ui.tree.get_children()[1])
        ui.update()
        self.assertEqual(ui.p.tr['itens'][0],'Faca')
        ui.search.set('faca')
        ui.update()
        self.assertEqual(ui.edit.get('1.0','end-1c'),'Faca')
        ui.clear()
        ui.filter.set('Modificados')
        ui.update()
        self.assertEqual(len(ui.tree.get_children()),1)
        ui.save()
        self.assertEqual(Project(self.root).tr['itens'][0],'Faca')
        ui.revert(True)
        ui.update()
        self.assertEqual(ui.p.tr['itens'][0],'Adaga')
        ui.clear()
        self.rom()
        ui.p.open_rom(c.ROOT/'ROM'/self.p.rom_name)
        ui.search.set('dirk')
        ui.update()
        self.assertEqual(ui.ref.get('1.0','end-1c'),'Dirk')
        ui.clear()
        ui.filter.set('Protegidos')
        ui.update()
        self.assertEqual(ui.edit['state'],'disabled')
        ui.clear()
        ui.update()
        with patch('editor.messagebox.showinfo') as result:
            ui.generate()
            self.assertTrue(result.called)
        self.assertEqual(ui.p.outputs()[0].read_bytes(),c.OUT.read_bytes())

if __name__=='__main__':
    main(verbosity=2)
