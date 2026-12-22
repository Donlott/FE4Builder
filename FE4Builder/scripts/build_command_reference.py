"""Rebuild docs/event-commands.md from the same catalogue and help as the editor."""
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from event_commands import FIELDS, HELP, catalogue, schema

from event_categories import command_groups
from event_structure import BRANCHES

NAMES = {2:'Go To', 7:'Check Permanent Flag', 8:'Check Chapter Flag',
         35:'Load Unit Group', 40:'Load Unit Group (Silent)', 43:'Continue from Map Sprite Halt',
         59:'Map Transition (Event 3B)', 'asm_hide_unit':'Hide Unit',
         'change_unit_faction':"Change Unit’s Faction Slot", 'give_item_equip':'Give Unit PID and Equip',
         'delete_faction_ai':'Delete Faction’s AI', 'revive_faction_ai':'Revive Faction’s AI'}


def title(key, command):
    name = command['name'].split(' / ')[-1]
    if name.isupper():
        name = name.replace('UNITGROUP', 'UNIT_GROUP').replace('_', ' ').title()
        name = name.replace('Pid', 'PID').replace('Sfx', 'SFX').replace(' Bg', ' BG')
    suffix = {'asm_ch8_warp_out':' — Chapter 8',
              'asm_place_arion_scene_appearance':' — Arion scene',
              'asm_prepare_arion_appearance':' — Arion scene',
              'asm_reveal_arion_scene_appearance':' — Arion scene'}
    return NAMES.get(key, name) + suffix.get(key, '')


def build():
    uses = defaultdict(list)
    entries = catalogue()['entries']
    for event in entries:
        for command in event['commands']:
            key = schema(command)
            assert command['editable'] == (key in FIELDS)
            uses[key].append((event, command))
    groups = command_groups(uses)
    keys = sum(groups.values(), [])
    assert len(set(keys)) == len(keys) and set(keys) == set(uses), set(keys) ^ set(uses)
    lines = ['# Event command reference', '',
             f"FE4Builder recognizes **{len(keys)} command types** across {len(entries)} scripts "
             f"({sum(map(len, uses.values())):,} command occurrences). "
             f"{len(set(keys) & (FIELDS.keys() | BRANCHES.keys()))} types have editing controls. The rest are read-only.", '',
             'Find a task below or search by command name, opcode or event label. Each entry gives one example you can open in Maps & Events → Event Editor. Counts refer to script entries, regardless of how often they run in game.', '',
             'Function | Types | Editable | Read-only', '---|---:|---:|---:']
    for group, members in groups.items():
        n = sum(k in FIELDS or k in BRANCHES for k in members)
        lines.append(f"[{group}](#{group.lower().replace(' ', '-')}) | {len(members)} | {n} | {len(members)-n}")
    lines += ['', '## Reading the entries', '',
              'Each Run ASM routine and Run Event Condition operation has its own entry. Set Scripted Action has two variants. Editable fields are the controls exposed by the editor. Other operands can remain locked. Read-only commands can still use parameters or depend on earlier commands.', '',
              'The catalogue covers the bundled chapter scripts. Custom routines and chapter trigger tables are outside this list. The editor checks the ROM layout before allowing changes. Shared routine edits can affect several events.', '',
              'For a stat reward, start with **Clear Battle Data**, then **Add Unit Stat**, then **Show Event Stat Gains**. For conditional dialogue, check a flag before **Jump If True** or **Jump If False**. Check the existing destination before changing the test.', '']
    for group, members in groups.items():
        lines += ['## '+group, '']
        for key in sorted(members, key=lambda k:title(k, uses[k][0][1])):
            rows = uses[key]
            event, c = rows[0]
            code = f"${c['opcode']:02X}"
            if key in (65534, 65535):
                code = 'FE FE' if key == 65534 else 'FF FF'
            elif c.get('action') is not None:
                code = f"Set Scripted Action {code} / ${c['condition']:02X} / ${c['action']:02X}"
            elif c.get('condition') is not None:
                code = f"Run Event Condition {code} / ${c['condition']:02X}"
            elif c.get('routine'):
                code = f"Run ASM {code} / {c['routine']}"
            count = len(rows)
            lines += ['### '+title(key,c), '',
                      f"`{code}` · {count} {'use' if count==1 else 'uses'} · Example **{event['label']}**", '']
            if key in BRANCHES:
                lines += ['**Editable** — destination command in the same event', '']
            elif key in FIELDS:
                fields = ', '.join(f[0] for f in FIELDS[key])
                if key == 'asm_belhalla_meteors':
                    fields = 'caster positions and directions, wave centres and individual impact tiles'
                lines += ['**Editable** — '+fields, '']
            else:
                lines += ['**Read-only**', '']
            lines += [HELP[key].strip(), '']
            if key == 'scripted_battle':
                lines += ['**Scripted Battle Editor** — For Gandolf and Midir, edit both participants together, inventory slot, opening and secondary dialogue, striking side, hit, critical and lethal damage. The script has room for one exchange. Clear or replace the unreadable secondary dialogue before allowing survival. The later Hide Unit command can still hide Midir.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    (ROOT / 'docs/event-commands.md').write_text(build(), encoding='utf-8')
