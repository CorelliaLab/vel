"""Run with python -m unittest -v. All damage is confined to temp copies."""
import unittest, tempfile, shutil, json, re
from pathlib import Path
from vel.core import verify
from vel.logic import serial
from vjtag.importer import load

ROOT=Path(__file__).parent
def check(r,key):
    return next(x for x in r['checks'] if x['name']==key)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a=Path(tmp.name)/'atlas'
        shutil.copytree(ROOT/'atlas',self.a)
        self.p=self.a/'Atlas.kicad_pcb'

    def test_repeatability(self):
        r=verify(self.a,True,stress=True)
        self.assertEqual(r,verify(self.a,True,stress=True))
        self.assertEqual(r['status'],'UNVERIFIED')
        self.assertEqual(r['campaign']['single']['detected'],50)
        self.assertEqual(r['campaign']['double']['detected'],51)
        self.assertEqual(check(r,'SPI repeated read')['status'],'PASS')
        self.assertEqual(check(r,'UART 8N1 both directions')['status'],'PASS')

    def test_no_cli(self):
        self.assertEqual(check(verify(self.a,cli='vel-missing-kicad'),'Copper')['status'],'UNVERIFIED')

    def test_bom(self):
        f=self.a/'BOM.csv'
        f.write_text(f.read_text().replace('U2,1,','U2,2,'))
        self.assertEqual(check(verify(self.a,True),'BOM matching')['status'],'FAIL')

    def test_wrong_value_even_if_bom_agrees(self):
        f=self.a/'BOM.csv'
        for p in [f,self.p]:
            p.write_text(p.read_text().replace('5k1','6k8'))
        r=verify(self.a,True)
        self.assertEqual(check(r,'BOM matching')['status'],'PASS')
        self.assertEqual(check(r,'Specified component values')['status'],'FAIL')

    def test_swap(self):
        f=self.p.read_text()
        for x,y in [('MISO','TEMP'),('MOSI','MISO'),('TEMP','MOSI')]:
            f=f.replace('(net "'+x+'")','(net "'+y+'")',1)
        self.p.write_text(f)
        r=verify(self.a,True)
        for k in ('Declared pin assignments','Scan endpoint groups','SPI repeated read'):
            self.assertEqual(check(r,k)['status'],'FAIL')

    def test_cs(self):
        r=verify(self.a,True,fault='low:ETH_CS')
        x=check(r,'SPI repeated read')
        self.assertEqual(x['evidence']['first'],'0x04')
        self.assertEqual(x['status'],'FAIL')

    def test_uart_mismatch(self):
        f=self.a/'plan.json'
        data=json.loads(f.read_text())
        data['uart']['receiver_baud']=57600
        f.write_text(json.dumps(data))
        r=verify(self.a,True)
        self.assertEqual(check(r,'Declared pin assignments')['status'],'PASS')
        self.assertEqual(check(r,'UART 8N1 both directions')['status'],'FAIL')

    def test_uart_open(self):
        cfg=json.loads((self.a/'plan.json').read_text())['uart']
        self.assertTrue(serial(load(self.p),cfg,'open:J4.2')[0])

    def test_orbit(self):
        r=verify(ROOT/'orbit',True,fault='open:J1.1')
        self.assertEqual(check(r,'EXTEST path patterns')['evidence']['failed'],1)
        self.assertEqual(check(r,'Application behavior')['status'],'UNVERIFIED')

    @unittest.skipUnless(shutil.which('kicad-cli'),'needs KiCad')
    def test_copper_break(self):
        old=load(self.p)
        text,n=re.subn(r'\t\(segment\n(?:\t\t[^\n]+\n)*?\t\t\(net "MISO"\)\n\t\t\(uuid [^\n]+\n\t\)\n','',self.p.read_text(),count=1)
        self.assertEqual(n,1)
        self.p.write_text(text)
        self.assertEqual(old,load(self.p))
        r=verify(self.a)
        self.assertEqual(check(r,'Copper')['status'],'FAIL',check(r,'Copper'))
        self.assertEqual(check(r,'SPI repeated read')['status'],'PASS')
        self.assertEqual(r['status'],'FAIL')

    def test_generic(self):
        r=verify(self.p,True)
        self.assertEqual(check(r,'Device behavior')['status'],'UNVERIFIED')

    @unittest.skipUnless(shutil.which('kicad-cli'),'needs KiCad')
    def test_generic_without_schematic(self):
        (self.a/'Atlas.kicad_sch').unlink()
        r=verify(self.p)
        self.assertEqual(check(r,'Copper')['status'],'PASS')
        self.assertEqual(check(r,'Parity')['status'],'UNVERIFIED')
