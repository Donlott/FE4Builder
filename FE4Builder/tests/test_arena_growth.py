import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from rom import ROOT,Rom
from patch_window import save_patch
import arena_growth as fix
import growth_patch


class ArenaGrowthTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'arena.sfc'
        self.original=next(ROOT.glob('*.sfc')).read_bytes()
        self.path.write_bytes(self.original)
        self.rom=Rom(self.path)

    def test_exact_hooks_and_removal(self):
        for header in (b'',bytes(512)):
            self.path.write_bytes(header+self.original)
            r=Rom(self.path)
            expected=bytearray(self.original)
            expected[0x4a649:0x4a64d]=bytes.fromhex('5ca0ff86')
            expected[0x4a69a:0x4a69e]=bytes.fromhex('5cb7ff86')
            expected[0x6ffa0:0x6ffc6]=bytes.fromhex('8b080b483b38e910001b1a5ba311f48484abab5c4da6847afa83113b186910001b682b28ab6b')
            fix.install(r)
            self.assertTrue(fix.installed(r))
            self.assertTrue(r.data==header+expected)
            with self.assertRaises(ValueError):fix.install(r)
            fix.uninstall(r)
            self.assertTrue(r.data==header+self.original)

    def test_guards(self):
        for active in (False, True):
            for offset in (0x4a649,0x4a69a,0x4a69e,0x4a676,0x6ffa0,0x6ffc5,0x516680,0x4a5c0):
                r=self.rom
                r.data[:]=self.original
                if active:fix.install(r)
                r.data[offset]^=1
                before=bytes(r.data)
                with self.assertRaises(ValueError):(fix.uninstall if active else fix.install)(r)
                self.assertTrue(r.data==before)

    def test_history_and_rollback(self):
        app=SimpleNamespace(rom=self.rom,refresh_after_history=lambda:None)
        with patch.object(self.rom,'save_original',side_effect=OSError('failed')):
            with self.assertRaises(OSError):save_patch(app,patch_name='arena_growth')
        self.assertTrue(self.rom.data==self.original)
        save_patch(app,patch_name='arena_growth')
        self.assertTrue(fix.installed(Rom(self.path)))
        self.assertTrue(self.rom.last_backup.read_bytes()==self.original)
        self.rom.undo()
        self.assertTrue(self.path.read_bytes()==self.original)
        self.rom.redo()
        save_patch(app,True,'arena_growth')
        self.assertTrue(self.path.read_bytes()==self.original)

    def test_ui_and_display_patch(self):
        from FE4Builder import App
        from tkinter import ttk
        app=App();app.withdraw();app.rom=self.rom
        try:
            growth_patch.install(self.rom)
            self.rom.save_original('Display growth rates',[])
            window=app.edit_patches()
            tabs=next(c for c in window.winfo_children() if isinstance(c,ttk.Notebook))
            tab=tabs.nametowidget(tabs.tabs()[-1])
            tabs.select(tab);app.update()
            install,remove,_=tab.winfo_children()[-1].winfo_children()
            install.invoke();app.update()
            self.assertTrue(fix.installed(self.rom))
            self.assertTrue(install.instate(['disabled']))
            remove.invoke()
            self.assertFalse(fix.installed(self.rom))
            self.assertTrue(growth_patch.installed(self.rom))
        finally:app.destroy()
