"""Existing conversation participants, talk availability and recruitment switches."""
import json
from functools import lru_cache
from rom import DATA_DIR,character_modules
from event_layouts import checked,profiles,talk_flags

@lru_cache(maxsize=1)
def catalogue():return json.loads((DATA_DIR/'conversations.json').read_text(encoding='utf-8'))

def character_names(rom):
    modules=character_modules();field=next(f for f in modules[0].fields if f.reference=='FE4 Character Numbers.txt')
    names={key:value for key,value in field.options.items() if key>0 and key!=65535}
    from names import NameEditor
    for module in modules:
        idfield=next((i for i,f in enumerate(module.fields) if f.reference=='FE4 Character Numbers.txt'),None)
        namefield=next((i for i,f in enumerate(module.fields) if f.reference=='FE4 Character Name Numbers.txt'),None)
        if idfield is None or namefield is None:continue
        for index in range(module.count):
            values=rom.values(module,index)
            try:names[values[idfield]]=NameEditor(rom,values[namefield]).current
            except ValueError:pass
    return names

class Conversation:
    def __init__(self,rom,index):
        self.rom=rom;self.index=index;self.entry=catalogue()['entries'][index];e=self.entry
        for address,raw in e['guards']:
            if bytes(rom.data[address+rom.header:address+rom.header+len(raw)//2])!=bytes.fromhex(raw):
                raise ValueError('A linked event or talk table was relocated. Reopen the original supported layout to edit this conversation.')
        self.snapshots={tuple(key):checked(rom,profiles()[tuple(key)]) for key in e['profiles']}
        def pair(at):return tuple(int.from_bytes(rom.data[at+rom.header+i:at+rom.header+i+2],'little') for i in (0,2))
        self.pair=pair(e['checks'][0]+2)
        if any(pair(at+2)!=self.pair for at in e['checks']):raise ValueError('Linked talk conditions disagree. Their participant fields cannot be safely synchronized.')
        if e['editable']:
            if any(pair(at+3)!=self.pair for at in e['tables']):raise ValueError('The Talk menu table and conversation condition disagree.')
            for marker in e['markers']:
                at=marker['address']+rom.header
                if tuple(rom.data[at:at+2])!=self.pair:raise ValueError('A linked Talk target disagrees with the conversation condition.')
        self.recruit_commands=[bytes(rom.data[r['address']+rom.header:r['address']+rom.header+5]) for r in e['recruits']]
        self.enabled=[command!=b'\xfd'*5 for command in self.recruit_commands]
        self.flag_groups=[talk_flags()[e['chapter'],f] for f in e.get('original_flags',())]
        self.flags=[rom.data[group[0]+rom.header] for group in self.flag_groups]

    def flag_options(self):
        from event_commands import chapter_flag_options
        chapter=self.entry['chapter']
        labels=chapter_flag_options(chapter,self.rom)
        for other in catalogue()['entries']:
            if other['chapter']!=chapter:continue
            for i,t in enumerate(other['tables']):
                value=self.rom.data[t+self.rom.header+2]
                if value not in labels:continue
                label=other['labels'][min(i,len(other['labels'])-1)]
                if labels[value]=='Unnamed flag':labels[value]=label
                elif label not in labels[value]:labels[value]+=' / '+label
        return labels

    def write(self,initiator,target,enabled,flags=None):
        e=self.entry;rom=self.rom
        current=Conversation(rom,self.index)
        if current.snapshots!=self.snapshots:raise ValueError('Linked event data changed while this editor was open. Reload before writing.')
        if len(enabled)!=len(self.enabled) or any(type(v) is not bool for v in enabled):raise ValueError('Incorrect recruitment switches.')
        if any(type(v) is not int for v in (initiator,target)):raise ValueError('Choose valid character IDs.')
        pair=(initiator,target)
        if pair!=self.pair:
            if not e['editable']:raise ValueError('This conversation uses an unverified or substitute-aware availability route. Its participants are read-only.')
            field=next(f for f in character_modules()[0].fields if f.reference=='FE4 Character Numbers.txt')
            valid={key for key in field.options if key>0 and key!=65535}
            if initiator not in valid|{65535} or target not in valid:raise ValueError('Choose named characters; only the initiator may be Any character.')
            if initiator==target:raise ValueError('A character cannot talk to themselves.')
            if e['markers'] and (initiator>255 or target>255):raise ValueError('This conversation has byte-sized Talk targets: both IDs must be at most 255.')
            for i,other in enumerate(catalogue()['entries']):
                if i==self.index or other['chapter']!=e['chapter'] or other['kind']!=4:continue
                at=other['checks'][0]+rom.header
                a=int.from_bytes(rom.data[at+2:at+4],'little');b=int.from_bytes(rom.data[at+4:at+6],'little')
                if target==b and (initiator==a or 65535 in (initiator,a)):
                    raise ValueError('That participant pair overlaps another conversation in this chapter. Its event could fire instead.')
        edits=[]
        details=[]
        if flags is not None:
            if len(flags)!=len(self.flags) or any(type(v) is not int or not 0<=v<80 for v in flags):
                raise ValueError('Choose a chapter flag from 0 to 79 for each verified Talk route.')
            if len(set(flags))!=len(flags):
                raise ValueError('Keep separate conversation outcomes on different flags.')
            for group,old,new in zip(self.flag_groups,self.flags,flags):
                if old==new:continue
                edits.extend((at,bytes([new])) for at in group)
                details.append(f'Talk availability flag {old} → {new} ({len(group)//2} routes).')
        if e['editable']:
            words=initiator.to_bytes(2,'little')+target.to_bytes(2,'little')
            edits.extend((at+2,words) for at in e['checks']);edits.extend((at+3,words) for at in e['tables'])
            edits.extend((m['address'],bytes([initiator,target])) for m in e['markers'])
        for r,on,command in zip(e['recruits'],enabled,self.recruit_commands):
            active=command if command!=b'\xfd'*5 else bytes.fromhex(r['original'])
            edits.append((r['address'],active if on else b'\xfd'*5))
        for at,raw in edits:rom.data[at+rom.header:at+rom.header+len(raw)]=raw
        return [f'Conversation participants {self.pair} → {pair}; recruitment {self.enabled} → {enabled}.']+details

def trigger_hint(chapter, label):
    """Summarize the original event header, never the current save state."""
    import re
    if label.endswith('Opening'):
        return 'Chapter opening'
    lines = catalogue()['chapters'][chapter]['source'].splitlines()
    normalize = lambda s: re.sub('[^a-z0-9]', '', s.lower())
    hints = []
    for i, line in enumerate(lines):
        match = re.match(r'\s*EVENT\s+[^,]+,\s*Event(\w+)', line)
        if not match or normalize(match[1]) != normalize(label):
            continue
        checks = []
        for previous in reversed(lines[:i]):
            check = previous.split(';')[0].strip()
            if not check:
                continue
            if not check.startswith('CHECK_'):
                break
            op, _, args = check.partition(' ')
            parts = [v.strip() for v in args.split(',')]
            if op == 'CHECK_TURN_PHASE_AI_ACTOR' and len(parts) == 2:
                check = f'Turn {parts[0]}, {parts[1].replace("FS_", "")} phase'
            elif op == 'CHECK_SEIZING_CASTLE':
                check = 'Seizure of ' + parts[-1].split('_')[-1]
            elif op in ('CHECK_TALK','CHECK_CHILD_TALK'):
                check = 'During another conversation'
            elif op in ('CHECK_FLAG_SET','CHECK_FLAG_UNSET'):
                check = parts[0].split('_')[-1] + (' is set' if op.endswith('_SET') else ' is clear')
            checks.append(check)
        if checks:
            hints.append(' + '.join(reversed(checks)))
    return ' or '.join(dict.fromkeys(hints)) or 'See Chapter triggers in the Event Editor'


def availability(model, pair, name):
    """Return a summary and links to matching live target setters in this chapter."""
    import event_commands as ec
    rom, entry = model.rom, model.entry
    chapter = entry['chapter']
    a, b = pair
    lines, links = [], []
    def word(at):
        return int.from_bytes(rom.data[at:at+2], 'little')

    tables = entry['tables']
    # The two Chapter 6 army handlers accept AnyCharacter, but the menu
    # lists individual units. Only inspect the known, bounded talk table.
    if chapter == 6 and a == 65535 and not tables:
        base = 0x3283ff + rom.header
        if word(0x328300 + rom.header) == 0x83ff and word(base+96) == 65535:
            tables = [at-rom.header for at in range(base,base+96,8)
                      if word(at)==chapter and word(at+5)==b]
            if tables:
                lines.append('Eligible initiators · ' + ', '.join(name(word(t+rom.header+3)) for t in tables))
    for address in tables:
        at = address + rom.header
        flag, cost = rom.data[at+2], rom.data[at+7]
        gate = 'No flag gate' if flag == 255 else f'Chapter {word(at)} flag {flag} (${flag:02X}) must be OFF'
        money = {0:'', 1:' · Initiator needs at least 10,000 gold'}.get(cost, ' · Unknown money check')
        text = 'Chapter Talk table · ' + gate + money
        if text not in lines:
            lines.append(text)

    reverse = []
    for other in catalogue()['entries']:
        if other['chapter'] != chapter or other is entry:
            continue
        at = other['checks'][0] + rom.header
        if (word(at+2), word(at+4)) == (b, a):
            reverse.append(other)
    if reverse:
        same = any(set(entry['events']).intersection(o['events']) for o in reverse)
        direction = 'Reverse conversation defined' + (' · Shares the event' if same else ' · Separate event')
    else:
        direction = 'No exact reverse conversation found'
    if entry['kind'] == 22:
        direction += ' · Child/substitute check'
    flags = sorted({rom.data[t+rom.header+1] for t in entry['checks']} - {255})
    if flags and not tables:
        lines.append('Conversation checks require a clear flag · ' + ' / '.join(f'{v} (${v:02X})' for v in flags))

    kinds = {'talk_target','talk_unmarried','child_talk_target','asm_father_match',
             'asm_parent_talk','asm_candidate_talk'}
    incomplete = False
    for i, event in enumerate(ec.catalogue()['entries']):
        if event['chapter'] != chapter:
            continue
        try:
            script = ec.EventCommands(rom, i)
        except ValueError:
            incomplete = True
            continue
        for j, command in enumerate(script.commands):
            kind = ec.schema(command)
            if kind not in kinds:
                continue
            try:
                v = script.values(j)
            except ValueError:
                incomplete = True
                break
            if kind == 'talk_target':
                if (a,b) != tuple(v):
                    continue
                rule = 'Set Talk Target'
            elif kind in ('talk_unmarried','child_talk_target'):
                if a not in v[::2] or b not in v[1::2] or 255 in pair:
                    continue
                rule = 'Both must be unmarried' if kind == 'talk_unmarried' else 'Child or substitute'
                rule += ' · Depends on which units are present'
            elif kind == 'asm_father_match':
                if (a,b) != (v[0],v[2]):
                    continue
                rule = 'Required father — ' + name(v[1])
            else:
                if a != v[1] or b not in v[2:]:
                    continue
                rule = 'First available candidate with father ' + name(v[0])
            hint = trigger_hint(chapter,event['label'])
            links.append((event['id'],j,event['label'],rule,hint))
    if links:
        lines.append('Event activation · The command must run. A later target can replace it.')
    elif not tables:
        lines.extend(marriage_reference(entry) or ['No verified activation found. Check the chapter conditions and custom routines.'])
    if incomplete:
        lines.append('Some event layouts could not be verified. The list may be incomplete.')
    return [direction] + lines, links


def marriage_reference(entry):
    """Match original talk handlers to marriage setters in the chapter header."""
    import re
    source = catalogue()['chapters'][entry['chapter']]['source']
    norm = lambda s: re.sub('[^a-z0-9]', '', s.lower())
    labels = {norm(label) for label in entry['labels']}
    pairs = set()
    for a,b,event in re.findall(r'CHECK_(?:CHILD_)?TALK\s+\w+,\s*(\w+),\s*(\w+)\s+EVENT\s+\w+,\s*Event(\w+)',source):
        if norm(event) in labels:
            pairs.add((a,b))
    stack = []
    result = []
    for raw in source.splitlines():
        line = raw.split(';')[0].rstrip()
        if not line:
            continue
        indent = len(line)-len(line.lstrip())
        line = line.strip()
        while stack and stack[-1][0]>=indent:
            stack.pop()
        if line.startswith('CHECK_'):
            stack.append((indent,line))
        if not line.startswith(('SET_TALK_TARGET_IF_MARRIED ', 'SET_TALK_TARGET_IF_CHILDREN_MARRIED ')):
            continue
        args = re.findall(r'\w+',line)[2:]
        mid = len(args)//2
        if any(a in args[:mid] and b in args[mid:] for a,b in pairs):
            details = [s.replace('CHECK_TURN_PHASE_AI_ACTOR AnyTurn, FS_Player','Player phase')
                       .replace('CHECK_FLAG_SET ', 'ON — ').replace('CHECK_FLAG_UNSET ', 'OFF — ')
                       for _,s in stack]
            result.append('Chapter reference · Married pair · ' + ' · '.join(details+['Trigger flag — '+line.split()[1].rstrip(',')]))
    return list(dict.fromkeys(result))
