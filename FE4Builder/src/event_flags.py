"""Flag labels belong to an individual ROM path. Usage is read from saved scripts."""
from collections import defaultdict
from functools import lru_cache
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from rom import DATA_DIR
from events import CHAPTERS

GLOBAL=12
SCOPES=CHAPTERS+['Permanent flags']
ACTIONS={8:'Check',75:'Set',76:'Clear',7:'Check','set_permanent_flag':'Set','deploy_group_child':'Check'}


@lru_cache(None)
def symbols():
    return json.loads((DATA_DIR/'flag_symbols.json').read_text('utf8'))


def words(symbol):
    name=symbol.split('_',1)[-1]
    if 'EndAlive_' in symbol:name+=' Alive'
    return re.sub(r'(?<=[a-z0-9])(?=[A-Z])',' ',name).replace('_',' ')


def path_for(rom):
    return Path(str(rom.path)+'.flags.json')


def labels(rom):
    if not hasattr(rom,'_flag_labels'):
        try:
            data=json.loads(path_for(rom).read_text('utf8'))
            if not isinstance(data,dict) or not all(isinstance(v,str) for v in data.values()):
                raise ValueError('Expected a JSON object containing flag names.')
        except FileNotFoundError:data={}
        except (ValueError,OSError) as error:
            rom.flag_error=str(error)
            data={}
        rom._flag_labels=data
    return rom._flag_labels


def rename(rom,scope,flag,name):
    data=labels(rom).copy()
    if getattr(rom,'flag_error',None):raise ValueError(rom.flag_error)
    key=f'{scope}:{flag}'
    name=name.strip()
    if len(name)>64 or (name and not name.isprintable()):
        raise ValueError('Use up to 64 printable characters.')
    if name:data[key]=name
    else:data.pop(key,None)
    target=path_for(rom)
    try:current=json.loads(target.read_text('utf8'))
    except FileNotFoundError:current={}
    if current!=labels(rom):raise ValueError('Names changed on disk. Reopen the ROM before saving.')
    with NamedTemporaryFile('w',encoding='utf8',dir=target.parent,delete=False) as temp:
        json.dump(data,temp,ensure_ascii=False,indent=2,sort_keys=True)
    try:os.replace(temp.name,target)
    finally:Path(temp.name).unlink(missing_ok=True)
    rom._flag_labels=data


def options(rom,scope,defaults):
    names=labels(rom)
    return {i:names.get(f'{scope}:{i}',name) for i,name in defaults.items()}


def scan(rom):
    from event_commands import catalogue,schema
    from event_structure import decode
    from event_layouts import checked
    from event_storage import TABLE,read
    from portraits import pc_address
    from custom_events import extras
    from conversations import catalogue as talks
    from events import catalogue as references
    uses=defaultdict(list)
    skipped=[]
    try:custom=extras(rom)
    except ValueError:
        custom=[]
        skipped.append('Custom events')
    for e in catalogue()['entries']+custom:
        eid=e['id']
        title=f"${eid:03X}  {e['label']}"
        p=e['profile']
        try:
            if 'custom' in e:
                r=e['settings']
                key=e['chapter']
                at=rom.header+p['start']
                raw=bytes(rom.data[at:at+p['length']])
                suffix='' if r['enabled'] and raw[:2]!=b'\xff\xff' else ' (inactive)'
                uses[key,r['flag']].append(('Check + set',title+' · completion'+suffix,eid,None))
                if 'pending' in r:
                    uses[key,r['pending']].append(('Pending',title+' · '+e['source']+suffix,eid,None))
                if r['mode'] in (2,3):
                    uses[key,r['value']].append(('Check',title+(' · ON' if r['mode']==2 else ' · OFF')+suffix,eid,None))
            else:
                at=TABLE+rom.header+eid*3
                start=pc_address(int.from_bytes(rom.data[at:at+3],'little'))
                if start==p['start']:raw=checked(rom,p)
                else:e,raw=read(rom,e,start)
            for n,c in enumerate(decode(e,raw)):
                kind=schema(c)
                if kind not in ACTIONS:continue
                at=c['offset']
                if kind in (8,75,76):key=(raw[at+1],raw[at+2])
                else:key=(GLOBAL,raw[at+{7:1,'set_permanent_flag':2,'deploy_group_child':3}[kind]])
                uses[key].append((ACTIONS[kind],f'{title} · command {n+1}',eid,n))
        except ValueError:skipped.append(title)
    for e in talks()['entries']:
        for i,_ in enumerate(e.get('original_flags',())):
            at=rom.header+e['checks'][i]+1
            if at>=len(rom.data):continue
            eid=e['events'][i] if i<len(e['events']) else e['events'][0]
            uses[e['chapter'],rom.data[at]].append(('Talk gate',f'Conversation → ${eid:03X} · PC ${at-rom.header:06X}',eid,None))
    permanent={re.sub('[^a-z0-9]','',name.lower()):int(i)
               for i,name in catalogue()['permanent_flags'].items()}
    for e in references()['chapters']:
        chapter=e['chapter']
        for line in e['source'].splitlines():
            for symbol in re.findall(r'\bPermanentFlag(\w+)',line):
                flag=permanent.get(symbol.lower())
                if flag is not None:
                    uses[GLOBAL,flag].append(('Reference',' '.join(line.split()),None,None))
            for symbol in set(re.findall(r'\bFlag\w+',line)):
                flag=symbols()[chapter].get(symbol)
                if flag is not None:
                    uses[chapter,flag].append(('Reference',' '.join(line.split()),None,None))
    return uses,skipped


def suggested(rom,chapter,uses):
    return next((i for i in range(79,max(symbols()[chapter].values()),-1)
                 if not uses.get((chapter,i)) and f'{chapter}:{i}' not in labels(rom)),None)
