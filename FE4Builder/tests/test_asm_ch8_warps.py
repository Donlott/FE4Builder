"""Chapter 8 arrival effects preserve internal settings and all nonoperand bytes."""
import unittest
from copy import copy
from rom import ROOT,Rom
from event_commands import EventCommands,catalogue,schema,CH8_WARP_EFFECTS,FIELDS

class Chapter8WarpTests(unittest.TestCase):
    def test_independent_effects_and_guards(self):
        base=Rom(next(ROOT.glob('*.sfc')))
        index=next(i for i,e in enumerate(catalogue()['entries']) if any(schema(c)=='asm_ch8_warp_out' for c in e['commands']))
        for header in (0,512):
            rom=copy(base);rom.header=header;rom.data=bytearray(header)+base.data
            model=EventCommands(rom,index)
            commands={schema(c):n for n,c in enumerate(model.commands) if schema(c) in CH8_WARP_EFFECTS}
            self.assertEqual(model.values(commands['asm_ch8_warp_out']),[58,44,30,1])
            self.assertEqual(model.values(commands['asm_ch8_warp_in']),[58,49,10,1])
            before=bytes(rom.data)
            updates={commands['asm_ch8_warp_out']:[62,20,21,0],commands['asm_ch8_warp_in']:[71,22,23,2]}
            invalid=dict(updates);invalid[commands['asm_ch8_warp_in']]=[71,64,23,2]
            with self.assertRaises(ValueError):model.write(invalid)
            self.assertEqual(bytes(rom.data),before)
            model.write(updates)
            current=EventCommands(rom,index)
            allowed=set()
            for key,n in commands.items():
                self.assertEqual(current.values(n),updates[n])
                address=CH8_WARP_EFFECTS[key][0]+header
                self.assertEqual(rom.data[address+15:address+17],b'\x01\x00')
                for _,offset,size,_,_ in FIELDS[key]:allowed.update(range(address+offset,address+offset+size))
            changed={i for i,(a,b) in enumerate(zip(before,rom.data)) if a!=b}
            self.assertTrue(changed);self.assertTrue(changed<=allowed)
            self.assertEqual(len(rom.data),len(before))
            with self.assertRaises(ValueError):model.write(updates)
            for key in CH8_WARP_EFFECTS:
                address=CH8_WARP_EFFECTS[key][0]+header
                for offset in (0,15,35):
                    rom.data[address+offset]^=1
                    with self.assertRaises(ValueError):EventCommands(rom,index)
                    rom.data[address+offset]^=1
