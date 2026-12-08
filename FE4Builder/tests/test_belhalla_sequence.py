"""Belhalla table edits must preserve executable code and fixed list boundaries."""
import unittest
from copy import copy
from rom import ROOT, Rom
from event_commands import (
    EventCommands, catalogue, schema, FIELDS, BELHALLA_ADDRESS,
    BELHALLA_TILE_TABLES,
)


class BelhallaSequenceTests(unittest.TestCase):
    def setUp(self):
        self.base = Rom(next(ROOT.glob('*.sfc')))
        self.index, self.command = next(
            (i, n) for i, entry in enumerate(catalogue()['entries'])
            for n, command in enumerate(entry['commands'])
            if schema(command) == 'asm_belhalla_meteors'
        )

    def test_all_tables_roundtrip_in_both_header_formats(self):
        for header in (0, 512):
            rom = copy(self.base)
            rom.header = header
            rom.data = bytearray(header) + self.base.data
            model = EventCommands(rom, self.index)
            values = model.values(self.command)
            fields = FIELDS['asm_belhalla_meteors']
            self.assertEqual(len(values), 93)
            self.assertEqual(values[:6], [4, 50, 4, 8, 49, 0])
            self.assertEqual(values[15:17], [6, 49])
            self.assertEqual(model.write({self.command: values}), [])
            changed = [
                4 - value if label.endswith('direction') else (value + 1) % 64
                for value, (label, _, _, _, _) in zip(values, fields)
            ]
            before = bytes(rom.data)
            model.write({self.command: changed})
            self.assertEqual(EventCommands(rom, self.index).values(self.command), changed)
            allowed = {
                BELHALLA_ADDRESS + header + offset
                for _, offset, _, _, _ in fields
            }
            actual = {i for i, (a, b) in enumerate(zip(before, rom.data)) if a != b}
            self.assertEqual(actual, allowed)
            self.assertEqual(len(rom.data), len(before))
            self.assertEqual(rom.data[0x1ef81b + header:0x1ef81d + header], b'\xff\xff')
            for address, count in BELHALLA_TILE_TABLES:
                at = address + count * 2 + header
                self.assertEqual(rom.data[at:at + 2], b'\xff\xff')
            with self.assertRaises(ValueError):
                model.write({self.command: values})

    def test_invalid_drafts_and_changed_code_are_rejected(self):
        for field, value in ((0, 64), (1, -1), (2, 2), (92, 64)):
            rom = copy(self.base)
            rom.data = bytearray(self.base.data)
            model = EventCommands(rom, self.index)
            draft = model.values(self.command)
            draft[0] = 10
            draft[field] = value
            before = bytes(rom.data)
            with self.assertRaises(ValueError):
                model.write({self.command: draft})
            self.assertEqual(bytes(rom.data), before)
        for address in (0x1dc735, 0x1ef60f, 0x1ef81b, 0x1efaf8, 0x1efb19):
            rom = copy(self.base)
            rom.data = bytearray(self.base.data)
            rom.data[address + rom.header] ^= 1
            with self.assertRaises(ValueError):
                EventCommands(rom, self.index)
