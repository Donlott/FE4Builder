import unittest
from rom import ROOT,Rom
from FE4Builder import App
from event_commands import catalogue,HELP,schema
from event_categories import command_groups
from event_badges import BADGES

class EventHelpLayoutTests(unittest.TestCase):
    def test_event_block_sizes(self):
        from event_commands import EventCommands
        from event_command_window import event_size_summary
        rom=Rom(next(ROOT.glob('*.sfc')))
        entries=catalogue()['entries']
        starts=[e['profile']['start'] for e in entries]
        for index,entry in enumerate(entries):
            model=EventCommands(rom,index)
            summary=event_size_summary(model)
            occupied=set()
            for c in model.commands:
                span=range(c['offset'],c['offset']+c['size'])
                self.assertTrue(0<=span.start<span.stop<=len(model.snapshot))
                self.assertTrue(occupied.isdisjoint(span))
                occupied.update(span)
            self.assertTrue(summary.splitlines()[0].startswith('Total event Block size '))
            self.assertIn(f'Commands {len(occupied):,} B',summary.splitlines()[1])
            self.assertIn(f'Other data {len(model.snapshot)-len(occupied):,} B',summary.splitlines()[1])
            start=model.profile['start']
            self.assertEqual('Shared block' in summary,starts.count(start)>1)
            self.assertEqual('growth: 0 B' in summary,start+len(model.snapshot) in starts)

    def test_every_command_has_one_category_badge(self):
        keys = {schema(c) for e in catalogue()['entries'] for c in e['commands']}
        groups = command_groups(HELP)
        self.assertEqual(set(groups), set(BADGES))
        self.assertEqual(set().union(*groups.values()), keys)
        self.assertEqual(sum(map(len, groups.values())), len(keys))
        self.assertEqual(len({tuple(rows) for color, rows in BADGES.values()}), len(groups))

    def test_parameterless_help_collapses_old_fields_resets_scroll_and_keeps_drafts(self):
        app=App();app.withdraw();app.rom=Rom(next(ROOT.glob('*.sfc')));original=bytes(app.rom.data)
        try:
            entry=next(e for e in catalogue()['entries'] if {0x24,0x13,0xfd}.issubset({c['opcode'] for c in e['commands']}))
            w=app.edit_events(entry['id']);w.geometry('1000x650');app.update()
            self.assertIn(f"Total event Block size {entry['profile']['length']:,} B",w.size_info.get())
            self.assertIn(f"{entry['profile']['length']} B",w.list.get(w.visible.index(w.current)))
            for i,c in enumerate(w.model.commands):
                self.assertEqual(int(w.commands.set(str(i),'size')),c['size'])
            def select(op):
                index=next(i for i,c in enumerate(w.model.commands) if c['opcode']==op)
                w.commands.selection_set(str(index));w.select_command();app.update();return index
            unit=select(0x24);old_frame=w.fields
            w.variables[2].set('15');w.parameter_canvas.yview_moveto(1);app.update()
            for i, command in enumerate(w.model.commands):
                category = w.categories[schema(command)]
                self.assertEqual(str(w.commands.item(str(i),'image')[0]), str(w.badges[category]))
            self.assertIn('Unit loading and deployment', w.command_heading.get())
            self.assertGreater(w.help_label.winfo_y(),200)
            restore=select(0x13)
            self.assertFalse(old_frame.winfo_exists());self.assertFalse(w.fields.winfo_manager())
            self.assertEqual(len(w.variables),0);self.assertEqual(w.help.get(),HELP[0x13])
            self.assertLess(w.help_label.winfo_y(),70);self.assertEqual(w.parameter_canvas.yview()[0],0)
            self.assertEqual(w.drafts[unit][2],'15');self.assertTrue(w.pending())
            self.assertFalse(w.model.commands[restore]['editable'])
            for opcode in (0xfd,0x29,0x2a):
                if any(c['opcode']==opcode for c in w.model.commands):
                    select(opcode);self.assertEqual(w.help.get(),HELP[opcode]);self.assertLess(w.help_label.winfo_y(),70)
            select(0x24);self.assertEqual(w.variables[2].get(),'15');self.assertTrue(w.fields.winfo_manager())
            # Repeated switches must not accumulate stale controls or gaps.
            for _ in range(3):
                select(0x13);self.assertLess(w.help_label.winfo_y(),70)
                select(0x24);self.assertEqual(len(w.variables),10)
            self.assertEqual(bytes(app.rom.data),original);w.destroy()
        finally:app.destroy()
