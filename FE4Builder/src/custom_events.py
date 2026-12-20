"""ROM-resident, independently triggered event scripts for Project Naga."""
from hashlib import sha256
from struct import pack
from event_commands import catalogue
from events import CHAPTERS

BASE=0x4e0000
SIZE=65536
FIRST=0x232
SLOTS=24
SPACE=1024
META=0x6800
MAGIC=b'FE4BEVTNEW1'
MODES=('First map check','Turn and phase','Chapter flag ON','Chapter flag OFF')
HOOKS=((0xc1d8,bytes.fromhex('c93202b01c'),bytes.fromhex('5c00810eea')),
       (0x683be,bytes.fromhex('22d88386'),bytes.fromhex('2200820e')))
# Continue native lookup for IDs below $232. Additional IDs point to
# independent 1 KiB slots in bank $4E. Preserve the original busy check.
LOOKUP=bytes.fromhex('c93202 b004 5cddc180 c94a02 9004 5cf9c180 8d3217 38 e93102'
                     ' 0a0a0a0a0a0a0a0a0a0a aa a9004e 8525 8624 5cf2c180')
# Run the original map checks first. Ask the engine for the active event
# chapter, then run its additional condition list at $0E:8400 + chapter*512.
DISPATCH=bytes.fromhex('22d88386 22578386 c90c00 9001 6b eb 0a 18 690084 a8 f40e0e ab ab 5cd88386')


def checksum(block):
    return sha256(block[:32]+block[64:]).digest()


def block_for(rom,create=False):
    h=rom.header
    block=rom.data[h+BASE:h+BASE+SIZE]
    active=block.startswith(MAGIC)
    if not active and not create:
        if any(rom.data[h+at:h+at+len(new)]==new for at,old,new in HOOKS):
            raise ValueError('Incomplete custom event installation. Restore a backup.')
        return None
    if len(rom.data)-h!=0x800000 or rom.data[h+0x40ffd5]!=0x35:
        raise ValueError('New events require an 8 MiB Project Naga ROM.')
    for at,old,new in HOOKS:
        if rom.data[h+at:h+at+len(old)]!=(new if active else old):
            raise ValueError(f'Event engine conflict at PC ${at:06X}.')
    for start,signature in (
        (0x68357,'8b084bab5aacc50ee220adc70e48c220abb900007a28ab6b'),
        (0x68db5,'b027b9000029ff00c9ff00f00622509a86b016b9010022cbc180b00cb9000029ff0022d699868001ea9818690300a860'),
        (0xc1cb,'8b8500ad1a17d0269c1c17a500c93202b01c8d32170a186d3217aabfbfe88f8524bfc0e88f852522fcc18018800138ab6b'),
        (0x6839b,'8b084babda5a22348386aeab0ee220adad0e48c220abbd0500a8e220bd070048c220ab22d883867afa28ab6b')):
        expected=bytearray.fromhex(signature)
        for at,old,new in HOOKS:
            if active and start<=at<start+len(expected):
                expected[at-start:at-start+len(new)]=new
        if rom.data[h+start:h+start+len(expected)]!=expected:
            raise ValueError('Unrecognized chapter event engine. Cannot safely install triggers.')
    if active:
        if block[32:64]!=checksum(block) or block[15]>SLOTS:
            raise ValueError('Custom event storage was modified. Restore a backup.')
        return block
    if block not in (bytes(SIZE),b'\xff'*SIZE):
        raise ValueError('Bank $4E is occupied. Cannot install new events.')
    from event_storage import TABLE
    for entry in catalogue()['entries']:
        at=TABLE+h+3*entry['id']
        if rom.data[at+2] in (0x4e,0x0e):
            raise ValueError('An existing script references bank $4E.')
    block=bytearray(SIZE)
    block[:len(MAGIC)]=MAGIC
    block[0x8100:0x8100+len(LOOKUP)]=LOOKUP
    block[0x8200:0x8200+len(DISPATCH)]=DISPATCH
    block[SPACE:SPACE*(SLOTS+1)]=b'\xff'*(SPACE*SLOTS)
    return block


