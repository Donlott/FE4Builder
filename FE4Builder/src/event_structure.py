"""Event assembly with protected anchors and optional private storage."""
from copy import copy
from functools import lru_cache
from event_branch_targets import TARGETS

BRANCHES={2:'Jump',3:'If true',4:'If false'}


def branch_row(op):
    return dict(opcode=op,name={2:'GO_TO',3:'JUMP_IF_TRUE',4:'JUMP_IF_FALSE'}[op],
                size=3,editable=False,condition=None,inserted_branch=True)


def branch_targets(commands,raw,start):
    positions={c['offset']:i for i,c in enumerate(commands)}
    links={}
    for i,c in enumerate(commands):
        if c['opcode'] not in BRANCHES:continue
        at=c['offset']+1
        offset=int.from_bytes(raw[at:at+2],'little')-(start&65535)
        if offset not in positions or positions[offset]==i:
            raise ValueError('Jump must land on another command in this event.')
        links[i]=positions[offset]
    return links


def point(raw,commands,start,index,target):
    word=(start&65535)+commands[target]['offset']
    if not 0<=word<65536 or word in (0xfefe,0xffff):
        raise ValueError('Destination crosses a bank or conflicts with an event marker.')
    pos=commands[index]['offset']+1
    raw[pos:pos+2]=word.to_bytes(2,'little')


def original_targets(entry):
    offsets=TARGETS.get(entry['id'],())
    if 'custom' in entry:return {}
    growth=entry.get('growth',{})
    jumps=[c['offset'] for c in entry['commands'] if c['opcode'] in BRANCHES]
    return dict(zip(jumps,(v+sum(n for k,n in growth.items() if k<=v) for v in offsets),strict=True))


# Commands with inline operands only. Original references used by other
# editors, script branches, engine routines and linked records stay put.
INLINE = {7,8,13,14,17,18,19,23,34,37,41,42,43,52,57,58,59,64,65,66,67,68,70,71,75,76,253,
          'character_sprite','register_group_sprites','load_faction_group','set_faction_group',
          'set_faction_hostility','set_unit_position','replace_unit','add_unit_stat',
          'add_unit_money','subtract_unit_money','send_inventory_supply','modify_love_points',
          'set_permanent_flag','set_unit_castle','delete_faction_ai','revive_faction_ai',
          'remove_unit','undeploy_unit','update_locations_map_changes','add_castle_money',
          'save_chapter_turncount','remove_chapter_struct','remove_area_restriction'}

# The original occurrences have external references. New copies have none.
NEW_ONLY = {12,20,35,36,40,'talk_target','talk_unmarried','child_talk_target',
            'deploy_group','deploy_group_child','give_item','give_item_equip','give_item_forced'}


def prefix(c):
    return bytes((74,c['condition'])) if c['opcode']==74 else bytes((c['opcode'],))


def fill_gap(entry,pos,limit):
    """Use a same-bank absolute jump to the fixed command whenever it fits."""
    size=limit-pos
    start=entry['profile']['start']
    target=(start&65535)+limit
    # Avoid introducing a skip marker or terminator in the operand.
    if size>=3 and target<65536 and target not in (0xfefe,0xffff) and not (size==3 and target>=0xfe00):
        return b'\x02'+target.to_bytes(2,'little')+b'\xfd'*(size-3)
    return b'\xfd'*size


@lru_cache(maxsize=1)
def templates():
    from event_commands import catalogue,schema
    result={}
    for entry in catalogue()['entries']:
        for c in entry['commands']:
            if schema(c) in INLINE | NEW_ONLY:
                result.setdefault(prefix(c),c)
    return result


def sections(entry, raw):
    """Each run ends at an immovable command or the original terminator."""
    from event_commands import schema
    start=entry['profile']['start']
    if 'custom' in entry:
        yield 0,entry['profile']['length']-2,entry['commands'][0],[],True
        return
    targets=set(original_targets(entry).values())
    run=[]
    for c in entry['commands']:
        at=c['offset']
        if run and at!=run[-1]['offset']+run[-1]['size']:
            raise ValueError('Non-contiguous event section.')
        if at not in targets and schema(c) in INLINE:
            run.append(c)
            continue
        first=run[0]['offset'] if run else at
        yield first,at,c,run,c['opcode']==65535 and at not in targets
        run=[]


