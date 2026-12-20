import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from custom_events import BASE,FIRST,configure,extras
from event_commands import EventCommands,catalogue
from event_structure import ScriptDraft,sample
from rom import ROOT,Rom


class CustomEvents(unittest.TestCase):
    def setUp(self):
        self.rom=Rom(next(ROOT.glob('*.sfc')))
        self.index=len(catalogue()['entries'])

    def test_trigger_table_and_scripts(self):
        r=self.rom
        r.data[:0]=bytes(512)
        r.header=512
        at=BASE+512+0x8400+11*512
        for mode in range(4):
            configure(r,None,11,mode,5,2,79-mode,True,'Example')
            self.assertEqual(r.data[at:at+2],b'\xff\xff')
            model=EventCommands(r,self.index+mode)
            draft=ScriptDraft(model)
            draft.edit(0,'insert',{},sample(r,75,0))
            draft.write({0:[11,24]})
            model=EventCommands(r,self.index+mode)
            model.write({0:[11,25]})
            self.assertEqual(list(EventCommands(r,self.index+mode).values(0)),[11,25])
            expected=bytes.fromhex(['304f3202','210502000000304e3302256666',
                                    '2905304d34022e6666','2a05304c35022e6666'][mode])
            self.assertEqual(r.data[at:at+len(expected)],expected)
            configure(r,mode,11,mode,5,2,79-mode,False,'Disabled')
            with self.assertRaises(ValueError):model.write({})
        self.assertEqual(r.data[at:at+2],b'\xff\xff')
        self.assertEqual(len(r.data),0x800200)

    def test_conflicts(self):
        r=self.rom
        for pos in (BASE+55,0xc1cb,0x683be):
            r.data[pos]^=1
            with self.assertRaises(ValueError):configure(r,None,0,0,0,0,79,True,'Test')
            r.data[pos]^=1
        configure(r,None,0,0,0,0,79,True,'Test')
        with self.assertRaises(ValueError):configure(r,None,0,0,0,0,79,True,'Other')
        with self.assertRaises(ValueError):configure(r,None,0,2,78,0,78,True,'Other')
        r.data[BASE+1221]^=1
        with self.assertRaises(ValueError):extras(r)

    @patch('tkinter.messagebox.askyesno',return_value=True)
    @patch('tkinter.messagebox.showerror',side_effect=AssertionError)
    def test_window(self,*_):
        import tkinter as tk
        from event_command_window import EventCommandWindow
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('Requires a display')
        self.addCleanup(root.destroy)
        root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'test.sfc'
            p.write_bytes(self.rom.data)
            root.rom=Rom(p)
            root.refresh_after_history=lambda:None
            w=EventCommandWindow(root)
            t=w.new_event()
            t.name.insert(0,'UI test')
            t.save()
            self.assertEqual(w.model.entry['id'],FIRST)
            w.edit_structure('insert',sample(root.rom,75,0))
            self.assertTrue(w.save())
            t=w.new_event(True)
            t.mode.current(1)
            t.save()
            for _ in range(3):w.history(False)
            self.assertEqual(p.read_bytes(),self.rom.original)
            for _ in range(3):w.history(True)
            self.assertTrue(w.focus_event(FIRST))
            self.assertEqual(extras(Rom(p))[0]['settings']['mode'],1)
            self.assertEqual(len(w.model.commands),2)
