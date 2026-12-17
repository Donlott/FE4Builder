import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from rom import ROOT, Rom
from scripted_battle import ScriptedBattle, ADDRESS, preview
from event_commands import EventCommands


class BattleTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'test.sfc'
        self.base=next(ROOT.glob('*.sfc')).read_bytes()
        self.path.write_bytes(self.base)
        self.rom=Rom(self.path)

    def test_all_flags_and_participants(self):
        for header in (0,512):
            self.path.write_bytes(bytes(header)+self.base)
            rom=Rom(self.path)
            model=ScriptedBattle(rom)
            original=model.original
            self.assertEqual((original.attacker,original.defender,original.slot,original.flags),(77,7,1,15))
            self.assertIsNone(preview(rom,original.secondary))
            self.assertTrue(preview(rom,original.opening))
            expected=bytearray(rom.data)
            at=ADDRESS+header
            action=model.event.profile['start']+model.event.commands[model.index]['offset']+header
            expected[action+2:action+4]=bytes([3,0])
            expected[action+7:action+9]=bytes([1,0])
            expected[at:at+6]=bytes([1,0,7,0,3,0])
            expected[at+10:at+13]=bytes(3)
            for flag in range(16):
                b=replace(original,attacker=3,defender=1,slot=7,secondary=0,flags=flag)
                model.write(b)
                expected[at+13]=flag
                self.assertEqual(rom.data,expected)
                model=ScriptedBattle(rom)
                self.assertEqual(model.original,b)
                self.assertEqual((model.actor,model.target),(3,1))
                self.assertEqual(b.fatal,flag in (10,11,14,15))

    def test_guards(self):
        m=ScriptedBattle(self.rom)
        for change in [dict(attacker=7),dict(slot=8),dict(flags=16),dict(secondary=123),dict(flags=13)]:
            with self.assertRaises(ValueError):
                m.write(replace(m.original,**change))
            self.assertEqual(self.rom.data,self.base)
        for offset in (3,6,14,15,16):
            self.rom.data[ADDRESS+offset]^=1
            with self.assertRaises(ValueError):
                ScriptedBattle(self.rom)
            self.rom.data[ADDRESS+offset]^=1
        m.event.write({m.index:[77,31,25,7]})
        with self.assertRaises(ValueError):
            m.write(replace(m.original,slot=2))

    def test_window_save_and_history(self):
        from FE4Builder import App
        app=App()
        self.addCleanup(app.destroy)
        app.withdraw()
        app.rom=self.rom
        model=ScriptedBattle(self.rom)
        event=app.edit_events(model.event.entry['id'])
        event.commands.selection_set(str(model.index))
        event.select_command()
        w=event.open_scripted_battle()
        app.update()
        self.assertIn('480E96',w.warning.cget('text'))
        w.lethal.set(False)
        self.assertIn('Hide Unit',w.warning.cget('text'))
        with patch('scripted_battle_window.messagebox.askyesno',return_value=False):
            self.assertFalse(w.save())
        self.assertEqual(self.path.read_bytes(),self.base)
        with patch('scripted_battle_window.messagebox.askyesno',return_value=True):
            with patch.object(self.rom,'save_original',side_effect=OSError('test')),patch('scripted_battle_window.messagebox.showerror'):
                self.assertFalse(w.save())
            self.assertEqual(self.rom.data,self.base)
            self.assertTrue(w.save())
        self.assertEqual(ScriptedBattle(Rom(self.path)).original.flags,13)
        self.assertEqual(w.draft().secondary,0)
        self.assertEqual(event.model.snapshot,EventCommands(self.rom,model.event.index).snapshot)
        self.rom.undo()
        self.assertEqual(self.path.read_bytes(),self.base)
        self.rom.redo()
        self.assertEqual(ScriptedBattle(Rom(self.path)).original,w.draft())
