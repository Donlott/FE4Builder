import tempfile
import unittest
from pathlib import Path
from rom import ROOT,Rom
from event_flags import GLOBAL,rename,scan,suggested,path_for
from event_commands import chapter_flag_options,permanent_flag_options
from custom_events import configure,extras


class FlagManagerTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'flags.sfc'
        self.path.write_bytes(next(ROOT.glob('*.sfc')).read_bytes())
        self.rom=Rom(self.path)

    def test_storage_and_conflicts(self):
        r=self.rom
        other=Rom(self.path)
        chapter_flag_options(0,other)
        rename(r,0,23,'Bridge test')
        rename(r,GLOBAL,1,'Global test')
        self.assertEqual(chapter_flag_options(0,Rom(self.path))[23],'Bridge test')
        self.assertNotEqual(chapter_flag_options(1,r)[23],'Bridge test')
        self.assertEqual(permanent_flag_options(r)[1],'Global test')
        with self.assertRaises(ValueError):rename(other,0,1,'Overwrite')
        rename(r,0,23,'')
        self.assertEqual(chapter_flag_options(0,r)[23],'Bridge Raised')
        self.assertEqual(self.path.read_bytes(),r.original)
        self.assertFalse(r.dirty)
        path_for(r).write_text('{broken')
        with self.assertRaises(ValueError):rename(Rom(self.path),0,1,'Test')

    def test_custom(self):
        r=self.rom
        configure(r,None,0,2,78,0,79,True,'Ambush')
        rename(r,0,79,'Ambush complete')
        uses,skipped=scan(r)
        self.assertFalse(skipped)
        self.assertEqual(suggested(r,0,uses),77)
        self.assertIn('Ambush complete',extras(r)[0]['source'])
        self.assertEqual(uses[0,78][0][0],'Check')
        self.assertEqual(uses[0,79][0][0],'Check + set')
        self.assertEqual({row[0] for row in uses[0,23]},{'Set','Clear'})

    def test_window(self):
        from FE4Builder import App
        from event_flag_window import FlagManager
        app=App()
        self.addCleanup(app.destroy)
        app.withdraw()
        app.rom=self.rom
        manager=app.edit_event_flags()
        manager.refresh(26)
        manager.name.insert(0,'Rescue gate')
        manager.save()
        manager.links.selection_set('0')
        manager.open_use()
        from event_command_window import EventCommandWindow
        w=next(child for child in app.winfo_children() if isinstance(child,EventCommandWindow))
        self.assertEqual(w.command,6)
        self.assertIn('Rescue gate',w.variables[1].get())
        self.assertIn('Rescue gate',w.model.describe(6))
        w.variables[1].set(next(k for k,v in w.field_options[1].items() if v==23))
        manager=FlagManager(app,w)
        manager.refresh(23)
        manager.name.insert(0,'Draft flag')
        manager.save()
        manager.close()
        self.assertIn('Draft flag',w.variables[1].get())
        self.assertTrue(w.pending())
        second=app.edit_event_flags()
        second.refresh(23)
        second.name.delete(0,'end')
        second.name.insert(0,'Another label')
        second.save()
        self.assertIn('Another label',w.variables[1].get())
        second.close()
        self.assertEqual(self.path.read_bytes(),self.rom.original)