def records(block):
    for slot in range(block[15]):
        pos=META+slot*64
        chapter,mode,value,phase,flag,enabled=block[pos:pos+6]
        name=bytes(block[pos+6:pos+64]).split(b'\0')[0].decode('utf8')
        yield dict(chapter=chapter,mode=mode,value=value,phase=phase,flag=flag,enabled=enabled,name=name)


def rebuild(block):
    lists=[bytearray() for _ in CHAPTERS]
    for slot,r in enumerate(records(block)):
        pos=SPACE*(slot+1)
        if not r['enabled'] or block[pos:pos+2]==b'\xff\xff':continue
        mode=r['mode']
        out=lists[r['chapter']]
        if mode==1:out.extend(bytes([0x21,r['value'],r['phase'],0,0,0]))
        if mode in (2,3):out.extend(bytes([0x27+mode,r['value']]))
        out.extend(pack('<BBH',0x30,r['flag'],FIRST+slot))
        if mode:out.extend(bytes([0x25 if mode==1 else 0x2e,0x66,0x66]))
    for i,out in enumerate(lists):
        pos=0x8400+i*512
        block[pos:pos+512]=out.ljust(512,b'\xff')
    block[32:64]=checksum(block)


def configure(rom,slot,chapter,mode,value,phase,flag,enabled,name):
    block=block_for(rom,True)
    if slot is None:slot=block[15]
    if not 0<=slot<=block[15] or slot>=SLOTS:raise ValueError('All 24 custom event slots are in use.')
    if not name.strip() or len(name.strip().encode())>57 or '\0' in name:raise ValueError('Enter a name of 1–57 UTF-8 bytes.')
    if not (0<=chapter<12 and 0<=mode<4 and 0<=flag<80 and 0<=phase<=6):
        raise ValueError('Choose valid chapter, phase and flag values.')
    if mode==1 and not 1<=value<=127:raise ValueError('Turn must be 1–127.')
    if mode in (2,3) and (not 0<=value<80 or value==flag):
        raise ValueError('Choose a condition flag different from the completion flag.')
    for i,r in enumerate(records(block)):
        if i!=slot and chapter==r['chapter'] and flag==r['flag']:
            raise ValueError('Another custom event in this chapter uses this completion flag.')
    pos=META+slot*64
    block[pos:pos+64]=bytes([chapter,mode,value,phase,flag,int(enabled)])+name.strip().encode().ljust(58,b'\0')
    block[15]=max(block[15],slot+1)
    rebuild(block)
    for at,old,new in HOOKS:
        rom.data[rom.header+at:rom.header+at+len(old)]=new
    rom.data[rom.header+BASE:rom.header+BASE+SIZE]=block
    return slot


def describe(r,rom=None):
    from event_flags import labels
    def label(flag):
        name=labels(rom).get(f"{r['chapter']}:{flag}") if rom else None
        return f'{flag} ({name})' if name else str(flag)
    s=MODES[r['mode']]
    if r['mode']==1:s=f"Turn {r['value']} · "+('Player phase' if not r['phase'] else f"Faction slot {r['phase']}")
    if r['mode']>=2:s=f"Chapter flag {label(r['value'])} "+('ON' if r['mode']==2 else 'OFF')
    return f"{s} · Completion flag {label(r['flag'])}" + ('' if r['enabled'] else ' · Disabled')


def extras(rom):
    block=block_for(rom)
    if block is None:return []
    result=[]
    for slot,r in enumerate(records(block)):
        start=BASE+SPACE*(slot+1)
        result.append(dict(custom=slot,id=FIRST+slot,chapter=r['chapter'],label=r['name'],
                           source=describe(r,rom),settings=r,profile=dict(start=start,length=SPACE),
                           commands=[dict(offset=SPACE-2,opcode=65535,size=2,name='END_EVENT',editable=False)]))
    return result


def reseal(rom):
    at=BASE+rom.header
    block=rom.data[at:at+SIZE]
    rebuild(block)
    rom.data[at:at+SIZE]=block
