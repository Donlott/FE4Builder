"""Father-based candidate selection edits only its five operands."""
import unittest
from copy import copy
from rom import ROOT, Rom
from event_commands import EventCommands, catalogue, schema, CANDIDATE_TALK_ADDRESS


class CandidateTalkRoutineTests(unittest.TestCase):
    def test_operand_roundtrip_and_guards_with_both_headers(self):
        base = Rom(next(ROOT.glob('*.sfc')))
        index, command = next(
            (i, n) for i, entry in enumerate(catalogue()['entries'])
            for n, row in enumerate(entry['commands'])
            if schema(row) == 'asm_candidate_talk'
        )
        for header in (0, 512):
            rom = copy(base)
            rom.header = header
            rom.data = bytearray(header) + base.data
            model = EventCommands(rom, index)
            self.assertEqual(model.values(command), [8, 25, 62, 60, 61])
            before = bytes(rom.data)
            with self.assertRaises(ValueError):
                model.write({command: [8, 25, 62, 60, 255]})
            self.assertEqual(bytes(rom.data), before)
            model.write({command: [5, 1, 63, 59, 58]})
            self.assertEqual(EventCommands(rom, index).values(command), [5, 1, 63, 59, 58])
            from event_commands import FIELDS
            allowed = {CANDIDATE_TALK_ADDRESS + header + offset + byte
                       for _, offset, size, _, _ in FIELDS['asm_candidate_talk']
                       for byte in range(size)}
            changed = {i for i, (old, new) in enumerate(zip(before, rom.data)) if old != new}
            self.assertTrue(changed)
            self.assertTrue(changed <= allowed)
            self.assertEqual(len(rom.data), len(before))
            with self.assertRaises(ValueError):
                model.write({command: [8, 25, 62, 60, 61]})
            rom.data[CANDIDATE_TALK_ADDRESS + header] = 0
            with self.assertRaises(ValueError):
                EventCommands(rom, index)
