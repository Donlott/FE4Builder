"""Chapter 3 Strength village popup edits only its coordinates."""
import unittest
from copy import copy
from rom import ROOT, Rom
from event_commands import EventCommands, catalogue, schema, STRENGTH_STAT_POSITION_ADDRESS


class StrengthStatPositionTests(unittest.TestCase):
    def test_operand_roundtrip_and_guards_with_both_headers(self):
        base = Rom(next(ROOT.glob('*.sfc')))
        index, command = next(
            (i, n) for i, entry in enumerate(catalogue()['entries'])
            for n, row in enumerate(entry['commands'])
            if schema(row) == 'asm_strength_stat_position'
        )
        for header in (0, 512):
            rom = copy(base)
            rom.header = header
            rom.data = bytearray(header) + base.data
            model = EventCommands(rom, index)
            self.assertEqual(model.values(command), [33, 36])
            before = bytes(rom.data)
            with self.assertRaises(ValueError):
                model.write({command: [9, 64]})
            self.assertEqual(bytes(rom.data), before)
            model.write({command: [10, 8]})
            self.assertEqual(EventCommands(rom, index).values(command), [10, 8])
            from event_commands import FIELDS
            allowed = {STRENGTH_STAT_POSITION_ADDRESS + header + offset + byte
                       for _, offset, size, _, _ in FIELDS['asm_strength_stat_position']
                       for byte in range(size)}
            changed = {i for i, (old, new) in enumerate(zip(before, rom.data)) if old != new}
            self.assertTrue(changed)
            self.assertTrue(changed <= allowed)
            self.assertEqual(len(rom.data), len(before))
            with self.assertRaises(ValueError):
                model.write({command: [33, 36]})
            rom.data[STRENGTH_STAT_POSITION_ADDRESS + header] = 0
            with self.assertRaises(ValueError):
                EventCommands(rom, index)
