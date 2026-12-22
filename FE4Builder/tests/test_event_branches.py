import unittest
from rom import ROOT,Rom
from custom_events import configure
from event_commands import EventCommands,catalogue
from event_structure import ScriptDraft,sample


class BranchTests(unittest.TestCase):
    def setUp(self):
        self.r=Rom(next(ROOT.glob('*.sfc')))

    def custom(self):
        configure(self.r,None,0,0,0,0,79,True,'Branch test')
        d=ScriptDraft(EventCommands(self.r,len(catalogue()['entries'])))
        for k in (8,75,76):d.edit(len(d.model.commands)-1,'insert',{},sample(self.r,k,0))
        d.write({0:[0,72],1:[0,71],2:[0,71]})
        return ScriptDraft(EventCommands(self.r,d.base.index))

    def test_pair(self):
        d=self.custom()
        d.insert_branch(1,4,2,{},3)
        self.assertEqual(d.links(),{1:4,3:5})
        before=d.model.snapshot
        with self.assertRaises(ValueError):d.edit(4,'delete',{})
        with self.assertRaises(ValueError):d.redirect(3,1)
        self.assertEqual(before,d.model.snapshot)
        d.edit(4,'insert',{},sample(self.r,253,0))
        self.assertEqual(d.links(),{1:5,3:6})
        d.edit(5,'up',{})
        self.assertEqual(d.links(),{1:4,3:6})
        d.write({})
        fresh=ScriptDraft(EventCommands(self.r,d.base.index))
        self.assertEqual(fresh.links(),d.links())
        fresh.redirect(1,5)
        fresh.write({})
        self.assertEqual(ScriptDraft(EventCommands(self.r,d.base.index)).links(),{1:5,3:6})

    def test_original_and_relocation(self):
        d=ScriptDraft(EventCommands(self.r,0))
        i=min(d.links())
        d.redirect(i,i+2)
        d.write({})
        d=ScriptDraft(EventCommands(self.r,0))
        self.assertEqual(d.links()[i],i+2)
        d.insert_branch(0,3,6,{})
        d.write({})
        fresh=ScriptDraft(EventCommands(self.r,0))
        self.assertEqual(fresh.links()[0],7)
        self.assertEqual(fresh.links()[i+1],i+3)
        fresh.edit(1,'insert',{},sample(self.r,253,0))
        fresh.write({})
        self.assertEqual(ScriptDraft(EventCommands(self.r,0)).links()[0],8)

    def test_picker(self):
        from FE4Builder import App
        from event_picker import BranchPicker
        from custom_events import FIRST
        self.custom()
        app=App()
        self.addCleanup(app.destroy)
        app.withdraw()
        app.rom=self.r
        w=app.edit_events(FIRST)
        w.commands.selection_set('1')
        w.select_command()
        picker=w.edit_structure('insert')
        picker.query.set('if / else')
        picker.tree.selection_set(next(k for k,c in picker.rows.items() if c.get('pair')))
        dialog=picker.insert()
        dialog.apply()
        self.assertEqual(w.structure.links(),{1:4,3:5})
        self.assertIn('#5',w.model.describe(1))
        redirect=BranchPicker(w,4,redirect=True)
        redirect.target.current(3)
        redirect.apply()
        self.assertEqual(w.structure.links()[1],5)
        self.assertTrue(w.pending())
