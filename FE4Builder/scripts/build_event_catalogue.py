"""Expand verified event commands for every chapter. Requires a user-owned reference ROM and disassembly."""
import argparse,hashlib,json,re,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'src'))
from event_commands import FIELDS,schema,HIDE_UNIT_ADDRESS,CHECK_ITEM_ADDRESS,FALLBACK_WEAPON_ADDRESS,STAT_POSITION_ADDRESS,STORED_MUSIC_ADDRESS,ALIVE_RANGE_ADDRESS,APPEARANCE_CHARACTER_ADDRESSES,CH8_WARP_EFFECTS,WARP_OUT_ADDRESS,WARP_IN_ADDRESS,DAUGHTER_TALK_ADDRESS,TRAINING_CHECK_ADDRESS,BELHALLA_ADDRESS,FATHER_MATCH_ADDRESS,CANDIDATE_TALK_ADDRESS,STRENGTH_STAT_POSITION_ADDRESS,CH9_STAT_POSITION_ADDRESS,TRAINING_ROUND_ADDRESS,SCRIPTED_BATTLES
from portraits import pc_address

def definitions(path):
    result={}
    for name,body in re.findall(r'(\w+)\s+\.segment[^\n]*\n(.*?)\.endsegment',path.read_text(),re.S):
        lines=[line.split(';')[0].strip() for line in body.splitlines() if line.split(';')[0].strip()]
        if not lines or not re.fullmatch(r'\.byte \$[\dA-Fa-f]{2}',lines[0]):continue
        size=0
        for line in lines:
            m=re.fullmatch(r'\.(byte|char|word|sint|addr|long)\s+(.+)',line)
            if not m:break
            size+=dict(byte=1,char=1,word=2,sint=2,addr=2,long=3)[m[1]]
        else:result[int(lines[0][-2:],16)]=(name,size)
    return result

def command_tables(source):
    main=definitions(source/'SAFEGUARD/EVENTS/Main.h')
    conditions=definitions(source/'SAFEGUARD/EVENTS/Conditions.h')
    conditions[0x69]=('SET_TALK_TARGET_IF_UNMARRIED',5)
    # The macro emits only the opcode/group. Its native handler also consumes
    # a permanent flag byte and two character words appended by the caller.
    conditions[0x4f]=('DEPLOY_UNIT_GROUP_CHILD',7)
    return main,conditions

RENAMED={2:'GO_TO',3:'JUMP_IF_TRUE',4:'JUMP_IF_FALSE',8:'CHECK_CHAPTER_FLAG',0x3b:'MAP_TRANSITION'}

def mark_editable(command,rom,at):
    if command['opcode']==0x4d:
        command['editable']=False
        if command.get('condition')==0x5f:
            action=rom[at+6]
            if action==11 and command['size']==11:
                command.update(action=action,name='Set Scripted Action - Battle ($0B)',editable=True)
            elif action==6 and command['size']==9 and rom[at+7:at+9]==bytes.fromhex('ffff'):
                command.update(action=action,name='Set Scripted Action - Takeover Scene ($06)',editable=True)
    else:
        command['editable']=schema(command) in FIELDS

