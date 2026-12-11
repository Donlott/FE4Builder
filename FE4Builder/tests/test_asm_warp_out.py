"""Warp-out settings edit only their operands while guarding shared code."""
import unittest
from copy import copy
from rom import ROOT, Rom
from event_commands import EventCommands, catalogue, schema, WARP_OUT_ADDRESS


class WarpOutRoutineTests(unittest.TestCase):
    def test_operand_roundtrip_and_guards_with_both_headers(self):
        base = Rom(next(ROOT.glob('*.sfc')))
        index, command = next(
            (i, n) for i, entry in enumerate(catalogue()['entries'])
            for n, row in enumerate(entry['commands'])
            if schema(row) == 'asm_warp_out'
        )
        for header in (0, 512):
            rom = copy(base)
            rom.header = header
            rom.data = bytearray(header) + base.data
            model = EventCommands(rom, index)
            self.assertEqual(model.values(command), [71, 61, 6, 1])
            before = bytes(rom.data)
            with self.assertRaises(ValueError):
                model.write({command: [72, 20, 20, 0]})
            self.assertEqual(bytes(rom.data), before)
            model.write({command: [62, 20, 20, 0]})
            self.assertEqual(EventCommands(rom, index).values(command), [62, 20, 20, 0])
            from event_commands import FIELDS
            allowed={WARP_OUT_ADDRESS+header+offset+byte
                     for _,offset,size,_,_ in FIELDS['asm_warp_out'] for byte in range(size)}
            changed={i for i,(a,b) in enumerate(zip(before,rom.data)) if a!=b}
            self.assertTrue(changed)
            self.assertTrue(changed<=allowed)
            self.assertEqual(len(rom.data),len(before))
            with self.assertRaises(ValueError):
                model.write({command: [71, 61, 6, 1]})
            rom.data[WARP_OUT_ADDRESS + header] = 0
            with self.assertRaises(ValueError):
                EventCommands(rom, index)
