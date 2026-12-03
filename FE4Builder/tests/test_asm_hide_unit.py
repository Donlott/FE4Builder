"""The known hide-unit routine edits its operand while guarding shared code."""
import unittest
from copy import copy
from rom import ROOT, Rom
from event_commands import EventCommands, catalogue, schema, HIDE_UNIT_ADDRESS


class HideUnitRoutineTests(unittest.TestCase):
    def test_operand_roundtrip_and_guards_with_both_headers(self):
        base = Rom(next(ROOT.glob('*.sfc')))
        index, command = next(
            (i, n) for i, entry in enumerate(catalogue()['entries'])
            for n, row in enumerate(entry['commands'])
            if schema(row) == 'asm_hide_unit'
        )
        for header in (0, 512):
            rom = copy(base)
            rom.header = header
            rom.data = bytearray(header) + base.data
            model = EventCommands(rom, index)
            self.assertEqual(model.values(command), [7])
            before = bytes(rom.data)
            with self.assertRaises(ValueError):
                model.write({command: [697]})
            self.assertEqual(bytes(rom.data), before)
            model.write({command: [1]})
            self.assertEqual(EventCommands(rom, index).values(command), [1])
            address = HIDE_UNIT_ADDRESS + header + 1
            self.assertEqual(rom.data[:address], before[:address])
            self.assertEqual(rom.data[address + 2:], before[address + 2:])
            with self.assertRaises(ValueError):
                model.write({command: [2]})
            rom.data[HIDE_UNIT_ADDRESS + header] = 0
            with self.assertRaises(ValueError):
                EventCommands(rom, index)