def read_command(rom,at,start,limit,main,conditions):
    if at<start or at>=limit:raise ValueError('Command is outside the verified script span.')
    offset=at-start;op=rom[at];child=None
    if rom[at:at+2] in (b'\xff\xff',b'\xfe\xfe'):
        opcode=65535 if op==255 else 65534
        return dict(offset=offset,opcode=opcode,size=2,name='END_EVENT' if opcode==65535 else 'EVENT_DUMMY',condition=None,editable=False)
    name,size=main[op]
    if op in (0x4a,0x4d):
        if at+2>limit:raise ValueError('Truncated event condition.')
        child=rom[at+1];child_name,child_size=conditions[child]
        if child==0x5f:
            if at+size+child_size>limit:raise ValueError('Truncated scripted action.')
            # Action 0B appends a bank-local scripted-battle pointer.
            if rom[at+6]==0x0b:child_size+=2
        if child in (0x2c,0x2d):child_size=rom.index(255,at+2,limit)-(at+1)+1
        size+=child_size;name+=' / '+child_name
    if at+size>limit:raise ValueError('Truncated command.')
    command=dict(offset=offset,opcode=op,size=size,name=RENAMED.get(op,name),condition=child,editable=False)
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb182d1:
        command['routine']='hide_unit'
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x91bd94:
        command.update(routine='stat_gains',name='Show Event Stat Gains')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x84de18:
        command.update(routine='clear_battle_data',name='Clear Battle Data')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1e8bd:
        command.update(routine='restore_player_phase_music',name='Restore Phase Music on Player Phase')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x91b08e:
        command.update(routine='active_unit_coordinates',name='Copy Active Unit Coordinates to Event Unit Slot 1')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little') in (0xb290a0,0x8fbb9e,0x8d8c57,0xb1dc43,0x9d8927):
        command.update(routine='warp_away_slot1',name='Warp Away Unit at Slot 1')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8e9b2a:
        command.update(routine='event_dance',name='Play Event Dance Animation')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x86c6a2:
        command.update(routine='fallback_weapon',name='Give Fallback Weapon if No Usable Weapon')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x908cb3:
        command.update(routine='check_item',name='Check Character Has Item')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2923c:
        command.update(routine='training_round2',name='Play Scripted Training Fight - Round 2')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29289:
        command.update(routine='training_round3',name='Play Scripted Training Fight - Round 3')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9dc73e:
        command.update(routine='arvis_attack',name='Play Scripted Battle - Arvis Attacks Sigurd')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb291ef:
        command.update(routine='training_round',name='Play Scripted Training Fight - Round 1')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9d91b9:
        command.update(routine='strength_stat_position',name='Show Event Stat Gains at Fixed Coordinates - Chapter 3 Strength Village')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1dd1a:
        command.update(routine='ch9_stat_position',name='Show Event Stat Gains at Fixed Coordinates - Chapter 9')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9d915b:
        command.update(routine='stat_position',name='Show Event Stat Gains at Fixed Coordinates')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little') in (0xb0cfde,0x8d8be5,0x8e99bc,0x9dc0fa,0xb1e583):
        command.update(routine='holy_weapon_shine',name='Play Holy Weapon Shine at Slot 1')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9dc421:
        command.update(routine='stored_music',name='Set Stored Phase Music')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9dc9f9:
        command.update(routine='alive_range',name='Check Any Unit Alive in Generation Range')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x81b1ed:
        command.update(routine='castle_seizure_notice',name='Show Pending Castle Seizure Notification')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little') in (0x8fbb91,0x8fbb99):
        pointer=int.from_bytes(rom[at+1:at+4],'little')
        command.update(routine='place_appearance' if pointer==0x8fbb91 else 'reveal_appearance',
                       name='Place Scripted Appearance' if pointer==0x8fbb91 else 'Reveal Scripted Appearance')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8fbad0:
        command.update(routine='ch8_warp_out',name='Play Cutscene Warp-Out at Coordinates')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8fbafc:
        command.update(routine='ch8_warp_in',name='Play Cutscene Warp-In at Coordinates')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1df12:
        command.update(routine='warp_out',name='Play Cutscene Warp-Out at Coordinates')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9d8930:
        command.update(routine='warp_in',name='Play Cutscene Warp-In Appearance')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8d88d8:
        command.update(routine='candidate_talk',name='Set Talk Target by Father - Candidate List')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb28f0f:
        command.update(routine='parent_talk',name='Set Talk Target by Father')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2932b:
        command.update(routine='training_check',name='Check Two Units Ready for Training')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x81b223:
        command.update(routine='item_obtained_popup',name='Show Pending Item Obtained Popup')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1dc3e:
        command.update(routine='reveal_arion_scene_appearance',name='Reveal Scripted Appearance')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1dc36:
        command.update(routine='place_arion_scene_appearance',name='Place Scripted Appearance')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1dc2a:
        command.update(routine='prepare_arion_appearance',name='Prepare Scripted Appearance beside Event Slot 1')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8fbb85:
        command.update(routine='prepare_slot1_appearance',name='Prepare Scripted Appearance beside Event Slot 1')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2968a:
        command.update(routine='epilogue_isaach_exit',name='Send Isaach’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb296bf:
        command.update(routine='epilogue_new_thracia_exit',name='Send New Thracia’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb296f4:
        command.update(routine='epilogue_agustria_exit',name='Send Agustria’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29712:
        command.update(routine='epilogue_verdane_entrance',name='Bring Verdane’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29729:
        command.update(routine='epilogue_verdane_exit',name='Send Verdane’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29747:
        command.update(routine='epilogue_yngvi_entrance',name='Bring Yngvi’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2975e:
        command.update(routine='epilogue_yngvi_exit',name='Send Yngvi’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2977c:
        command.update(routine='epilogue_friege_entrance',name='Bring Friege’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29793:
        command.update(routine='epilogue_friege_exit',name='Send Friege’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb297b1:
        command.update(routine='epilogue_dozel_entrance',name='Bring Dozel’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb297c8:
        command.update(routine='epilogue_dozel_exit',name='Send Dozel’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb297e6:
        command.update(routine='epilogue_edda_entrance',name='Bring Edda’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb297fd:
        command.update(routine='epilogue_edda_exit',name='Send Edda’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2981b:
        command.update(routine='epilogue_velthomer_entrance',name='Bring Velthomer’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29832:
        command.update(routine='epilogue_velthomer_exit',name='Send Velthomer’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29850:
        command.update(routine='epilogue_chalphy_entrance',name='Bring Chalphy’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29867:
        command.update(routine='epilogue_chalphy_exit',name='Send Chalphy’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29885:
        command.update(routine='epilogue_silesse_entrance',name='Bring Silesse’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb2989c:
        command.update(routine='epilogue_silesse_exit',name='Send Silesse’s Epilogue Group out of Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8294cf:
        command.update(routine='belhalla_epilogue',name='Play Battle of Belhalla Epilogue')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1e7a1:
        command.update(routine='world_map_epilogue',name='Start World Map Epilogue')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb296dd:
        command.update(routine='epilogue_agustria_entrance',name='Bring Agustria’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb296a8:
        command.update(routine='epilogue_new_thracia_entrance',name='Bring New Thracia’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29673:
        command.update(routine='epilogue_isaach_entrance',name='Bring Isaach’s Epilogue Group into Belhalla')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb294c0:
        command.update(routine='epilogue_castle_group',name='Move Seliph’s Epilogue Group into Castle')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb29396:
        command.update(routine='setup_epilogue',name='Set Up Epilogue')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb298ff:
        command.update(routine='refresh_all_units',name='Refresh All Units - Clear Acted and Sleep Flags')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1e8af:
        command.update(routine='julius_death_effect',name='Start Julius’s Death Effect')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0xb1e8b8:
        command.update(routine='faction_death_fade_wait',name='Wait for Faction Death Fade')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x81b259:
        command.update(routine='inventory_overflow',name='Open Supply Menu for Pending Inventory Overflow')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x9dc735:
        command.update(routine='belhalla_meteors',name='Play Belhalla Mage Attack Sequence')
    if op==0x45 and int.from_bytes(rom[at+1:at+4],'little')==0x8fbf19:
        command.update(routine='father_match',name='Set Talk Target if Father Matches')
    if op in RENAMED:command['legacy_name']=name
    mark_editable(command,rom,at)
    return command

def decode_commands(rom,event,main,conditions):
    start=event['start'];limit=start+event['length'];nodes={};occupied={};pending=[start]
    while pending:
        at=pending.pop()
        while start<=at<limit:
            if at in nodes:break
            if at in occupied:raise ValueError('Branch points inside a command.')
            c=read_command(rom,at,start,limit,main,conditions);size=c['size'];op=c['opcode']
            if any(pos in occupied for pos in range(at,at+size)):raise ValueError('Overlapping commands.')
            nodes[at]=c
            for pos in range(at,at+size):occupied[pos]=at
            if op in (65535,65534):break
            if op in (2,3,4,5,6):
                word=int.from_bytes(rom[at+1:at+3],'little',signed=op in (5,6))
                target=at+word if op in (5,6) else (start&~65535)|word
                if not start<=target<limit:raise ValueError('Branch leaves this verified script span.')
                pending.append(target)
                if op==2:break
            at+=size
        else:raise ValueError('No terminator before end of verified span.')
    result=sorted(nodes.values(),key=lambda c:c['offset'])
    if not any(c['opcode'] in (65535,65534) for c in result):raise ValueError('No reachable event terminator.')
    return result

def cached_commands_match(rom,event,cached,main,conditions):
    if not cached['commands']:return False
    start=event['start'];limit=start+event['length']
    try:
        for c in cached['commands']:
            decoded=read_command(rom,start+c['offset'],start,limit,main,conditions)
            if any(decoded.get(key)!=c.get(key) for key in ('opcode','condition','size')):return False
    except (KeyError,ValueError,IndexError):return False
    return True

def build(rom,source):
    existing=json.loads((B/'data/event_commands.json').read_text(encoding='utf-8'))
    events=json.loads((B/'data/events.json').read_text(encoding='utf-8'))
    if len(rom)!=0x800000:raise ValueError('Catalogue generation requires the 8 MiB reference ROM.')
    for event in events['events']:
        raw=rom[event['start']:event['start']+event['length']]
        if hashlib.sha256(raw).hexdigest()!=event['hash']:raise ValueError('Reference ROM mismatch at '+event['label'])
    companions=[]
    for filename in ('event_commands','conversations','objectives'):
        companions+=json.loads((B/f'data/{filename}.json').read_text(encoding='utf-8'))['profiles']
    main,conditions=command_tables(source)
    old={e['id']:e for e in existing['entries']};entries=[];skipped=[]
    for event in events['events']:
        cached=old.get(event['id'])
        if cached is not None and cached_commands_match(rom,event,cached,main,conditions):
            for command in cached['commands']:
                if command['opcode']==0x45:
                    at=event['start']+command['offset']
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb182d1:command['routine']='hide_unit'
                    if int.from_bytes(rom[at+1:at+4],'little')==0x91bd94:
                        command.update(routine='stat_gains',name='Show Event Stat Gains')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x84de18:
                        command.update(routine='clear_battle_data',name='Clear Battle Data')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1e8bd:
                        command.update(routine='restore_player_phase_music',name='Restore Phase Music on Player Phase')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x91b08e:
                        command.update(routine='active_unit_coordinates',name='Copy Active Unit Coordinates to Event Unit Slot 1')
                    if int.from_bytes(rom[at+1:at+4],'little') in (0xb290a0,0x8fbb9e,0x8d8c57,0xb1dc43,0x9d8927):
                        command.update(routine='warp_away_slot1',name='Warp Away Unit at Slot 1')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8e9b2a:
                        command.update(routine='event_dance',name='Play Event Dance Animation')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x86c6a2:
                        command.update(routine='fallback_weapon',name='Give Fallback Weapon if No Usable Weapon')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x908cb3:
                        command.update(routine='check_item',name='Check Character Has Item')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2923c:
                        command.update(routine='training_round2',name='Play Scripted Training Fight - Round 2')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29289:
                        command.update(routine='training_round3',name='Play Scripted Training Fight - Round 3')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9dc73e:
                        command.update(routine='arvis_attack',name='Play Scripted Battle - Arvis Attacks Sigurd')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb291ef:
                        command.update(routine='training_round',name='Play Scripted Training Fight - Round 1')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9d91b9:
                        command.update(routine='strength_stat_position',name='Show Event Stat Gains at Fixed Coordinates - Chapter 3 Strength Village')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1dd1a:
                        command.update(routine='ch9_stat_position',name='Show Event Stat Gains at Fixed Coordinates - Chapter 9')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9d915b:
                        command.update(routine='stat_position',name='Show Event Stat Gains at Fixed Coordinates')
                    if int.from_bytes(rom[at+1:at+4],'little') in (0xb0cfde,0x8d8be5,0x8e99bc,0x9dc0fa,0xb1e583):
                        command.update(routine='holy_weapon_shine',name='Play Holy Weapon Shine at Slot 1')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9dc421:
                        command.update(routine='stored_music',name='Set Stored Phase Music')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9dc9f9:
                        command.update(routine='alive_range',name='Check Any Unit Alive in Generation Range')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x81b1ed:
                        command.update(routine='castle_seizure_notice',name='Show Pending Castle Seizure Notification')
                    pointer=int.from_bytes(rom[at+1:at+4],'little')
                    if pointer in (0x8fbb91,0x8fbb99):
                        command.update(routine='place_appearance' if pointer==0x8fbb91 else 'reveal_appearance',
                                       name='Place Scripted Appearance' if pointer==0x8fbb91 else 'Reveal Scripted Appearance')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8fbad0:
                        command.update(routine='ch8_warp_out',name='Play Cutscene Warp-Out at Coordinates')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8fbafc:
                        command.update(routine='ch8_warp_in',name='Play Cutscene Warp-In at Coordinates')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1df12:
                        command.update(routine='warp_out',name='Play Cutscene Warp-Out at Coordinates')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9d8930:
                        command.update(routine='warp_in',name='Play Cutscene Warp-In Appearance')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8d88d8:
                        command.update(routine='candidate_talk',name='Set Talk Target by Father - Candidate List')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb28f0f:
                        command.update(routine='parent_talk',name='Set Talk Target by Father')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2932b:
                        command.update(routine='training_check',name='Check Two Units Ready for Training')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x81b223:
                        command.update(routine='item_obtained_popup',name='Show Pending Item Obtained Popup')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1dc3e:
                        command.update(routine='reveal_arion_scene_appearance',name='Reveal Scripted Appearance')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1dc36:
                        command.update(routine='place_arion_scene_appearance',name='Place Scripted Appearance')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1dc2a:
                        command.update(routine='prepare_arion_appearance',name='Prepare Scripted Appearance beside Event Slot 1')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8fbb85:
                        command.update(routine='prepare_slot1_appearance',name='Prepare Scripted Appearance beside Event Slot 1')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2968a:
                        command.update(routine='epilogue_isaach_exit',name='Send Isaach’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb296bf:
                        command.update(routine='epilogue_new_thracia_exit',name='Send New Thracia’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb296f4:
                        command.update(routine='epilogue_agustria_exit',name='Send Agustria’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29712:
                        command.update(routine='epilogue_verdane_entrance',name='Bring Verdane’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29729:
                        command.update(routine='epilogue_verdane_exit',name='Send Verdane’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29747:
                        command.update(routine='epilogue_yngvi_entrance',name='Bring Yngvi’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2975e:
                        command.update(routine='epilogue_yngvi_exit',name='Send Yngvi’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2977c:
                        command.update(routine='epilogue_friege_entrance',name='Bring Friege’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29793:
                        command.update(routine='epilogue_friege_exit',name='Send Friege’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb297b1:
                        command.update(routine='epilogue_dozel_entrance',name='Bring Dozel’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb297c8:
                        command.update(routine='epilogue_dozel_exit',name='Send Dozel’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb297e6:
                        command.update(routine='epilogue_edda_entrance',name='Bring Edda’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb297fd:
                        command.update(routine='epilogue_edda_exit',name='Send Edda’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2981b:
                        command.update(routine='epilogue_velthomer_entrance',name='Bring Velthomer’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29832:
                        command.update(routine='epilogue_velthomer_exit',name='Send Velthomer’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29850:
                        command.update(routine='epilogue_chalphy_entrance',name='Bring Chalphy’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29867:
                        command.update(routine='epilogue_chalphy_exit',name='Send Chalphy’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29885:
                        command.update(routine='epilogue_silesse_entrance',name='Bring Silesse’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb2989c:
                        command.update(routine='epilogue_silesse_exit',name='Send Silesse’s Epilogue Group out of Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8294cf:
                        command.update(routine='belhalla_epilogue',name='Play Battle of Belhalla Epilogue')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1e7a1:
                        command.update(routine='world_map_epilogue',name='Start World Map Epilogue')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb296dd:
                        command.update(routine='epilogue_agustria_entrance',name='Bring Agustria’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb296a8:
                        command.update(routine='epilogue_new_thracia_entrance',name='Bring New Thracia’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29673:
                        command.update(routine='epilogue_isaach_entrance',name='Bring Isaach’s Epilogue Group into Belhalla')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb294c0:
                        command.update(routine='epilogue_castle_group',name='Move Seliph’s Epilogue Group into Castle')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb29396:
                        command.update(routine='setup_epilogue',name='Set Up Epilogue')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb298ff:
                        command.update(routine='refresh_all_units',name='Refresh All Units - Clear Acted and Sleep Flags')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1e8af:
                        command.update(routine='julius_death_effect',name='Start Julius’s Death Effect')
                    if int.from_bytes(rom[at+1:at+4],'little')==0xb1e8b8:
                        command.update(routine='faction_death_fade_wait',name='Wait for Faction Death Fade')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x81b259:
                        command.update(routine='inventory_overflow',name='Open Supply Menu for Pending Inventory Overflow')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x9dc735:
                        command.update(routine='belhalla_meteors',name='Play Belhalla Mage Attack Sequence')
                    if int.from_bytes(rom[at+1:at+4],'little')==0x8fbf19:
                        command.update(routine='father_match',name='Set Talk Target if Father Matches')
                mark_editable(command,rom,event['start']+command['offset'])
            row=cached;row['source']=event['source'];entries.append(row);continue
        start=event['start']
        try:
            commands=decode_commands(rom,event,main,conditions)
            row=dict(id=event['id'],chapter=event['chapter'],label=event['label'],commands=commands,source=event['source'],profile=dict(start=start,length=event['length'],masks=[]))
        except (KeyError,ValueError,IndexError) as error:
            reason=f'Unknown command or condition ${error.args[0]:02X}.' if isinstance(error,KeyError) else str(error)
            skipped.append(dict(id=event['id'],label=event['label'],reason=reason))
            row=dict(id=event['id'],chapter=event['chapter'],label=event['label'],commands=[],source=event['source'],unsupported=reason,profile=dict(start=start,length=event['length'],masks=[]))
        entries.append(row)
    # Preserve Prologue entry indices for existing callers; append the other scripts.
    refreshed={e['id']:e for e in entries}
    entries=[refreshed[e['id']] for e in existing['entries'] if e['id'] in refreshed]+[e for e in entries if e['id'] not in old]
    from scripted_battle import BATTLE_MASKS
    absolute=set(BATTLE_MASKS)
    for p in companions:
        absolute.update((p['start']+at,n) for at,n in p['masks'])
    for e in entries:
        start=e['profile']['start']
        for c in e['commands']:
            if schema(c)=='asm_appearance':
                absolute.update((address,2) for address in APPEARANCE_CHARACTER_ADDRESSES)
            elif c['editable']:
                absolute.update(((FATHER_MATCH_ADDRESS if schema(c)=='asm_father_match' else BELHALLA_ADDRESS if schema(c)=='asm_belhalla_meteors' else TRAINING_CHECK_ADDRESS if schema(c)=='asm_training_check' else CANDIDATE_TALK_ADDRESS if schema(c)=='asm_candidate_talk' else DAUGHTER_TALK_ADDRESS if schema(c)=='asm_parent_talk' else CH8_WARP_EFFECTS[schema(c)][0] if schema(c) in CH8_WARP_EFFECTS else WARP_OUT_ADDRESS if schema(c)=='asm_warp_out' else WARP_IN_ADDRESS if schema(c)=='asm_warp_in' else ALIVE_RANGE_ADDRESS if schema(c)=='asm_alive_range' else STORED_MUSIC_ADDRESS if schema(c)=='asm_stored_music' else SCRIPTED_BATTLES[schema(c)][0] if schema(c) in SCRIPTED_BATTLES else STRENGTH_STAT_POSITION_ADDRESS if schema(c)=='asm_strength_stat_position' else CH9_STAT_POSITION_ADDRESS if schema(c)=='asm_ch9_stat_position' else STAT_POSITION_ADDRESS if schema(c)=='asm_stat_position' else FALLBACK_WEAPON_ADDRESS if schema(c)=='asm_fallback_weapon' else CHECK_ITEM_ADDRESS if schema(c)=='asm_check_item' else HIDE_UNIT_ADDRESS if schema(c)=='asm_hide_unit' else start+c['offset'])+offset,size) for _,offset,size,_,_ in FIELDS[schema(c)])
            if c['opcode'] in (0x27,0x3f):absolute.add((start+c['offset']+(7 if c['opcode']==0x27 else 1),3))
    base={(p['start'],p['length']):p for p in companions}
    profiles=[]
    for e in entries:
        start=e['profile']['start'];length=e['profile']['length'];end=start+length
        profile=dict(base.get((start,length),{}),start=start,length=length)
        masks=sorted({(max(at,start)-start,min(at+n,end)-max(at,start)) for at,n in absolute if at<end and at+n>start})
        profile['masks']=masks;raw=bytearray(rom[start:end])
        for at,n in masks:raw[at:at+n]=bytes(n)
        profile['hash']=hashlib.sha256(raw).hexdigest();e['profile']=profile;profiles.append(profile)
    faction_table=source/'TABLES/CHAPTER/FactionGroupPointers.csv'
    if faction_table.is_file():
        existing['faction_groups']=[row.split(',',1)[0] for row in faction_table.read_text().splitlines() if row.startswith('FG_')]
    existing.update(version=2,entries=entries,profiles=profiles,skipped=skipped)
    (B/'data/event_commands.json').write_text(json.dumps(existing,indent=2)+'\n',encoding='utf-8')
    print(len(entries),'scripts;',sum(bool(e['commands']) for e in entries),'decoded;',sum(c['editable'] for e in entries for c in e['commands']),'editable commands;',len(skipped),'read-only layouts')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('rom',type=Path);parser.add_argument('source',type=Path);args=parser.parse_args()
    rom=args.rom.read_bytes()
    if len(rom)%0x8000==512:rom=rom[512:]
    build(rom,args.source)