def decode(entry,raw,normalized=None):
    """Validate new instructions and restore only original opcode bytes for hashing."""
    result=[]
    start=entry['profile']['start']
    if normalized is not None:
        for at,dest in original_targets(entry).items():
            normalized[at+1:at+3]=((start&65535)+dest).to_bytes(2,'little')
    for first,limit,anchor,original,end in sections(entry,raw):
        if normalized is not None:
            for c in original:
                head=prefix(c)
                normalized[c['offset']:c['offset']+len(head)]=head
            if end:
                normalized[limit:limit+2]=b'\xff\xff'
        pos=first
        while pos<limit:
            if end and raw[pos]==255:
                break
            if not end and raw[pos]==2 and raw[pos:limit]==fill_gap(entry,pos,limit):
                break
            head=raw[pos:pos+(2 if raw[pos]==74 else 1)]
            c=branch_row(raw[pos]) if raw[pos] in BRANCHES else templates().get(head)
            if not c or pos+c['size']>limit:
                raise ValueError('Invalid command or protected event boundary.')
            if c['opcode'] in (8,75,76) and (raw[pos+1]>11 or raw[pos+2]>79):
                raise ValueError('Invalid chapter or chapter flag.')
            node=dict(c,offset=pos)
            if c['opcode'] in (12,20):
                from scripted_battle import private
                pointer=int.from_bytes(raw[pos+1:pos+4],'little')
                if not pointer or private(pointer):
                    raise ValueError('Inserted dialogue needs an existing non-private scene.')
                node['shared_scene']=True
            result.append(node)
            pos+=c['size']
        if end:
            if raw[pos:limit+2]!=b'\xff'*(limit+2-pos):
                raise ValueError('Missing event terminator or invalid padding.')
            anchor=dict(anchor,offset=pos)
        result.append(anchor)
    branch_targets(result,raw,start)
    return result


@lru_cache(maxsize=1)
def by_span():
    from event_commands import catalogue
    return {(e['profile']['start'],e['profile']['length']):e for e in catalogue()['entries']}


def sample(rom,key,chapter):
    from event_commands import catalogue,schema,EventCommands
    ordered=sorted(enumerate(catalogue()['entries']),key=lambda row:row[1]['chapter']!=chapter)
    for i,entry in ordered:
        if not any(schema(c)==key for c in entry['commands']):
            continue
        try:
            source=EventCommands(rom,i)
        except ValueError:
            continue
        for index,c in enumerate(source.commands):
            if schema(c)==key:
                at=c['offset']
                if key in (12,20):
                    from scripted_battle import private
                    if private(source.values(index)[0]):continue
                    c=dict(c,shared_scene=True)
                return c,source.snapshot[at:at+c['size']],source.entry['label']+' · '+source.describe(index)
    raise ValueError('No verified example of this command remains in the ROM.')


