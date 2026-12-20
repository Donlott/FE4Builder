import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rom import ROOT,Rom
from event_commands import EventCommands,catalogue
from event_structure import ScriptDraft,sample
from event_storage import FIRST,END,TABLE,HEADER
from events import inspect,catalogue as refs


class EventStorageTests(unittest.TestCase):
    def setUp(self):
        self.rom=Rom(next(ROOT.glob('*.sfc')))
        self.template=sample(self.rom,253,0)

    def test_header_jumps_and_repeat(self):
        for h in (0,512):
            r=self.rom
            r.data=bytearray(h)+r.original
            r.header=h
            m=EventCommands(r,0)
            draft=ScriptDraft(m)
            draft.edit(0,'insert',{},self.template)
            draft.edit(3,'insert',{},self.template)
            old=bytes(r.data)
            draft.write({})
            m2=EventCommands(r,0)
            self.assertEqual(len(m2.snapshot),len(m.snapshot)+2)
            self.assertEqual(m2.profile['start'],FIRST+HEADER)
            self.assertEqual(r.data[h+m.profile['start']:h+m.profile['start']+len(m.snapshot)],m.snapshot)
            self.assertEqual(inspect(r,next(e for e in refs()['events'] if e['id']==1))['raw'],m2.snapshot)
            self.assertEqual(len(r.data),len(old))
            for c in m.commands:
                if c['opcode']==2:
                    at=c['offset']+1
                    self.assertEqual(int.from_bytes(m2.snapshot[at+2:at+4],'little')-HEADER,
                                     int.from_bytes(m.snapshot[at:at+2],'little')-0x8000+2)
            m2.write({8:[35]})
            m3=EventCommands(r,0)
            self.assertEqual(m3.values(8),[35])
            draft=ScriptDraft(m3)
            draft.edit(8,'duplicate',{})
            draft.write({})
            self.assertEqual(EventCommands(r,0).values(9),[35])
            r.data[EventCommands(r,0).profile['start']+h]^=1
            with self.assertRaises(ValueError):EventCommands(r,0)

    def test_full_and_stale(self):
        r=self.rom
        draft=ScriptDraft(EventCommands(r,0))
        draft.edit(0,'insert',{},self.template)
        for p in range(FIRST,END,65536):r.data[p]=31
        before=bytes(r.data)
        with self.assertRaises(ValueError):draft.write({})
        with self.assertRaises(ValueError):ScriptDraft(EventCommands(r,0)).edit(0,'duplicate',{})
        self.assertTrue(r.data==before)
        r.data[FIRST+65536]=0
        s=ScriptDraft(EventCommands(r,0))
        s.edit(0,'duplicate',{})
        self.assertEqual(s.model.profile['start'],FIRST+65536+HEADER)

    def test_open_picker_and_undo(self):
        from FE4Builder import App
        with tempfile.TemporaryDirectory(dir=ROOT/'FE4Builder/research') as folder:
            path=Path(folder)/'test.sfc'
            path.write_bytes(self.rom.original)
            app=App();app.withdraw();app.rom=Rom(path)
            try:
                w=app.edit_events(1)
                picker=w.edit_structure('insert')
                picker.query.set('pause ticks')
                app.update()
                picker.tree.selection_set(next(k for k,c in picker.rows.items() if c['opcode']==52))
                picker.insert();app.update()
                self.assertTrue(w.pending())
                self.assertTrue(app.rom.data==self.rom.original)
                with patch('event_command_window.messagebox.askyesno',side_effect=[False,True]),patch('event_command_window.messagebox.showerror') as err:
                    self.assertFalse(w.save())
                    self.assertTrue(w.save(),err.call_args)
                self.assertIn('Relocated',w.list.get(0))
                self.assertEqual(EventCommands(Rom(path),0).commands[0]['opcode'],52)
                w.history(False)
                self.assertTrue(path.read_bytes()==self.rom.original)
                w.history(True)
                self.assertIn('growth',w.model.entry)
            finally:app.destroy()
