import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rom import ROOT,Rom
from event_commands import EventCommands,schema
from event_structure import ScriptDraft,sample,templates


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.rom=Rom(next(ROOT.glob('*.sfc')))

    def test_limits_and_protected_commands(self):
        m=EventCommands(self.rom,0)
        s=ScriptDraft(m)
        with self.assertRaises(ValueError):ScriptDraft(EventCommands(self.rom,18)).edit(0,'duplicate',{})
        with self.assertRaises(ValueError):s.edit(len(m.commands)-1,'delete',{})
        with self.assertRaises(ValueError):s.edit(0,'up',{})
        with self.assertRaises(ValueError):s.edit(9,'delete',{})
        self.assertFalse(s.dirty)
        self.assertTrue(self.rom.data==self.rom.original)

    def test_end_space_header_and_reopen(self):
        for header in (0,512):
            if header:
                self.rom.data[:0]=bytes(header)
                self.rom.header=header
            m=EventCommands(self.rom,0)
            s=ScriptDraft(m)
            k=len(m.commands)-3
            s.edit(k,'delete',{})
            self.assertEqual(s.waits,0)
            s.write({})
            fresh=EventCommands(self.rom,0)
            self.assertEqual(fresh.commands[-1]['offset'],350)
            self.assertEqual(fresh.snapshot[355:],m.snapshot[355:])
            s=ScriptDraft(fresh)
            self.assertEqual(s.bounds(k)[-1],3)
            s.edit(k,'insert',{},sample(self.rom,52,0))
            s.write({k:m.values(k)})
            self.assertTrue(self.rom.data[header:]==self.rom.original)

    def test_templates_reopen(self):
        m=EventCommands(self.rom,0)
        for command in templates().values():
            key=schema(command)
            with self.subTest(key=key):
                s=ScriptDraft(m)
                while s.bounds(0)[-1]<command['size']:
                    s.edit(0,'delete',{})
                s.edit(0,'insert',{},sample(self.rom,key,0))
                s.write({0:s.model.values(0)} if command['editable'] else {})
                fresh=EventCommands(self.rom,0)
                self.assertEqual(schema(fresh.commands[0]),key)
                self.assertEqual(fresh.snapshot[26:],m.snapshot[26:])
                self.rom.data[:]=self.rom.original

    def test_stale_and_invalid(self):
        m=EventCommands(self.rom,0)
        s=ScriptDraft(m)
        s.edit(6,'up',{})
        with self.assertRaises(ValueError):s.write({5:[-999999]})
        self.assertTrue(self.rom.data==self.rom.original)
        m.write({6:[73]})
        with self.assertRaises(ValueError):s.write({})

    def test_gap_before_dialogue(self):
        for size in (3,4):
            m=EventCommands(self.rom,18)
            s=ScriptDraft(m)
            s.edit(4,'delete',{})
            if size==4:s.edit(4,'delete',{})
            self.assertEqual(s.waits,0)
            s.write({})
            fresh=EventCommands(self.rom,18)
            self.assertEqual(fresh.snapshot[12:],m.snapshot[12:])
            self.assertEqual(fresh.snapshot[12-size:15-size],bytes.fromhex('02 74 81'))
            self.assertEqual(ScriptDraft(fresh).bounds(0)[-1],size)
            self.rom.data[:]=self.rom.original
        s=ScriptDraft(m)
        s.edit(0,'delete',{})
        self.assertEqual(s.waits,2)
        s.write({})
        self.assertEqual(EventCommands(self.rom,18).snapshot[10:12],bytes([253,253]))

    def test_picker_move_save_and_history(self):
        from FE4Builder import App
        with tempfile.TemporaryDirectory(dir=ROOT/'FE4Builder/research') as folder:
            path=Path(folder)/'script.sfc'
            path.write_bytes(self.rom.original)
            app=App();app.withdraw();app.rom=Rom(path)
            try:
                w=app.edit_events(1);app.update()
                def select(i):
                    w.commands.selection_set(str(i));w.select_command()
                select(6)
                w.edit_structure('delete')
                picker=w.edit_structure('insert')
                picker.query.set('play sfx word')
                app.update()
                self.assertEqual(len(picker.rows),1)
                picker.insert();app.update()
                self.assertEqual(w.model.commands[6]['opcode'],18)
                w.edit_structure('down')
                self.assertEqual(w.command,7)
                w.edit_structure('up')
                select(8)
                w.edit_structure('delete')
                select(7)
                w.edit_structure('duplicate')
                self.assertTrue(w.pending())
                self.assertTrue(app.rom.data==self.rom.original)
                with patch('event_command_window.messagebox.askyesno',side_effect=[False,True]),patch('event_command_window.messagebox.showerror') as error:
                    self.assertFalse(w.save())
                    self.assertTrue(w.save(),error.call_args)
                self.assertEqual(EventCommands(Rom(path),0).commands[6]['opcode'],18)
                w.history(False)
                self.assertTrue(path.read_bytes()==self.rom.original)
                w.history(True)
                self.assertEqual(w.model.commands[6]['opcode'],18)
            finally:app.destroy()
