import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from rom import ROOT,Rom
from custom_events import (AREA,DEFEAT,VISIT,SEIZE,CASTLE,ANY,BASE,SPACE,
                           configure,extras,reseal,locations,block_for)
from event_flags import scan


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.r=Rom(next(ROOT.glob('*.sfc')))

    def test_conditions(self):
        r=self.r
        r.header=512
        r.data[:0]=bytes(512)
        for mode,params,expected in [
            (AREA,dict(rect=(4,5,8,9)), '0b 4e ff ff 04 05 08 09 00'),
            (DEFEAT,dict(unit=300),'0f 4e 2c 01 ff ff'),
            (VISIT,dict(location=3),'0a 4e ff ff 03 00'),
            (SEIZE,dict(location=1),'02 4e 00 00 01 00'),
            (CASTLE,dict(location=1,unit=1),'07 4e 01 00 01 00')]:
            configure(r,0,0,mode,0,0,79,True,'Test',pending=78,**params)
            at=BASE+SPACE+r.header
            r.data[at]=253
            reseal(r)
            block=block_for(r)
            self.assertTrue(block[0xa000:].startswith(bytes.fromhex(expected+' 00 20 66 66 ff ff')))
            self.assertTrue(block[0x8400:].startswith(bytes.fromhex('29 4e 30 4f 32 02 2e 66 66 29 4f 28 4e 2e 66 66 ff ff')))
            self.assertEqual(extras(r)[0]['settings']['mode'],mode)
        self.assertEqual(scan(r)[0][0,78][0][0],'Pending')
        configure(r,0,0,AREA,0,0,79,False,'Test',pending=78)
        self.assertEqual(block_for(r)[0xa000:0xa002],b'\xff\xff')
        self.assertEqual(block_for(r)[0x8400:0x8402],b'\xff\xff')
        for chapter in range(12):
            for mode in (VISIT,SEIZE):self.assertTrue(locations(r,chapter,mode))

    def test_conflicts(self):
        r=self.r
        configure(r,None,0,0,0,0,77,True,'Original')
        original=bytes(r.data)
        for mode,pending,kwargs in [
                (DEFEAT,78,dict(unit=ANY)),(VISIT,78,dict(location=0)),
                (SEIZE,78,dict(location=99)),(AREA,79,{}),(AREA,77,{}),
                (AREA,78,dict(rect=(1,3,0,4))),(AREA,78,dict(rect=(0,0,64,0)))]:
            with self.assertRaises(ValueError):
                configure(r,None,0,mode,0,0,79,True,'Bad',pending=pending,**kwargs)
            self.assertEqual(original,r.data)

    @patch('tkinter.messagebox.showerror',side_effect=AssertionError)
    def test_dialog(self,*_):
        from FE4Builder import App
        app=App()
        self.addCleanup(app.destroy)
        app.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'test.sfc'
            p.write_bytes(self.r.data)
            app.rom=Rom(p)
            w=app.edit_events()
            t=w.new_event()
            t.name.insert(0,'Test')
            for mode in (AREA,DEFEAT,VISIT,SEIZE,CASTLE):
                t.mode.current(mode)
                t.update_fields()
                if mode==AREA:
                    picker=t.pick()
                    picker.choose(SimpleNamespace(x=40,y=40))
                    picker.choose(SimpleNamespace(x=8,y=8))
                    x,y,u,v=t.parameters(mode)['rect']
                    self.assertEqual((u-x,v-y),(2,2))
                if mode==DEFEAT:t.unit.current(0)
                if mode in (VISIT,SEIZE,CASTLE):t.location.current(1)
                expected=t.parameters(mode)
                t.save()
                t=w.new_event(True)
                self.assertEqual(t.mode.current(),mode)
                self.assertEqual(t.parameters(mode),expected)
            t.close()
