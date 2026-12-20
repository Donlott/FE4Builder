"""Private event blocks in unused Project Naga ExHiROM banks, without file growth."""
from hashlib import sha256
from struct import pack,unpack_from

FIRST,END=0x490000,0x4f0000
PAGE=256
HEADER=64
MAGIC=b'FE4BEVT1'
TABLE=0xfe8bf


def size_for(length,count):
    size=(HEADER+length+4*count+PAGE-1)//PAGE*PAGE
    if size>65536:
        raise ValueError('The event and its metadata must fit in a single ROM bank.')
    return size


def digest(block):
    return sha256(block[:32]+block[HEADER:]).digest()


def expanded(original,start,growth):
    # The original anchors retain their identities. Synthetic one-byte
    # descriptors describe capacity only, never instructions sent to the CPU.
    commands=[]
    shift=0
    for c in original['commands']:
        pos=c['offset']
        for _ in range(growth.get(pos,0)):
            commands.append(dict(opcode=253,offset=pos+shift,size=1,name='YIELD',editable=False))
            shift+=1
        commands.append(dict(c,offset=pos+shift))
    if shift!=sum(growth.values()):
        raise ValueError('Invalid event section map.')
    return dict(original,commands=commands,growth=growth,
                profile=dict(start=start,length=original['profile']['length']+shift))


def read(rom,original,start):
    address=start-HEADER
    if address%PAGE or not FIRST<=address<END:
        raise ValueError('Event moved outside verified FE4Builder storage.')
    at=address+rom.header
    head=rom.data[at:at+HEADER]
    if len(head)!=HEADER or head[:8]!=MAGIC:
        raise ValueError('Unrecognized private event block.')
    owner,length,count=unpack_from('<HHH',head,8)
    size=size_for(length,count)
    block=rom.data[at:at+size]
    if (owner!=original['id'] or (address&65535)+size>65536 or len(block)!=size
            or digest(block)!=head[32:64]):
        raise ValueError('Private event storage is damaged or the pointer has the wrong owner.')
    growth=dict(unpack_from('<HH',block,HEADER+length+4*i) for i in range(count))
    if not growth or len(growth)!=count or original['profile']['length']+sum(growth.values())!=length:
        raise ValueError('Invalid private event size.')
    return expanded(original,start,growth),bytes(block[HEADER:HEADER+length])


def allocate(rom,length,count):
    from event_commands import catalogue
    from portraits import pc_address
    if len(rom.data)-rom.header!=0x800000:
        raise ValueError('Event relocation requires an 8 MiB Project Naga ROM.')
    needed=size_for(length,count)
    refs=set()
    for e in catalogue()['entries']:
        at=TABLE+rom.header+3*e['id']
        try:refs.add(pc_address(int.from_bytes(rom.data[at:at+3],'little')))
        except ValueError:continue
    for bank in range(FIRST,END,65536):
        at=bank+rom.header
        data=rom.data[at:at+65536]
        pos=0
        # Only claim blank banks or a blank tail after verified owned blocks.
        while data[pos:pos+8]==MAGIC:
            _,length,n=unpack_from('<HHH',data,pos+8)
            size=size_for(length,n)
            block=data[pos:pos+size]
            if len(block)!=size or digest(block)!=block[32:64]:break
            pos+=size
        if pos+needed>65536:continue
        if any(bank+pos<=p<bank+65536 for p in refs):continue
        if data[pos:] in (bytes(65536-pos),b'\xff'*(65536-pos)):
            return bank+pos+HEADER
    raise ValueError('No verified free event bank has enough room. The ROM has not been expanded.')


def store(rom,entry,raw):
    growth=entry['growth']
    start=entry['profile']['start']
    size=size_for(len(raw),len(growth))
    at=start+rom.header-HEADER
    block=bytearray(size)
    block[:14]=MAGIC+pack('<HHH',entry['id'],len(raw),len(growth))
    block[HEADER:HEADER+len(raw)]=raw
    for i,item in enumerate(sorted(growth.items())):
        offset=HEADER+len(raw)+4*i
        block[offset:offset+4]=pack('<HH',*item)
    block[32:64]=digest(block)
    rom.data[at:at+size]=block
    ref=TABLE+rom.header+3*entry['id']
    rom.data[ref:ref+3]=start.to_bytes(3,'little')


def reseal(data,header,entry):
    if 'growth' not in entry:return
    at=entry['profile']['start']+header-HEADER
    size=size_for(entry['profile']['length'],len(entry['growth']))
    data[at+32:at+64]=digest(data[at:at+size])


def grow(draft,limit,delta):
    from event_commands import catalogue
    from event_structure import sections,fill_gap
    from villages import entries
    m=draft.model
    original=catalogue()['entries'][m.index]
    if any(c['opcode']==0x4d for c in m.commands):
        raise ValueError('This scene uses a bank-local scripted battle. Keep it in its original block.')
    if any(v['event_id']==original['id'] for v in entries()):
        raise ValueError('Village scripts have dedicated storage. Use Village Rewards for this event.')
    growth=dict(m.entry.get('growth',{}))
    old=m.profile['start']
    # Convert this anchor back to its original offset.
    anchor=limit
    for key,amount in sorted(growth.items()):
        if key<=anchor:anchor-=amount
    growth[anchor]=growth.get(anchor,0)+delta
    start=allocate(m.rom,len(m.snapshot)+delta,len(growth))
    entry=expanded(original,start,growth)
    raw=bytearray(m.snapshot)
    raw[limit:limit]=bytes([253])*delta
    def shift(at):return at+delta if at>=limit else at
    commands=[]
    for c in m.commands:
        pos=shift(c['offset'])
        if c['opcode'] in (2,3,4):
            target=int.from_bytes(raw[pos+1:pos+3],'little')-(old&65535)
            if target not in {x['offset'] for x in m.commands}:
                raise ValueError('Jump target is outside this event.')
            word=(start&65535)+shift(target)
            raw[pos+1:pos+3]=word.to_bytes(2,'little')
        commands.append(dict(c,offset=pos))
    # Rebase hidden jumps over previously freed space as well.
    for first,last,_,_,end in draft.parts:
        if end or last==limit:continue
        pos=max([first]+[c['offset']+c['size'] for c in m.commands if first<=c['offset']<last])
        if pos<last and m.snapshot[pos]==2:
            raw[shift(pos):shift(last)]=fill_gap(entry,shift(pos),shift(last))
    parts=list(sections(entry,raw))
    m.entry,m.profile,m.commands,m.snapshot=entry,entry['profile'],commands,bytes(raw)
    draft.parts=parts
