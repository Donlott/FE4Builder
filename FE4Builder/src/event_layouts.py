"""Shared structural checks for edits made by the linked event editors."""
import hashlib,json
from functools import lru_cache
from rom import DATA_DIR

@lru_cache(maxsize=1)
def talk_flags():
    # Keep original groups stable even if a user assigns two talks the same flag.
    from conversations import catalogue
    groups={}
    for entry in catalogue()['entries']:
        for i,flag in enumerate(entry.get('original_flags',())):
            groups.setdefault((entry['chapter'],flag),[]).extend(
                (entry['checks'][i]+1,entry['tables'][i]+2))
    return groups

@lru_cache(maxsize=1)
def profiles():
    data=json.loads((DATA_DIR/'conversations.json').read_text(encoding='utf-8'))
    result={(p['start'],p['length']):p for p in data['profiles']}
    objectives=json.loads((DATA_DIR/'objectives.json').read_text(encoding='utf-8'))
    result.update({(p['start'],p['length']):p for p in objectives['profiles']})
    commands=json.loads((DATA_DIR/'event_commands.json').read_text(encoding='utf-8'))
    result.update({(p['start'],p['length']):p for p in commands['profiles']})
    return result

def checked(rom,profile):
    profile=profiles().get((profile['start'],profile['length']),profile)
    start=profile['start']+rom.header;end=start+profile['length']
    if start<rom.header or end>len(rom.data):raise ValueError('Event data is outside this ROM.')
    raw=bytes(rom.data[start:end]);masked=bytearray(raw)
    for (_,original),addresses in talk_flags().items():
        local=[a-profile['start'] for a in addresses if profile['start']<=a<end-rom.header]
        if not local:continue
        values={rom.data[a+rom.header] for a in addresses if a+rom.header<len(rom.data)}
        if len(values)!=1 or max(values)>=80 or max(addresses)+rom.header>=len(rom.data):
            raise ValueError('Linked Talk flags disagree or are outside the supported range.')
        for offset in local:masked[offset]=original
    for address in profile.get('objectives',[]):
        if raw[address-profile['start']] not in (2,0x0f):raise ValueError('An objective command has an unsupported opcode.')
    for switch in profile.get('switches',[]):
        at=switch['address']-profile['start'];command=raw[at:at+5]
        original=bytes.fromhex(switch['original'])
        editable_faction=(original[:2]==b'\x4a\x53' and command[:2]==original[:2]
                          and all(any(offset<=at+i and at+i<offset+size for offset,size in profile['masks']) for i in (2,3,4)))
        if command not in (original,b'\xfd'*5) and not editable_faction:
            raise ValueError('A recruitment command was changed by another tool. Its layout is unsupported.')
    changed_dialogues=[]
    for address,reference in profile.get('dialogues',[]):
        at=address-profile['start'];original=bytes.fromhex(reference)
        if raw[at:at+3]!=original:changed_dialogues.append(address)
        # Only known dialogue operands are normalized. Their surrounding
        # commands, flags and event destinations still have to match exactly.
        masked[at:at+3]=original
    for at,size in profile['masks']:masked[at:at+size]=bytes(size)
    if hashlib.sha256(masked).hexdigest()!=profile['hash']:
        from event_structure import by_span,decode
        entry=by_span().get((profile['start'],profile['length']))
        if entry:
            decode(entry,raw,masked)
    if hashlib.sha256(masked).hexdigest()!=profile['hash']:
        raise ValueError('This event layout differs from the supported reference. Editing is disabled to preserve custom code.')
    if changed_dialogues:
        from dialogue import Dialogue
        for address in changed_dialogues:
            try:Dialogue(rom,{'address':address})
            except ValueError as error:
                raise ValueError(f'Dialogue pointer at PC {address:06X} is unsupported: {error}') from error
    # Keep the actual bytes, including relocated dialogue pointers, so the
    # callers' stale-draft checks still detect changes made by another editor.
    return raw
