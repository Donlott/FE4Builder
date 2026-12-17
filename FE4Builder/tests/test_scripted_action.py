import unittest
from rom import ROOT, Rom
from event_commands import EventCommands, catalogue, schema, HELP


class ScriptedActionTests(unittest.TestCase):
    def test_edit_both_forms_and_protect_layout(self):
        index = next(i for i,e in enumerate(catalogue()['entries'])
                     if e['label']=='Prologue Edain Abduction')
        for header in (0,512):
            rom = Rom(next(ROOT.glob('*.sfc')))
            rom.data = bytearray(header) + rom.data[rom.header:]
            rom.header = header
            model = EventCommands(rom,index)
            battle, takeover = [i for i,c in enumerate(model.commands) if c.get('condition')==0x5f]
            for i in (battle,takeover):
                self.assertIn(schema(model.commands[i]),HELP)
                self.assertIn('Set Scripted Action',model.describe(i))
            self.assertEqual(model.values(battle),[77,33,25,7])
            self.assertEqual(model.values(takeover),[65,33,25])
            before = bytes(rom.data)
            changes = {battle:[1,0,63,3],takeover:[2,63,0]}
            for invalid in ([1,0,63,1],[1,64,0,3],[1,0,0,65535],[1,0,0,3,11]):
                with self.assertRaises(ValueError):
                    model.write({takeover:changes[takeover],battle:invalid})
                self.assertEqual(rom.data,before)
            model.write(changes)
            updated = EventCommands(rom,index)
            expected = bytearray(before)
            start = header + model.profile['start']
            for i,values in changes.items():
                self.assertEqual(updated.values(i),values)
                a = start + model.commands[i]['offset']
                expected[a+2:a+6] = bytes([values[0],0,values[1],values[2]])
                if i==battle:
                    expected[a+7:a+9] = bytes([3,0])
                for offset in (6,9,10) if i==battle else (6,7,8):
                    rom.data[a+offset] ^= 1
                    with self.assertRaises(ValueError):
                        EventCommands(rom,index)
                    rom.data[a+offset] ^= 1
            self.assertEqual(rom.data,expected)
