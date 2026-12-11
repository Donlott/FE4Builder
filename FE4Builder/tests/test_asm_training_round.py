"""Packed training results roundtrip without changing protected battle flags."""
import unittest
from copy import copy
from rom import ROOT, Rom
from event_commands import EventCommands, catalogue, schema, TRAINING_ROUNDS, FIELDS


class TrainingRoundTests(unittest.TestCase):
    def test_outcomes_roundtrip_and_guards_with_both_headers(self):
        base = Rom(next(ROOT.glob('*.sfc')))
        index = next(i for i, entry in enumerate(catalogue()['entries'])
                     if any(schema(c)=='asm_training_round3' for c in entry['commands']))
        for header in (0,512):
            rom=copy(base)
            rom.header=header
            rom.data=bytearray(header)+base.data
            model=EventCommands(rom,index)
            commands={schema(c):n for n,c in enumerate(model.commands) if schema(c) in TRAINING_ROUNDS}
            self.assertEqual(model.values(commands['asm_training_round']),[1,1,0])
            self.assertEqual(model.values(commands['asm_training_round2']),[0,1,0])
            self.assertEqual(model.values(commands['asm_training_round3']),[1,1,0,0,1,0,1,1,0,0,1,0])
            before=bytes(rom.data)
            updates={commands['asm_training_round']:[0,0,5],
                     commands['asm_training_round2']:[1,0,80],
                     commands['asm_training_round3']:[0,0,20,1,1,0,0,0,80,1,0,0]}
            invalid=dict(updates)
            invalid[commands['asm_training_round3']]=[0,0,20,1,1,0,0,0,81,1,0,0]
            with self.assertRaises(ValueError):model.write(invalid)
            self.assertEqual(bytes(rom.data),before)
            model.write(updates)
            current=EventCommands(rom,index)
            allowed=set()
            for key,n in commands.items():
                self.assertEqual(current.values(n),updates[n])
                address=TRAINING_ROUNDS[key][0]+header
                for i in range(0,len(FIELDS[key]),3):
                    offset=FIELDS[key][i][1]
                    allowed.update((address+offset,address+offset+1))
                    attacker,miss,damage=updates[n][i:i+3]
                    expected=attacker | (miss<<3) | (damage<<8)
                    self.assertEqual(int.from_bytes(rom.data[address+offset:address+offset+2],'little'),expected)
            changed={i for i,(a,b) in enumerate(zip(before,rom.data)) if a!=b}
            self.assertTrue(changed)
            self.assertTrue(changed<=allowed)
            self.assertEqual(len(rom.data),len(before))
            with self.assertRaises(ValueError):model.write(updates)
            # A miss can retain a stored damage value without changing its flag.
            n=commands['asm_training_round']
            current.write({n:[0,1,5]})
            self.assertEqual(EventCommands(rom,index).values(n),[0,1,5])
            for key in TRAINING_ROUNDS:
                address=TRAINING_ROUNDS[key][0]+header
                offset=FIELDS[key][0][1]
                for relative,mask in ((offset,4),(0,1)):
                    rom.data[address+relative]^=mask
                    with self.assertRaises(ValueError):EventCommands(rom,index)
                    rom.data[address+relative]^=mask