class ScriptDraft:
    def __init__(self,model):
        self.base=model
        self.model=copy(model)
        self.parts=list(sections(model.entry,model.snapshot))
        self.dirty=False
        self.waits=0

    def bounds(self,index):
        commands=self.model.commands
        i=0
        for first,limit,anchor,_,end in self.parts:
            j=i
            while j<len(commands) and commands[j]['offset']<limit and commands[j]['opcode']!=65535:
                j+=1
            if i<=index<=j:
                used=sum(c['size'] for c in commands[i:j])
                return i,j,first,limit,end,limit-first-used
            i=j+1
        raise ValueError('Select a command in this event.')

    def links(self):
        m=self.model
        return branch_targets(m.commands,m.snapshot,m.profile['start'])

    def redirect(self,index,target):
        m=self.model
        if index not in self.links() or not index<target<len(m.commands):
            raise ValueError('Choose a later command to avoid a loop.')
        raw=bytearray(m.snapshot)
        point(raw,m.commands,m.profile['start'],index,target)
        self.check_layout(raw,m.commands)
        m.snapshot=bytes(raw)
        self.dirty=m.snapshot!=self.base.snapshot

    def check_layout(self,raw,commands):
        parsed=decode(self.model.entry,bytes(raw))
        visible={(c['offset'],c['opcode']) for c in parsed}
        if any((c['offset'],c['opcode']) not in visible for c in commands if c['opcode'] in BRANCHES):
            raise ValueError('This jump would be indistinguishable from automatic padding. Choose a destination farther ahead.')

    def insert_branch(self,index,op,target,drafts,after=None):
        if op not in BRANCHES or not index<=target<len(self.model.commands):
            raise ValueError('Choose a destination at or after the selected row.')
        trial=copy(self)
        trial.model=copy(self.model)
        if after is not None:
            if op!=4 or not index<target<after<len(self.model.commands):
                raise ValueError('Choose a nonempty true block, then an Else block, then the continuation.')
            _,drafts=trial.insert_branch(target,2,after,drafts)
            target+=1
        result=trial.edit(index,'insert',drafts,(branch_row(op),bytes([op,0,0]),target))
        self.model.__dict__.update(trial.model.__dict__)
        trial.model=self.model
        self.__dict__.update(trial.__dict__)
        return result

    def edit(self,index,action,drafts,template=None):
        # Only publish a layout after relocation and all incoming links validate.
        trial=copy(self)
        trial.model=copy(self.model)
        result=trial._edit(index,action,drafts,template)
        self.model.__dict__.update(trial.model.__dict__)
        trial.model=self.model
        self.__dict__.update(trial.__dict__)
        return result

    def _edit(self,index,action,drafts,template=None):
        from event_commands import schema
        i,j,first,limit,end,free=self.bounds(index)
        m=self.model
        links=self.links()
        order=list(range(len(m.commands)))
        rows=[(c,m.snapshot[c['offset']:c['offset']+c['size']],drafts.get(k))
              for k,c in enumerate(m.commands)]
        if action!='insert' and index==j:
            raise ValueError('This command is fixed because it ends a section or has linked data.')
        if action in ('insert','duplicate'):
            if action=='duplicate':
                row=rows[index]
                new_target=links.get(index)
                index+=1
            else:
                c,data,_=template
                new_target=template[2] if c['opcode'] in BRANCHES else None
                if schema(c) not in INLINE | NEW_ONLY | set(BRANCHES) or len(data)!=c['size'] or not data.startswith(prefix(c)):
                    raise ValueError('Invalid insert template.')
                row=(c,data,None)
            if len(row[1])>free:
                if 'custom' in m.entry:
                    raise ValueError('This custom event exceeds its 1,024 byte limit.')
                from event_storage import grow
                delta=len(row[1])-free
                grow(self,limit,delta)
                limit+=delta
                rows=[(c,m.snapshot[c['offset']:c['offset']+c['size']],drafts.get(k))
                      for k,c in enumerate(m.commands)]
            order.insert(index,-1)
            if new_target is not None:links[-1]=new_target
            rows.insert(index,row)
            j+=1
        elif action=='delete':
            if index in links.values():
                raise ValueError('Another command jumps here. Redirect that branch before deleting its destination.')
            order.pop(index)
            rows.pop(index)
            j-=1
        elif action in ('up','down'):
            dest=index+(-1 if action=='up' else 1)
            if not i<=dest<j:
                raise ValueError('Cannot move across a protected boundary.')
            order[index],order[dest]=order[dest],order[index]
            rows[index],rows[dest]=rows[dest],rows[index]
            index=dest
        else:
            raise ValueError('Unknown event edit.')
        raw=bytearray(m.snapshot)
        pos=first
        for k in range(i,j):
            c,data,values=rows[k]
            raw[pos:pos+len(data)]=data
            rows[k]=(dict(c,offset=pos),data,values)
            pos+=len(data)
        if end:
            raw[pos:limit+2]=b'\xff'*(limit+2-pos)
            c,data,values=rows[j]
            rows[j]=(dict(c,offset=pos),data,values)
        else:
            raw[pos:limit]=fill_gap(m.entry,pos,limit)
        m.commands=[row[0] for row in rows]
        positions={old:k for k,old in enumerate(order)}
        for old,target in links.items():
            if old not in positions:continue
            src,dst=positions[old],positions[target]
            if src>=dst and old<target:
                raise ValueError('Moving across this branch would create a backward jump.')
            point(raw,m.commands,m.profile['start'],src,dst)
        if links:self.check_layout(raw,m.commands)
        m.snapshot=bytes(raw)
        self.dirty=m.snapshot!=self.base.snapshot or m.commands!=self.base.commands
        self.waits=0
        previous=0
        for c in m.commands:
            if c['offset']>previous and raw[previous]==253 and any(limit==c['offset'] and not final and first<=previous
                                            for first,limit,_,_,final in self.parts):
                self.waits+=c['offset']-previous
            previous=c['offset']+c['size']
        updated={k:values if values is not None else tuple(map(str,m.values(k)))
                 for k,(c,_,values) in enumerate(rows) if c['editable']}
        return index,updated

    def write(self,updates):
        from event_commands import EventCommands,schema
        base=self.base
        if not self.dirty:
            return base.write(updates)
        base.write({})  # Check stale data before staging any ROM writes.
        rom=copy(base.rom)
        rom.data=bytearray(base.rom.data)
        start=base.profile['start']+rom.header
        if 'growth' in self.model.entry:
            from event_storage import allocate,store
            if self.model.profile['start']!=base.profile['start']:
                if allocate(rom,len(self.model.snapshot),len(self.model.entry['growth']))!=self.model.profile['start']:
                    raise ValueError('Event storage changed. Reload before saving.')
            store(rom,self.model.entry,self.model.snapshot)
        else:
            rom.data[start:start+len(base.snapshot)]=self.model.snapshot
        if 'custom' in self.model.entry:
            from custom_events import reseal
            reseal(rom)
        live=EventCommands(rom,base.index)
        positions={c['offset']:i for i,c in enumerate(live.commands)}
        mapped={}
        for k,values in updates.items():
            c=self.model.commands[k]
            target=positions.get(c['offset'])
            if target is None or schema(live.commands[target])!=schema(c):
                raise ValueError('Command layout changed. Reload the event.')
            mapped[target]=values
        details=live.write(mapped)
        EventCommands(rom,base.index)
        if rom.data==base.rom.data:
            raise ValueError('The padding restores the original bytes. Fill the gap with another command or reload to discard the draft.')
        base.rom.data[:]=rom.data
        return [f"Event ${base.entry['id']:03X} · PC ${base.profile['start']:06X} → ${self.model.profile['start']:06X} · {len(self.model.snapshot)} bytes"]+details
