"""Fixed-length chapter event operand editing with shared layout and stale-draft guards."""
import json
from functools import lru_cache
from rom import DATA_DIR
from portraits import pc_address
from event_layouts import checked

# (Label, operand offset, bytes, minimum, maximum)
BACKGROUNDS={0:'Fountain',1:'Gate',2:'Alley',3:'Throne',4:'Hallway',5:'Cloister'}
CASTLE_NAME_COLORS = {0: 'Blue', 1: 'Red', 2: 'Green', 3: 'Yellow'}
# Text entry addresses referenced by Castle Name commands in the reference ROM.
CASTLE_NAMES = {
    0x504A00: 'Yngvi', 0x504A10: 'Chalphy', 0x504A20: 'Nordion',
    0x504A30: 'Evans', 0x504A40: 'Genoa', 0x504A50: 'Marpha',
    0x504A60: 'Verdane', 0x504A70: 'Agusti', 0x504A80: 'Heirhein',
    0x504A90: 'Infini', 0x504AA0: 'Mackily', 0x504AB0: 'Madino',
    0x504AC0: 'Sylvale', 0x504AD0: 'Orgahil', 0x504AE0: 'Sailane',
    0x504AF0: 'Tofa', 0x504B00: 'Zaxon', 0x504B10: 'Silesse',
    0x504B20: 'Velthomer', 0x504B30: 'Friege', 0x504B40: 'Belhalla',
    0x504B50: 'Dozel', 0x504B60: 'Edda', 0x504B70: 'Leonster', 0x504B80: 'Connacht',
    0x504B90: 'Munster', 0x504BA0: 'Melgen', 0x504BB0: 'Ulster',
    0x504BC0: 'Lubeck', 0x504BD0: 'Tirnanog', 0x504BE0: 'Ganeishire',
    0x504BF0: 'Ribaut', 0x504C00: 'Phinora', 0x504C10: 'Aed',
    0x504C20: 'Dahna', 0x504C30: 'Miletos', 0x504C40: 'Peruluke',
    0x504C50: 'Chronos', 0x504C60: 'Rados', 0x504C70: 'Meath',
    0x504C80: 'Kapathogia', 0x504C90: 'Luthecia', 0x504CA0: 'Thracia',
    0x504CB0: 'Grutia',
}

FIELDS={'remove_chapter_struct':[('Chapter',2,1,0,11)],'set_unit_castle':[('Character',2,2,1,696),('Castle',4,1,0,255)],0x3f:[('Initial scroll speed',4,1,1,255)],'remove_unit':[('Character',2,2,1,696)],0x22:[('Character',1,2,1,696),('Start X',3,1,0,63),('Start Y',4,1,0,63),('Destination X',5,1,0,63),('Destination Y',6,1,0,63),('Movement speed',7,1,1,5),('Coordinate source',7,1,0,2),('Sprite color',8,1,2,8),('Disappear offscreen',7,1,0,1)],0x08:[('Chapter',1,1,0,11),('Event flag',2,1,0,79)],'give_item':[('Recipient',2,2,1,65535),('Player item slot',4,1,1,254)],0x3b:[('Fade interval',1,1,1,63),('Transition mode',1,1,0,2)],'set_permanent_flag':[('Permanent flag',2,1,0,255)],'undeploy_unit':[('Character',2,2,1,696)],'deploy_group':[('Unit group',2,1,0,57)],0x4b:[('Chapter',1,1,0,11),('Event flag',2,1,0,79)],0x4c:[('Chapter',1,1,0,11),('Event flag',2,1,0,79)],0x27:[('Character',1,2,1,696),('Start X',3,1,0,63),('Start Y',4,1,0,63),('Movement speed',5,1,1,5),('Sprite color',6,1,2,8),('Disappear offscreen',5,1,0,1)],0x14:[('Dialogue scene',1,3,0,0xffffff),('Background',4,1,0,5),('Fade timing',6,1,1,255)],0x0c:[('Dialogue scene',1,3,0,0xffffff)],0x0e:[('Music track',1,1,0,255)],0x11:[('Byte sound effect',1,1,0,255)],0x12:[('Word sound command',1,2,0,65535)],0x34:[('Pause ticks',1,2,1,65535)],0x3a:[('Camera X',1,1,0,63),('Camera Y',2,1,0,63)],
        0x0d:[('Name text',1,3,0,0xffffff),('Box color',4,1,0,3),('Display duration (frames)',5,1,1,255)],
        0x17:[('Tile X',1,1,0,63),('Tile Y',2,1,0,63)],
        0x44:[('Faction slot',1,1,0,6),('AI setting',2,1,0,255),('Character',3,2,1,65535)],
        0x07:[('Permanent flag',1,1,0,255)],
        0x28:[('Unit group',1,1,0,57),('Entry in group',2,2,1,65535)],
        0x41:[('Scroll speed',1,1,1,255)],
        0x43:[('Tile X',1,1,0,63),('Tile Y',2,1,0,63),('Event slot',3,1,0,1)],
        0x23:[('Unit group',1,1,0,57),('Entry in group',2,2,1,65535),('Start X',4,1,0,63),('Start Y',5,1,0,63),('Movement speed',6,1,0,7)],
        0x24:[('Character',1,2,1,696),('Faction slot',3,1,0,6),('Start X',4,1,0,63),('Start Y',5,1,0,63),('Destination X',6,1,0,63),('Destination Y',7,1,0,63),('Movement speed',8,1,0,7),('Sprite color',9,1,2,6),('Group leader',10,1,0,1),('AI setting',10,1,0,15)],
        0x42:[('Character',1,2,1,696),('Slot',3,1,0,1)],
        0x40:[('Camera X',1,1,0,63),('Camera Y',2,1,0,63),('Scroll speed',3,1,1,255)],
        0x46:[('Fade timing',1,1,1,255)],0x47:[('Fade timing',1,1,1,255)],
        'talk_target':[('Initiator',2,1,1,255),('Target',3,1,0,255)],
        'character_sprite':[('Prepare map sprite for',2,2,1,696)]}
# Follow shares the coordinate operands, without the Disappear offscreen control.
FIELDS[0x25] = FIELDS[0x22][:-1]
FIELDS['change_unit_faction'] = [('Character',2,2,1,65535),('Destination faction slot',4,1,0,6)]
FIELDS['subtract_unit_money'] = [('Recipient',2,2,1,65535),('Gold amount',4,2,0,65535)]
ITEM_GRANT_COMMANDS = ('give_item','give_item_equip','give_item_forced')
FIELDS['give_item_equip'] = FIELDS['give_item']
FIELDS['give_item_forced'] = FIELDS['give_item']
FIELDS['modify_love_points'] = [('Female character',2,2,1,696),('Male character',4,2,1,65535),
                                ('Love point change',6,1,-128,127)]
FIELDS['send_inventory_supply'] = [('Character',2,2,1,65535)]
FIELDS['add_unit_money'] = [('Recipient',2,2,1,65535),('Gold amount',4,2,0,65535)]

FIELDS['register_group_sprites'] = [('Unit group',2,1,0,57)]
FIELDS['add_unit_stat'] = [('Recipient',2,1,1,255),('Stat',3,1,0,7),('Points to add',4,1,0,80)]
UNIT_STATS = dict(enumerate(('HP','Strength','Magic','Skill','Speed','Defense','Resistance','Luck')))

def stat_recipients(rom):
    return {**{key:name for key,name in undeploy_options(rom).items() if key<255},
            255:'Event Unit Slot 1'}

FIELDS['set_unit_position'] = [('Character',2,2,1,696),('Castle or map position',4,1,0,255),
                               ('Map X',5,1,0,63),('Map Y',6,1,0,63)]
FIELDS['replace_unit'] = [('Original character',2,2,1,696),('Replacement character',4,2,1,696)]

FIELDS['location_takeover'] = [('New owner faction slot',2,1,0,6),('Location',3,1,0,255)]
FIELDS['talk_unmarried'] = [('Primary initiator',2,1,1,255),('Primary target',3,1,1,255),
                            ('Fallback initiator',4,1,1,255),('Fallback target',5,1,1,255)]

FIELDS['child_talk_target'] = FIELDS['talk_unmarried']
FIELDS['open_village'] = [('Village',2,1,0,255)]

def village_options(rom,chapter):
    from villages import entries,VillageLocation
    options={}
    for index,entry in enumerate(entries()):
        if entry['chapter']==chapter and entry.get('location'):
            location=VillageLocation(rom,index)
            options[location.location['id']]=entry['label']
    return options

def unmarried_options(rom,index):
    names=talk_options(rom,0)
    if index>=2:names={**names,255:'None (no fallback)'}
    return names

FACTION_AI_COMMANDS = ('delete_faction_ai','revive_faction_ai')
for command in FACTION_AI_COMMANDS:
    FIELDS[command] = [('Faction slot',2,1,0,6),('AI setting',3,1,0,255)]

FIELDS['remove_area_restriction'] = [('Restriction index',2,1,1,6)]

FACTION_HOSTILITY = {1:'Enemies',2:'Allies',3:'Neutral'}
FIELDS['set_faction_hostility'] = [('Relationship',2,1,1,3),('Faction slot A',4,1,0,6),('Faction slot B',3,1,0,6)]
FIELDS['deploy_group_child'] = [('Unit group',2,1,0,57),('Permanent flag',3,1,0,255),
                                ('Original character',4,2,1,696),('Replacement character',6,2,1,696)]

FACTION_GROUP_COMMANDS = ('load_faction_group','set_faction_group')
for command in FACTION_GROUP_COMMANDS:
    FIELDS[command] = [('Faction slot',2,1,0,6),('Faction group',3,1,0,255)]

def faction_groups():
    return dict(enumerate(catalogue()['faction_groups']))

HIDE_UNIT_ADDRESS = 0x3182d1
HIDE_UNIT_SIGNATURE = bytes.fromhex('a9000022b48484226b9684aa22bccb846b')
FIELDS['asm_hide_unit'] = [('Character to hide',1,2,1,696)]

WARP_IN_COLORS = {0:'Blue (player)',1:'Red (enemy)',2:'Green (neutral)',3:'Yellow (other)'}

BELHALLA_ADDRESS = 0x1ef60f
BELHALLA_SIZE = 0x6f1
BELHALLA_HASH = '4e712a7a6253d1be227ecbf64f5765f7620306a261040058ef3baebecac36683'
BELHALLA_TILE_TABLES = ((0x1efb07,9),(0x1efb1b,6),(0x1efb29,6),(0x1efb37,6),(0x1efb45,7))
FIELDS['asm_belhalla_meteors'] = []
for caster in range(5):
    FIELDS['asm_belhalla_meteors'].extend([
        (f'Caster {caster+1} X',0x1ef811-BELHALLA_ADDRESS+caster*2,1,0,63),
        (f'Caster {caster+1} Y',0x1ef812-BELHALLA_ADDRESS+caster*2,1,0,63),
        (f'Caster {caster+1} direction',0x1ef81d-BELHALLA_ADDRESS+caster,1,0,4)])
for wave,(address,count) in enumerate(BELHALLA_TILE_TABLES,1):
    FIELDS['asm_belhalla_meteors'].extend([
        (f'Wave {wave} centre X',0x1ef765-BELHALLA_ADDRESS+(wave-1)*2,1,0,63),
        (f'Wave {wave} centre Y',0x1ef766-BELHALLA_ADDRESS+(wave-1)*2,1,0,63)])
    for tile in range(count):
        FIELDS['asm_belhalla_meteors'].extend([
            (f'Wave {wave} tile {tile+1} X',address-BELHALLA_ADDRESS+tile*2,1,0,63),
            (f'Wave {wave} tile {tile+1} Y',address-BELHALLA_ADDRESS+tile*2+1,1,0,63)])
BELHALLA_DIRECTIONS = {0:'Direction code 0',4:'Direction code 4'}

def belhalla_snapshot(rom):
    import hashlib
    wrapper=bytes(rom.data[0x1dc735+rom.header:0x1dc73e+rom.header])
    if wrapper!=bytes.fromhex('220ff69e227894826b'):
        raise ValueError('Belhalla sequence wrapper differs from the verified code.')
    raw=bytes(rom.data[BELHALLA_ADDRESS+rom.header:BELHALLA_ADDRESS+rom.header+BELHALLA_SIZE])
    masked=bytearray(raw)
    for _,offset,size,_,_ in FIELDS['asm_belhalla_meteors']:
        masked[offset:offset+size]=bytes(size)
    if hashlib.sha256(masked).hexdigest()!=BELHALLA_HASH:
        raise ValueError('Belhalla sequence code, table pointers or terminators changed.')
    return wrapper,raw

FATHER_MATCH_ADDRESS = 0xfbf19
FATHER_MATCH_SIGNATURE = bytes.fromhex('af6f050048da5aa9350022b48484b010223da484c90800d007a9190022f79e847afa688f6f05006b')
FIELDS['asm_father_match'] = [('Character to check',8,2,1,696),('Required father',21,2,1,254),
                              ('Talk target',26,2,1,254)]

TRAINING_CHECK_ADDRESS = 0x32932b
TRAINING_CHECK_SIGNATURE = bytes.fromhex('8b084babda5aaf6f050048a91b0022b48484b046af6f05008f22170022239e84c90b00b03522ebf284c90000f02ca9210022b48484b023af6f05008f24170022239e84c90b00b01222ebf284c90000f009a901008f2e17008007a900008f2e1700688f6f05007afa28ab6b')
FIELDS['asm_training_check'] = [('First character',12,2,1,696),('First level limit (exclusive)',33,2,1,31),
                                ('Second character',47,2,1,696),('Second level limit (exclusive)',68,2,1,31)]

DAUGHTER_TALK_ADDRESS = 0x328f0f
DAUGHTER_TALK_SIGNATURE = bytes.fromhex('ad6f0548da5aa20000bf498fb2f02422b48484b009223da484c90500f004e8e880e7a9220022b48484b008bf498fb222f79e847afa688d6f056b3f003b003a000000')
FIELDS['asm_parent_talk'] = [('Father to check',26,2,1,254),('Talk initiator',35,2,1,696),
                             ('First candidate',58,2,1,254),('Second candidate',60,2,1,254),('Third candidate',62,2,1,254)]

CANDIDATE_TALK_ADDRESS = 0xd88d8
CANDIDATE_TALK_SIGNATURE = bytes.fromhex('af6f050048da5aa20000bf14898df02422b48484b009223da484c90800f004e8e880e7a9190022b48484b008bf14898d22f79e847afa688f6f05006b3e003c003d000000')
FIELDS['asm_candidate_talk'] = [('Father to check',27,2,1,254),('Talk initiator',36,2,1,696),
                             ('First candidate',60,2,1,254),('Second candidate',62,2,1,254),('Third candidate',64,2,1,254)]

WARP_IN_ADDRESS = 0x1d8930
WARP_IN_SIGNATURE = bytes.fromhex('a901008f62457fa93e008faf4e7ea900008fbd4e7ea926008fab4e7ea935008fad4e7e2253f39e6b')
FIELDS['asm_warp_in'] = [('Sprite class',8,2,0,71),('Map X',22,2,0,63),('Map Y',29,2,0,63),('Sprite color',1,2,0,3)]

WARP_OUT_ADDRESS = 0x31df12
WARP_OUT_SIGNATURE = bytes.fromhex('a901008f62457fa947008faf4e7ea9ffff8fbd4e7ea93d008fab4e7ea906008fad4e7e22d9f19e227894826b')
FIELDS['asm_warp_out'] = [('Sprite class',8,2,0,71),('Map X',22,2,0,63),('Map Y',29,2,0,63),('Sprite color',1,2,0,3)]

CH8_WARP_EFFECTS = {
    'asm_ch8_warp_out': (0xfbad0, bytes.fromhex('a901008f62457fa93a008faf4e7ea901008fbd4e7ea92c008fab4e7ea91e008fad4e7e22d9f19e227894826b'), 'Out'),
    'asm_ch8_warp_in': (0xfbafc, bytes.fromhex('a901008f62457fa93a008faf4e7ea901008fbd4e7ea931008fab4e7ea90a008fad4e7e2253f39e227894826b'), 'In'),
}
for _warp_key in CH8_WARP_EFFECTS:
    FIELDS[_warp_key] = list(FIELDS['asm_warp_out'])

def warp_in_classes(rom):
    from rom import Field,class_modules
    names=rom.field_options(Field('Class',0,1,{},reference='FE4 Classes.txt'))
    module=class_modules()[0]
    return {i:names.get(i,module.names[i] if i<len(module.names) else f'Class {i}') for i in range(module.count)}

APPEARANCE_ADDRESS = 0xfbbfc
APPEARANCE_CHARACTER_ADDRESSES = (0xfbc0a,0xfbc12)
APPEARANCE_CODE = (
    (0xfbb91,bytes.fromhex('a2010022fcbb8f6b')),
    (0xfbb99,bytes.fromhex('2211bc8f6b')),
    (0xfbbfc,bytes.fromhex('afad4e7eeb0fab4e7e8f740500a9c601227ac8846b')),
    (0xfbc11,bytes.fromhex('a9c60122b48484226b9684aa2283cb84af074c7f0908008f074c7f6b')),
)
FIELDS['asm_appearance'] = [('Character appearing',14,2,1,696)]

def appearance_snapshot(rom):
    result=[]
    characters=[]
    for address,signature in APPEARANCE_CODE:
        raw=bytes(rom.data[address+rom.header:address+rom.header+len(signature)])
        normalized=bytearray(raw)
        for operand in APPEARANCE_CHARACTER_ADDRESSES:
            if address<=operand<address+len(signature):
                offset=operand-address
                characters.append(int.from_bytes(raw[offset:offset+2],'little'))
                normalized[offset:offset+2]=signature[offset:offset+2]
        if bytes(normalized)!=signature:
            raise ValueError('Appearance routine code differs from the verified layout.')
        result.append(raw)
    if len(set(characters))!=1:
        raise ValueError('Appearance placement and reveal characters disagree.')
    return tuple(result),characters[0]

ALIVE_RANGE_ADDRESS = 0x1dc9f9
ALIVE_RANGE_SIGNATURE = bytes.fromhex('a902008d7405a900002267bf84ad6f05f00922e59584890002f011ad74051ac91900d0dfa900008f2e17006ba901008f2e17006b')
FIELDS['asm_alive_range'] = [('Faction slot',7,2,0,6),('First generation ID',1,2,1,24),('Last generation ID',32,2,1,24)]
GENERATION_NAMES = ('Sigurd','Naoise','Alec','Arden','Finn','Quan','Midir','Lewyn','Chulainn','Azelle','Jamke','Claud','Beowulf','Lex','Dew','Deirdre','Ethlyn','Lachesis','Ayra','Erinys','Tailtiu','Silvia','Edain','Brigid')

STORED_MUSIC_ADDRESS = 0x1dc421
STORED_MUSIC_SIGNATURE = bytes.fromhex('a928008fab0d006b')
FIELDS['asm_stored_music'] = [('Music track',1,2,0,255)]

STAT_POSITION_ADDRESS = 0x1d915b
STAT_POSITION_SIGNATURE = bytes.fromhex('a908008fb74e7ea928008fb94e7e22a9bd916b')
FIELDS['asm_stat_position'] = [('Map X',1,2,0,63),('Map Y',8,2,0,63)]

TRAINING_ROUND_ADDRESS = 0x3291ef
TRAINING_ROUND_SIGNATURE = bytes.fromhex('2218de84a9007e8525a9814f8524a920008500a902008502221be482a909008d4a05a9007e8d5d05a9814f8d5c052265e482a9ffff8d4a05a9007e8d5d05a9814f8d5c052265e482221893b26b')
FIELDS['asm_training_round'] = [('Attacking unit',29,2,0,1)]
TRAINING_ROUNDS = {'asm_training_round': (TRAINING_ROUND_ADDRESS, TRAINING_ROUND_SIGNATURE, 1)}
TRAINING_ROUNDS['asm_training_round2'] = (0x32923c, bytes.fromhex('2218de84a9007e8525a9814f8524a920008500a902008502221be482a908008d4a05a9007e8d5d05a9814f8d5c052265e482a9ffff8d4a05a9007e8d5d05a9814f8d5c052265e482221893b26b'), 2)
FIELDS['asm_training_round2'] = [('Attacking unit', 29, 2, 0, 1)]
TRAINING_ROUNDS['asm_training_round3'] = (0x329289, bytes.fromhex('2218de84a9007e8525a9814f8524a920008500a902008502221be482a909008d4a05a9007e8d5d05a9814f8d5c052265e482a908008d4a05a9007e8d5d05a9814f8d5c052265e482a909008d4a05a9007e8d5d05a9814f8d5c052265e482a908008d4a05a9007e8d5d05a9814f8d5c052265e482a9ffff8d4a05a9007e8d5d05a9814f8d5c052265e482221893b26b'), 3)
FIELDS['asm_training_round3'] = [('Exchange 1 attacking unit', 29, 2, 0, 1), ('Exchange 2 attacking unit', 51, 2, 0, 1), ('Exchange 3 attacking unit', 73, 2, 0, 1), ('Exchange 4 attacking unit', 95, 2, 0, 1)]
# Each packed result stores attacker bit 0, miss bit 3, and a damage byte.
# The Chapter 5 attack uses the same packed result but inlines the slot setup.
SCRIPTED_BATTLES = {**TRAINING_ROUNDS, 'asm_arvis_attack': (0x1dc73e, bytes.fromhex(
    '2218de84a9007e8525a9814f8524a920008500a902008502221be482a94101'
    '8d4a05a9007e8d5d05a9814f8d5c052265e482a9ffff8d4a05a9007e8d5d05'
    'a9814f8d5c052265e482ad22178500ad2417850222cff09e227894826b'), None)}
FIELDS['asm_arvis_attack'] = [('Attacking unit',29,2,0,1)]
for _battle_key in SCRIPTED_BATTLES:
    _exchanges = FIELDS[_battle_key]
    FIELDS[_battle_key] = [field for exchange,(_,offset,_,_,_) in enumerate(_exchanges,1)
        for field in [(('' if len(_exchanges)==1 else f'Exchange {exchange} ')+label,offset,2,0,maximum)
                      for label,maximum in [('Attacking unit',1),('Outcome',1),('Displayed damage',80)]]]



CH9_STAT_POSITION_ADDRESS = 0x31dd1a
CH9_STAT_POSITION_SIGNATURE = bytes.fromhex('a909008fb74e7ea907008fb94e7e22a9bd916b')
FIELDS['asm_ch9_stat_position'] = [('Map X',1,2,0,63),('Map Y',8,2,0,63)]

STRENGTH_STAT_POSITION_ADDRESS = 0x1d91b9
STRENGTH_STAT_POSITION_SIGNATURE = bytes.fromhex('a921008fb74e7ea924008fb94e7e22a9bd916b')
FIELDS['asm_strength_stat_position'] = [('Map X',1,2,0,63),('Map Y',8,2,0,63)]

CHECK_ITEM_ADDRESS = 0x108cb3
CHECK_ITEM_SIGNATURE = bytes.fromhex('8b084babda5aaf6f050048a50048a90e0022b48484b01c6400e600a500228bf384b010c92800f00280efa901008f2e17008007a900008f2e1700688500688f6f05007afa28ab6b')
FIELDS['asm_check_item'] = [('Character',15,2,1,696),('Required item type',36,2,0,255)]

FALLBACK_WEAPON_ADDRESS = 0x6c6a2
FALLBACK_WEAPON_SIGNATURE = bytes.fromhex('ad6f0548ad740548a92b0022b48484b02c228ffe84090000d0232216f384c90700900ca907008d7e0522e4b384b00ea95e008d740522f0f1842239f984688d7405688d6f056b')
FIELDS['asm_fallback_weapon'] = [('Character',9,2,1,696),('Player item slot',48,2,1,254)]

def check_item_options(rom):
    from rom import Field
    return {key:name for key,name in rom.field_options(Field('Item',0,1,{},reference='FE4 Weapon List.txt')).items() if key!=255}

SCRIPTED_ACTIONS = {6: 'scripted_takeover', 11: 'scripted_battle'}
FIELDS['scripted_takeover'] = [('Acting character',2,2,1,696),('Action X',4,1,0,63),('Action Y',5,1,0,63)]
FIELDS['scripted_battle'] = FIELDS['scripted_takeover'] + [('Target character',7,2,1,696)]

def schema(command):
    if command.get('routine')=='clear_battle_data':return 'asm_clear_battle_data'
    if command.get('routine')=='restore_player_phase_music':return 'asm_restore_player_phase_music'
    if command.get('routine')=='active_unit_coordinates':return 'asm_active_unit_coordinates'
    if command.get('routine')=='warp_away_slot1':return 'asm_warp_away_slot1'
    if command.get('routine')=='event_dance':return 'asm_event_dance'
    if command.get('routine') in ('training_round2','training_round3','arvis_attack'):return 'asm_'+command['routine']
    if command.get('routine')=='training_round':return 'asm_training_round'
    if command.get('routine')=='strength_stat_position':return 'asm_strength_stat_position'
    if command.get('routine')=='ch9_stat_position':return 'asm_ch9_stat_position'
    if command.get('routine')=='stat_position':return 'asm_stat_position'
    if command.get('routine')=='fallback_weapon':return 'asm_fallback_weapon'
    if command.get('routine')=='check_item':return 'asm_check_item'
    if command.get('routine')=='holy_weapon_shine':return 'asm_holy_weapon_shine'
    if command.get('routine')=='stored_music':return 'asm_stored_music'
    if command.get('routine')=='alive_range':return 'asm_alive_range'
    if command.get('routine')=='castle_seizure_notice':return 'asm_castle_seizure_notice'
    if command.get('routine') in ('place_appearance','reveal_appearance'):return 'asm_appearance'
    if command.get('routine') in ('ch8_warp_out','ch8_warp_in'):return 'asm_'+command['routine']
    if command.get('routine')=='warp_out':return 'asm_warp_out'
    if command.get('routine')=='warp_in':return 'asm_warp_in'
    if command.get('routine')=='candidate_talk':return 'asm_candidate_talk'
    if command.get('routine')=='parent_talk':return 'asm_parent_talk'
    if command.get('routine')=='training_check':return 'asm_training_check'
    if command.get('routine')=='item_obtained_popup':return 'asm_item_obtained_popup'
    if command.get('routine')=='reveal_arion_scene_appearance':return 'asm_reveal_arion_scene_appearance'
    if command.get('routine')=='place_arion_scene_appearance':return 'asm_place_arion_scene_appearance'
    if command.get('routine')=='prepare_arion_appearance':return 'asm_prepare_arion_appearance'
    if command.get('routine')=='prepare_slot1_appearance':return 'asm_prepare_slot1_appearance'
    if command.get('routine')=='epilogue_isaach_exit':return 'asm_epilogue_isaach_exit'
    if command.get('routine')=='epilogue_new_thracia_exit':return 'asm_epilogue_new_thracia_exit'
    if command.get('routine')=='epilogue_agustria_exit':return 'asm_epilogue_agustria_exit'
    if command.get('routine')=='epilogue_verdane_entrance':return 'asm_epilogue_verdane_entrance'
    if command.get('routine')=='epilogue_verdane_exit':return 'asm_epilogue_verdane_exit'
    if command.get('routine')=='epilogue_yngvi_entrance':return 'asm_epilogue_yngvi_entrance'
    if command.get('routine')=='epilogue_yngvi_exit':return 'asm_epilogue_yngvi_exit'
    if command.get('routine')=='epilogue_friege_entrance':return 'asm_epilogue_friege_entrance'
    if command.get('routine')=='epilogue_friege_exit':return 'asm_epilogue_friege_exit'
    if command.get('routine')=='epilogue_dozel_entrance':return 'asm_epilogue_dozel_entrance'
    if command.get('routine')=='epilogue_dozel_exit':return 'asm_epilogue_dozel_exit'
    if command.get('routine')=='epilogue_edda_entrance':return 'asm_epilogue_edda_entrance'
    if command.get('routine')=='epilogue_edda_exit':return 'asm_epilogue_edda_exit'
    if command.get('routine')=='epilogue_velthomer_entrance':return 'asm_epilogue_velthomer_entrance'
    if command.get('routine')=='epilogue_velthomer_exit':return 'asm_epilogue_velthomer_exit'
    if command.get('routine')=='epilogue_chalphy_entrance':return 'asm_epilogue_chalphy_entrance'
    if command.get('routine')=='epilogue_chalphy_exit':return 'asm_epilogue_chalphy_exit'
    if command.get('routine')=='epilogue_silesse_entrance':return 'asm_epilogue_silesse_entrance'
    if command.get('routine')=='epilogue_silesse_exit':return 'asm_epilogue_silesse_exit'
    if command.get('routine')=='belhalla_epilogue':return 'asm_belhalla_epilogue'
    if command.get('routine')=='world_map_epilogue':return 'asm_world_map_epilogue'
    if command.get('routine')=='epilogue_agustria_entrance':return 'asm_epilogue_agustria_entrance'
    if command.get('routine')=='epilogue_new_thracia_entrance':return 'asm_epilogue_new_thracia_entrance'
    if command.get('routine')=='epilogue_isaach_entrance':return 'asm_epilogue_isaach_entrance'
    if command.get('routine')=='epilogue_castle_group':return 'asm_epilogue_castle_group'
    if command.get('routine')=='setup_epilogue':return 'asm_setup_epilogue'
    if command.get('routine')=='refresh_all_units':return 'asm_refresh_all_units'
    if command.get('routine')=='julius_death_effect':return 'asm_julius_death_effect'
    if command.get('routine')=='faction_death_fade_wait':return 'asm_faction_death_fade_wait'
    if command.get('routine')=='inventory_overflow':return 'asm_inventory_overflow'
    if command.get('routine')=='belhalla_meteors':return 'asm_belhalla_meteors'
    if command.get('routine')=='father_match':return 'asm_father_match'
    if command.get('routine')=='stat_gains':return 'asm_stat_gains'
    if command.get('routine')=='hide_unit':return 'asm_hide_unit'
    if command['opcode']==0x4d and command.get('condition')==0x5f:
        return SCRIPTED_ACTIONS.get(command.get('action'),0x4d)
    if command['opcode']==0x4a:return {0x34:'remove_chapter_struct',0x6d:'add_castle_money',0x78:'save_chapter_turncount',0x49:'character_sprite',0x4a:'register_group_sprites',0x4b:'load_faction_group',0x4c:'set_faction_group',0x4d:'set_faction_hostility',0x4f:'deploy_group_child',0x50:'set_unit_position',0x76:'replace_unit',0x70:'add_unit_stat',0x53:'change_unit_faction',0x54:'add_unit_money',0x55:'subtract_unit_money',0x57:'give_item',0x58:'give_item_equip',0x5a:'send_inventory_supply',0x5b:'give_item_forced',0x60:'modify_love_points',0x36:'set_permanent_flag',0x61:'set_unit_castle',0x62:'location_takeover',0x63:'delete_faction_ai',0x64:'revive_faction_ai',0x69:'talk_unmarried',0x6a:'child_talk_target',0x6f:'open_village',0x71:'remove_area_restriction',0x65:'remove_unit',0x66:'undeploy_unit',0x4e:'deploy_group',0x5c:'update_locations_map_changes',0x68:'talk_target'}.get(command.get('condition'),command['opcode'])
    return command['opcode']

def audio_kind(command):
    if schema(command)=='asm_stored_music':return 'music'
    return {0x0e:'music',0x11:'byte',0x12:'word'}.get(command['opcode'])

def audio_options(command):
    from audio_preview import catalogue as audio_catalogue
    kind=audio_kind(command)
    return {e['value']:e['label'] for e in audio_catalogue()['entries'] if e['kind']==kind}

def character_options(rom):
    from conversations import character_names
    from map_sprites import MapSprites
    sprites=MapSprites(rom);result={}
    for value,name in character_names(rom).items():
        if not 1<=value<=696:continue
        try:sprites.character(value)
        except (ValueError,IndexError):continue
        result[value]=name
    return result

HELP={'give_item':'Give the recipient a persistent Player Item ID (PID), not a generic weapon type. Each slot has its own item identity, durability and kill history in the save. Event Unit Slot 1 (FFFF) targets the unit stored there, such as a village visitor; an invalid or missing context cannot be inferred by the editor. Inventory capacity and whether this slot was already claimed affect runtime behavior. Reusing a slot can conflict with other rewards, starting equipment or shops; indexed appearances are clues, not guaranteed exhaustive execution paths. This variant does not explicitly equip the item. Native instruction: 4A 57, two-byte recipient, one-byte PID.',0x3b:'Map Transition (legacy name: Event 3B), opcode 3B, has one packed parameter byte. Bits 0-5 specify the fade interval: larger values fade more slowly. Zero is not instant; a visible-screen test took about 64 seconds to reach black. Bit 40 selects additional map setup; tests confirm it reloads terrain from ROM rather than preserving live terrain edits. Prologue tests preserved already-applied bridge changes through the active map-change record, ruined/closed villages, castle ownership and tested deployment state. Unrecorded terrain edits can be lost. Chapter 6 tests also preserved a ruined village and existing castle guard state. Finish temporary sprite routes at End before this transition: moving or merely halted routes stalled a later movement wait in tests. Yield for dialogue completion before transitioning: overlapping dialogue with leave-dark mode stalled in tests. Camera setup may recenter the view. Chapter 1 recorded forest changes and three repeated transitions also passed. Untested chapters and side effects remain under investigation. Bit 80 takes precedence over bit 40, suppresses automatic fade-in and lets the event continue while dark; use a separate fade-in to reveal the scene. Existing zero values can be intentional when the screen is already dark. It does not replace Update Location and Map Change Events: changed bridge flags needed that separate command in tests. No unit or map tile is selected by this parameter.','set_permanent_flag':'Turn ON a global story/progression flag that persists across chapters. This command only sets the flag: it does not itself kill, deploy, undeploy or recruit a unit. Other game logic determines its effects, including later chapters. Permanent means persistent, not irreversible; Unset Permanent Flag can clear it. Names reflect the reference ROM and may have different uses in custom events. Native instruction: 4A 36 followed by one flag byte.','undeploy_unit':'Remove the selected character from active deployment and deployment-based unit lists while retaining their character data in RAM. This does not kill the character or erase stats/equipment. If the character is not loaded, nothing happens. Departure animations, dialogue and story flags are separate commands; keep them aligned. Native instruction: 4A 66 followed by the two-byte character ID, low byte first.',0x2b:'Read-only, no parameters. Resume active scripted map sprites paused at a Halt step in their movement routes. This affects all active scripted movers rather than a selected character. For example, a sprite can halt at a bridge while the event lowers it, then continue along the rest of its route. This does not restart completed routes or wait for resumed movement to finish; use Wait Until Map Sprites Halting when later commands need to wait. Native opcode: 2B (one byte). The source label uses Form as a typo for From.','deploy_group':'Apply the selected Army deployment group to gameplay units, usually after scripted entrances. The native routine can load units and updates faction, destination, AI, commander status and formation from Army records. This is not an entrance animation. Keep this group aligned with earlier loading and sprite-preparation commands. The preview shows current Army records, not a simulation of runtime unit state.','update_locations_map_changes':'Read-only, no parameters. Refresh the current chapter location entries (such as castles and villages), then re-evaluate its scripted map changes using the current event flags. For example, after clearing Bridge Raised and setting Bridge Lowered in the Prologue, this applies the lowered bridge defined in the chapter map-change data. This command does not choose a tile, location or flag itself; its results come from the existing chapter definitions. Native instruction: 4A 5C (Run Event Condition / Update Location and Map Change Events).',0x4b:'Turn ON the selected chapter-local event flag only if that chapter is active; otherwise continue without changing flags. Flags are switches read by other events, not direct terrain or unit actions. A later map-update command may be needed. IDs 0-79 are implemented by the native handler. Names describe reference-ROM uses, not guaranteed behavior in a custom ROM.',0x4c:'Turn OFF the selected chapter-local event flag only if that chapter is active; otherwise continue without changing flags. Clearing a flag does not directly replay events or change terrain. IDs 0-79 are implemented by the native handler. Names describe reference-ROM uses, not guaranteed behavior in a custom ROM.',0x27:'Animate a temporary character map sprite along the existing movement script. This is visual only: it does not deploy or recruit a unit. Start X/Y are map tiles; sprite color does not change allegiance. Initial speed can be changed by the route. Basic parameter edits preserve the route. Edit movement route creates a private copy and updates only this command pointer. Prepare matching sprite graphics and keep later waits aligned. Unknown route commands stop the preview; no route data is changed.',0x23:'Load one unit from an Army Editor deployment group and animate its entrance from Start X/Y to the record’s destination. Group entries are numbered from 1. Character, destination, faction, AI, commander and formation come from the selected Army record. The stored sprite-color byte is preserved: the native handler chooses the displayed color from allegiance. Movement speed changes the entrance animation only; other movement flags are preserved. Reusing a deployment can affect an already-loaded unit. Keep sprite preparation and later scene commands aligned.',0x42:'Look up an existing character and store its unit reference and current map coordinates in Event Unit Slot 1 or 2. This replaces the previous contents of that slot; it does not spawn or move the character. A failed lookup clears its reference and marks the coordinates invalid. Coordinates are captured when this command runs, so fill the slot again after movement if later commands need an updated position.',0x39:'Read-only, no parameters. Use Event Unit Slot 1’s stored coordinates as the map cursor/camera focus. The native handler updates cursor offsets relative to the current view, rather than directly writing camera scroll coordinates. If either stored coordinate is invalid, nothing happens. Fill Slot 1 first. There is no separate Slot 2 counterpart in the standard event command set.',0x14:'Play a dialogue scene against the selected background. Find dialogue searches scene names and text; Open in Dialogue Editor edits this command’s text reference. Fade timing is the native transition parameter, not seconds. Dialogue Type is shown read-only and preserved because its presentation modes are not fully verified. Test the complete scene in-game.',0xffff:'Read-only, no parameters. End this event script and return control to the event engine. This is the two-byte terminator FF FF; it does not by itself end the chapter or choose an objective, dialogue or music track.',0x13:'Read-only, no parameters. Restore the map music stored for the current phase after an event temporarily plays another song. The stored phase track can reflect the chapter, active faction or victory situation; this does not simply restore the last song played. Use Play Song to select a specific track.', 'talk_target':'Set the initiator’s talk-target information. This replaces their previous target and is directional: A → B does not also set B → A. Target None clears the stored target. Both IDs are one byte. This does not create a conversation, recruit a character or select dialogue; keep the separate chapter talk trigger aligned using Recruitment & Conversations. The initiator must exist when this event executes.',0x0c:'Choose a dialogue by chapter, scene name or text using Find dialogue. This replaces only the existing command’s 3-byte pointer. Open in Dialogue Editor edits the text used by this command; settle pending event changes first. Dialogue controls portraits, speakers and pauses inside its own script.',0x29:'Read-only, no parameters. Wait until sprite decompression has finished and the unit movement setup engine is idle. This allows pending graphics/loading setup to complete; it does not guarantee that all units have finished walking. Use Wait Until Map Sprites Halting to synchronize scripted movement.',
      0xfd:'Read-only, no parameters. Yield ends the current event-processing pass and resumes at the following command on a later update, normally the next frame when the event engine is ready. It gives other game systems time to update. It is not a fixed-duration pause or a wait for a particular animation, movement or dialogue to finish.',
      0x2a:'Read-only, no parameters. Wait until every active scripted moving map sprite has finished moving or reached a halt point in its movement script. This covers event-controlled sprites, not every unit on the map. If no scripted sprites are active, continue immediately. A halt can be temporary: Continue From Map Sprite Halt resumes halted movement scripts. This command waits for movement readiness; it does not stop sprites itself.',
      0x0e:'Choose the music played by this existing command. Preview audio auditions the selected draft without saving it.',
      0x11:'Choose an observed byte sound effect. Preview audio auditions the selected draft using the same sound-driver queue.',
      0x12:'Choose an observed full word sound-driver command. Some control fading/volume rather than play an effect; preview can include background music. The full 16-bit word is preserved.',
      'character_sprite':'Prepare the selected character’s map-sprite graphics. This does not spawn, move or recruit that character. Match the graphics required by the later deployment/movement commands.',0x34:'Delay before the next command, in event timer ticks. This does not change dialogue waits or movement timing.',
      0x3a:'Move the camera to these map coordinates (0–63). This changes the camera only; units and terrain stay in place.',
      0x24:'Deploy an existing character and animate their entrance from Start to Destination. Faction slots are local to this chapter; sprite color does not change allegiance. Group leader marks the commander. AI setting is the native 0–15 value, whose behavior depends on the faction AI. Movement speed changes only the entrance animation; other movement flags are preserved. Prepare the matching map sprite earlier in the event. Avoid deploying the same character twice, and review later dialogue and movement commands after replacing a character.',
      0x40:'Pan the camera smoothly to X/Y (0–63), measured in map tiles at the upper-left of the screen. Scroll speed accepts 1–255; larger values move faster. Zero is rejected because it cannot advance the scroll. Units and terrain stay in place. Keep the destination within the chapter camera area and test the scene in-game.',
      0x46:'Native fade-in timing parameter (1–255). This is not a duration in seconds; test the transition in-game.',
      0x47:'Native fade-out timing parameter (1–255). This is not a duration in seconds; test the transition in-game.'}


HELP.update({
    'asm_father_match':'If the selected loaded character’s recorded father matches Required father, set that character’s directional talk target to Talk target. If the character is missing or the father differs, keep the existing target. The target is written by ID without checking that it is loaded. Originally Ced checks for father Lewyn and receives Seliph as his target in Chapter 8. Father uses the first-generation character identity. Configure conversation triggers and dialogue separately. These controls edit the shared native routine. Native routine 8F/BF19.',

    'asm_belhalla_meteors':'Play the Chapter 5 Belhalla mage casting and five-wave meteor sequence. Casters are looked up by their map coordinates. WARNING: a missing caster may leave the sequence waiting indefinitely; ensure a suitable loaded, deployed unit occupies every caster tile when this runs. Direction codes 0 and 4 are the two values used by the reference scene. Each wave has a centre for the effect and a fixed list of affected tiles used for the temporary graying/flash presentation. Keep the caster and target deployments aligned with these coordinates. Edits affect shared tables and preserve the five casters, five waves, list lengths and timing. Some shared animation gameplay side effects remain unverified. Native wrapper 9D/C735.',

    'asm_reveal_arion_scene_appearance':'Reveal the configured scripted-appearance character, originally Julius, during Arion’s Chapter 9 scene. Look up its loaded unit and deployment, unhide it if alive, and set animation synchronization flag $0008 in $7F4C07 so the appearance sequence can continue. Run the preparation and placement commands first; this call does not choose coordinates or deploy the character. It calls the same reveal helper and uses the same character operand as Chapter 8 Reveal Scripted Appearance. Changing the shared appearance-character setting affects both chapters; align sprite registration, placement, slot references and removal commands. No direct parameters exposed here; read-only. Native routine B1/DC3E; shared helper 8F/BC11.',

    'asm_place_arion_scene_appearance':'Place the configured scripted-appearance character at the coordinates calculated by the preceding preparation command, and keep the unit hidden until the subsequent reveal command. Used for Julius appearing beside Arion in Chapter 9. Load/deploy the character if needed; use faction slot 4 when assigning an undeployed unit, while an already deployed unit retains its faction. This wrapper shares the placement helper and character operand with the Chapter 8 Place Scripted Appearance command, originally Julius. Changing that shared character setting affects both chapters; keep registration, reveal, slot references and removal commands aligned. Run Prepare Scripted Appearance beside Event Slot 1 first. No direct parameters exposed here; read-only. Native routine B1/DC36; shared helper 8F/BBFC.',

    'asm_prepare_arion_appearance':'Prepare a scripted appearance beside the coordinates in Event Unit Slot 1. Request the tile one space to the right and use the shared movement/terrain helper, with Chapter 9 Arion’s class movement profile, to resolve the appearance location. Prepare a red Dark Prince effect and pause the event for animation synchronization. Used in Arion’s Chapter 9 defeat scene after filling Slot 1 with Arion. The subsequent placement and reveal commands separately place and reveal Julius. The embedded Arion ID controls the placement calculation, not the arriving character. This wrapper uses the same helper as the Chapter 8 Ishtar variant; edits to that shared helper would affect both scenes. No direct parameters; read-only. Native routine B1/DC2A.',

    'asm_prepare_slot1_appearance':'Prepare a scripted appearance beside the coordinates in Event Unit Slot 1. Request the tile one space to the right and use the movement/terrain helper, with Ishtar’s class movement profile, to resolve the appearance location. Prepare a red Dark Prince effect and pause the event for animation synchronization. Used in both Chapter 8 Ishtar departure/death scenes after filling Slot 1 with Ishtar. Follow with the paired Place Scripted Appearance and Reveal Scripted Appearance commands, which separately place and reveal Julius. The embedded Ishtar ID controls the placement calculation, not the arriving character. Location calculation and animation helpers are shared with other scenes. No direct parameters; read-only. Native routine 8F/BB85.',

    'asm_epilogue_isaach_exit':'Start the prepared Isaach epilogue group’s departure from Belhalla after its ending dialogue. Animate selected main and supporting participants from (42, 24) toward (45, 16), with blue sprites, speed 4, disappearance at the destination and a 45-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the epilogue participant tables prepared by Set Up Epilogue. This wrapper does not perform the entrance command’s participant check or set a new True/False result. Movement is asynchronous; follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination are stored in this wrapper; starting coordinates and movement settings come from a shared departure helper. No direct parameters; read-only. Native routine B2/968A.',

    'asm_epilogue_new_thracia_exit':'Start the prepared New Thracia epilogue group’s departure from Belhalla after its ending dialogue. Animate the selected main and supporting participants from (42, 24) toward (48, 31), using blue sprites, speed 4, disappearance at the destination and a 55-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the participant tables prepared by Set Up Epilogue. This wrapper does not perform a participant check or set a new True/False result. Movement is asynchronous; follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination belong to this wrapper; starting coordinates and movement settings come from a shared departure helper. No direct parameters; read-only. Native routine B2/96BF.',

    'asm_epilogue_agustria_exit':'Start the prepared Agustria epilogue group’s departure from Belhalla after its ending dialogue. Animate the selected main and supporting participants from (42, 24) toward (34, 22), using blue sprites, speed 4, disappearance at the destination and a 40-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the participant tables prepared by Set Up Epilogue. This wrapper does not perform a participant check or set a new True/False result. Movement is asynchronous; follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination belong to this wrapper; starting coordinates and movement settings come from a shared departure helper. No direct parameters; read-only. Native routine B2/96F4.',

    'asm_epilogue_verdane_entrance':'Bring the prepared Verdane epilogue group into Belhalla. Check its range in the main participant table and set the event True/False result for a following conditional jump. Start asynchronous movement for the selected main and supporting participants toward (42, 24), using their Event Slot 1 coordinates, blue sprites, speed 4 and a 20-tick interval between movement launches. The shared helper places arriving units inside castle ID 0. Requires Set Up Epilogue to prepare participants and deployments. Follow with Wait Until Map Sprites Halting as the original ending script does; this call does not wait for everyone to arrive. The group range and timing belong to this wrapper; destination and movement settings are shared with other epilogue entrances. No direct parameters; read-only. Native routine B2/9712.',
    'asm_epilogue_verdane_exit':'Start the prepared Verdane epilogue group’s departure from Belhalla after its ending dialogue. Animate the selected main and supporting participants from (42, 24) toward (34, 22), using blue sprites, speed 4, disappearance at the destination and a 45-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the participant tables prepared by Set Up Epilogue. This wrapper does not perform a participant check or set a new True/False result. Movement is asynchronous. Follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination belong to this wrapper. Starting coordinates and movement settings come from a shared departure helper. This read-only command has no direct parameters. Native routine B2/9729.',
    'asm_epilogue_yngvi_entrance':'Check the main participants prepared by Set Up Epilogue. If none qualify for Yngvi, the result is False and the original event jumps to Friege. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 25 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/9747.',
    'asm_epilogue_yngvi_exit':'After the Yngvi ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (39, 31). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Friege. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/975E.',
    'asm_epilogue_friege_entrance':'Check the main participants prepared by Set Up Epilogue. If none qualify for Friege, the result is False and the original event jumps to Dozel. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/977C.',
    'asm_epilogue_friege_exit':'After the Friege ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (34, 22). Blue sprites move at speed 4 and start 30 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Dozel. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/9793.',
    'asm_epilogue_dozel_entrance':'Check the main participants prepared by Set Up Epilogue. If none qualify for Dozel, the result is False and the original event jumps to Edda. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 25 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/97B1.',
    'asm_epilogue_dozel_exit':'After the Dozel ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (39, 31). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Edda. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/97C8.',
    'asm_epilogue_edda_entrance':'Check the main participants prepared by Set Up Epilogue. If none qualify for Edda, the result is False and the original event jumps to Velthomer. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/97E6.',
    'asm_epilogue_edda_exit':'After the Edda ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (48, 31). Blue sprites move at speed 4 and start 35 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Velthomer. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/97FD.',
    'asm_epilogue_velthomer_entrance':'Check the main participants prepared by Set Up Epilogue. If none qualify for Velthomer, the result is False and the original event jumps to Chalphy. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 25 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/981B.',
    'asm_epilogue_velthomer_exit':'After the Velthomer ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (45, 16). Blue sprites move at speed 4 and start 35 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Chalphy. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/9832.',
    'asm_epilogue_chalphy_entrance':'Check the main participants prepared by Set Up Epilogue, starting with the Oifey entry. If none qualify for Chalphy, the result is False and the original event jumps to Silesse. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/9850.',
    'asm_epilogue_chalphy_exit':'After the Chalphy ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (39, 31). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Silesse. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/9867.',
    'asm_epilogue_silesse_entrance':'Check the main participants prepared by Set Up Epilogue, from Ced through Lewyn’s daughter. If none qualify for Silesse, the result is False and the original event jumps to the final dialogue sequence. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/9885.',
    'asm_epilogue_silesse_exit':'After the Silesse ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (45, 16). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to the final dialogue sequence. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/989C.',
    'asm_belhalla_epilogue':'Play the Chapter 5 ending narration after Arvis attacks Sigurd. The map turns sepia as the narration and first-generation portraits appear. The event waits until the scene fades to black. The attack and chapter cleanup are separate commands. In emulator tests, this scene left Sigurd alive with his HP unchanged. No direct parameters. Read-only. Native routine 82/94CF.',
    'asm_world_map_epilogue':'Warning! This command leaves normal chapter gameplay. Use it only at the end of an event, immediately before End Event. It sets the current chapter ID to $FFFF, fades out the chapter map and starts the world map narration about the fate of the kingdoms of Jugdral. No direct parameters. Read-only. Native routine B1/E7A1.',

    'asm_epilogue_agustria_entrance':'Bring the prepared Agustria epilogue group into Belhalla. Check its range in the main participant table and set the event True/False result for a following conditional jump. Start asynchronous movement for the selected main and supporting participants toward (42, 24), using their Event Slot 1 coordinates, blue sprites, speed 4 and a 32-tick interval between movement launches. The shared helper places arriving units inside castle ID 0. Requires Set Up Epilogue to prepare participants and deployments. Follow with Wait Until Map Sprites Halting as the original ending script does; this call does not wait for everyone to arrive. The group range and timing belong to this wrapper; destination and movement settings are shared with other epilogue entrances. No direct parameters; read-only. Native routine B2/96DD.',

    'asm_epilogue_new_thracia_entrance':'Bring the prepared New Thracia epilogue group into Belhalla. Check its range in the main participant table and set the event True/False result for a following conditional jump. Start asynchronous movement for the selected main and supporting participants toward (42, 24), using their Event Slot 1 coordinates, blue sprites, speed 4 and a 30-tick interval between movement launches. The shared helper places arriving units inside castle ID 0. Requires Set Up Epilogue to prepare participants and deployments. Follow with Wait Until Map Sprites Halting as the original ending script does; this call does not wait for everyone to arrive. The group range and timing belong to this wrapper; destination and movement settings are shared with other epilogue entrances. No direct parameters; read-only. Native routine B2/96A8.',

    'asm_epilogue_isaach_entrance':'Bring the prepared Isaach epilogue group into Belhalla. Check the Isaach range of the main participant table and set the event True/False result for a following conditional jump. Start an asynchronous movement process for the selected main and supporting participants, using their current slot coordinates, destination (42, 24), blue sprites, speed 4 and a 25-tick interval between movement launches. Arriving units are placed inside castle ID 0. Run Set Up Epilogue first. Use the subsequent Wait Until Map Sprites Halting command to synchronize the scene; this call does not itself wait for everyone to arrive. Group range and timing are stored in this wrapper, while the destination and movement settings are shared with other epilogue entrance routines. No direct parameters; read-only. Native routine B2/9673.',

    'asm_epilogue_castle_group':'Move Seliph’s prepared epilogue group into castle ID 0. Read Seliph from the main participant table, his supporting participant (normally his wife) if present, and Julia if included. Run Set Up Epilogue first so these tables and deployments are prepared. This changes actual castle/deployment state and hides their map sprites; it is not merely a visual hide effect. Character choices come from the epilogue tables. Used immediately after Set Up Epilogue in the final chapter ending. No direct parameters; read-only. Native routine B2/94C0.',

    'asm_setup_epilogue':'Prepare the final chapter epilogue. Mark save slots matching the active playthrough as completed in SRAM and update their checksums. Evaluate ending participants, regional assignments and dialogue using the epilogue rules. Clear acted/grayed and asleep deployment flags, place the selected main and supporting characters at preset regional positions, and unhide living units. Record whether participants exist outside the Belhalla group for later ending logic. This is ending initialization with persistent save effects, rather than a general scene-placement helper. Character choices and positions come from separate routines and tables. No direct parameters; read-only. Native routine B2/9396.',

    'asm_refresh_all_units':'Clear the grayed/acted and asleep deployment flags across the entire deployment table, for all factions. Read each buffered deployment state, clear these two flags, and store the result in both the active and buffered state tables. This makes acted units available again. It does not heal HP or restore weapon durability. Used during the Chapter 5 ending before the surviving units are arranged near Velthomer. No additional parameters. Native routine B2/98FF.',

    'asm_julius_death_effect':'Warning! Use this effect in the original final chapter sequence. Outside that sequence, the effect may not finish. The battlefield fades to black and gradually reappears. The event resumes while the effect continues. The original script handles Julius’s death and removal separately with Faction Unit Death, Wait for Faction Death Fade and Remove Unit, in that order. No direct parameters. Read-only. Native routine B1/E8AF.',
    'asm_faction_death_fade_wait':'Wait for the preceding faction death/fade sequence before continuing the event. In the final chapter, this follows Faction Unit Death targeting Julius and precedes his removal. The wrapper only calls the engine event-halt helper; it does not select a character or faction or start the death effect itself. Use with the preceding animation sequence, rather than as a general timed pause. No additional parameters. Native routine B1/E8B8.',

    'asm_inventory_overflow':'Open the supply-selection interface for the unit recorded by an earlier item grant as having inventory overflow. Prepare that unit’s eighth item, start the interface, and clear the pending overflow marker. If no overflow is pending, return immediately. The earlier grant supplies the unit and item context. Chapter 2 calls this after the Knight Ring obtained popup. This call has no additional editable parameters. Native routine 81/B259.',

    'asm_item_obtained_popup':'Show the item-obtained popup for a pending item reward. Read the stored Player Item ID, resolve its item name, open the popup, then mark the pending notification as handled. The item and recipient come from the earlier reward command. Chapter 2 uses this after giving Lachesis the Knight Ring. Inventory overflow handling is a separate routine. This call has no additional editable parameters. Native routine 81/B223.',

    'asm_training_check':'Check whether both selected characters are loaded, each is below its exclusive level limit, and each has a nonzero equipped-weapon bitfield. Limit 11 accepts levels 1–10. Return True for success or False for a following conditional jump. Each successful lookup stores the character’s unit reference in Event Slot 1 or 2; slot coordinates stay as they were. A failed check can leave partial slot updates. Originally checks Dalvin and Tristan before their Chapter 7 training scene. Keep the separate animations, dialogue and stat rewards aligned when changing characters. These settings edit the shared routine. Native routine B2/932B.',

    'asm_candidate_talk':'Set the initiator’s talk target to the first loaded candidate whose recorded father matches Father to check. Candidates are checked in priority order. If none matches or the initiator is missing, keep the existing target. Originally Seliph checks Lene, Fee and Tine for father Lewyn after Rados is seized in Chapter 10. This prepares the Talk option without starting dialogue. Configure conversation triggers separately. These settings edit a shared native routine. Native routine 8D/88D8.',

    'asm_parent_talk':'Set the initiator’s talk target to the first loaded candidate whose recorded father matches Father to check. Candidates are checked in the displayed priority order. If none matches or the initiator is missing, keep the existing talk target. Originally adult Finn checks Nanna, Lana and Larcei for father Finn after Dahna is seized. Father IDs use the first-generation character identity, which can differ from the adult initiator. Configure dialogue and conversation triggers separately. These settings edit a shared routine. Native routine B2/8F0F.',

    'asm_ch8_warp_out':'Play a temporary cutscene warp-out with the selected sprite class, map X/Y and allegiance color. Originally red Sage at (44, 30). Used during Ishtar’s Chapter 8 arrival scene. This visual effect does not select or move a gameplay character. Ishtar is deployed separately by Load Unit Direct after the arrival effect; align its start coordinates and sprite preparation when relocating or changing the effect. Color 0 Blue, 1 Red, 2 Green, 3 Yellow. The additional internal setting stays fixed at 1. These settings edit a shared native routine; all callers are affected. The event waits for the effect to finish. Native routine 8F/BAD0.',

    'asm_ch8_warp_in':'Play a temporary cutscene warp-in with the selected sprite class, map X/Y and allegiance color. Originally red Sage at (49, 10). Used during Ishtar’s Chapter 8 arrival scene. This visual effect does not select or move a gameplay character. Ishtar is deployed separately by Load Unit Direct after the arrival effect; align its start coordinates and sprite preparation when relocating or changing the effect. Color 0 Blue, 1 Red, 2 Green, 3 Yellow. The additional internal setting stays fixed at 1. These settings edit a shared native routine; all callers are affected. The event waits for the effect to finish. Native routine 8F/BAFC.',

    'asm_warp_out':'Play a temporary cutscene warp-out sprite at the selected map X/Y and wait for the effect to finish. Choose its sprite class and allegiance color: 0 Blue (player), 1 Red (enemy), 2 Green (neutral), 3 Yellow (other). Originally Dark Prince at (61, 6), red, during the final chapter opening at Velthomer. There is no character ID: this effect does not select, remove or relocate a gameplay unit. Configure gameplay deployment changes separately. These settings edit the shared native routine; all callers use the edited values. Native routine B1/DF12.',

    'asm_warp_in':'Play a cutscene warp-in appearance with the selected sprite class at map tile X/Y. Used for Manfroy after Madino is seized, originally Dark Bishop at (38, 53). The wrapper prepares animation graphics and position; subsequent movement is a separate command. Update that movement’s starting coordinates when relocating this effect. Sprite color uses allegiance palette values 0 Blue (player), 1 Red (enemy), 2 Green (neutral), 3 Yellow (other). This affects the appearance sprite’s palette. These fields edit the shared native routine. Native routine 9D/8930.',

    'asm_appearance':'Choose the character used by the paired Chapter 8 appearance placement and reveal helpers. This edits both shared character IDs together and affects both Ishtar events. Placement uses coordinates prepared by the preceding appearance effect; reveal unhides the living character and signals the effect to continue. Keep the earlier Register Character Map Sprite and later Fill Event Unit Slot / Remove Unit commands aligned with this choice. The animation synchronization flag stays fixed. Replacements need in-game testing. Native wrappers 8F/BB91 and 8F/BB99.',

    'asm_castle_seizure_notice':'Show the pending castle-seizure notification using the location ID stored by the preceding gameplay action. The routine checks that a matching result is pending and that notification suppression is clear, opens a notice using the castle name, then marks that pending notice as handled. There is no hardcoded castle or additional editable parameter. The exact on-screen wording remains unverified. Native routine 81/B1ED.',

    'asm_alive_range':'Check whether any loaded unit in the selected faction has a generation ID within the inclusive first-to-last range and is not marked dead. Set the event test result for a following conditional jump. Generation IDs are roster positions, separate from character record IDs; names here refer to the first generation. Both Chapter 5 ending calls share these settings. Defaults are player slot 0 and IDs 2–24 (Naoise through Brigid), excluding Sigurd. Native routine 9D/C9F9.',

    'asm_stored_music':'Set the stored phase-music track used by a later Restore Phase Music command. This routine writes the stored track without immediately requesting playback. The selector edits the shared native routine used by two Chapter 5 events, originally Army of Thracia. Both callers use the selected song. Native routine 9D/C421.',

    'asm_holy_weapon_shine':'Play the holy-weapon shine presentation for the unit referenced by Event Unit Slot 1. Fill Slot 1 with a loaded, deployed character first. The routine clears the temporary battle-result workspace and prepares the unit’s class, position and weapon information before starting the effect and halting the event while it runs. Grant the weapon separately with Give Unit PID and Equip. In Chapter 4, the event gives Lewyn Forseti before the throne room dialogue, then fills Slot 1 with Lewyn and plays this effect. In Chapter 5, Sigurd receives Tyrfing before the dialogue with Byron. After removing Byron, the event fills Slot 1 with Sigurd and plays the shine. At Velthomer in the final chapter, Julia receives Naga before the hallway dialogue. The event then fills Slot 1 with Julia and plays the shine before restoring phase music. No direct parameters. Read-only. Identical native routines B0/CFDE, 8D/8BE5, 8E/99BC, 9D/C0FA and B1/E583 share this name.',

    'asm_arvis_attack':'Play one scripted attack using Event Unit Slots 1 and 2. In the Chapter 5 ending, Slot 2 (Arvis) attacks Slot 1 (Sigurd). Choose which slot attacks, Hit or Miss, and a damage value from 0 to 80. A miss ignores damage. In emulator tests this value did not reduce actual HP or kill the target. The editor preserves the original $0040 flag, whose purpose remains unconfirmed. These settings change the native routine for all callers. The ending narration runs separately. Native routine 9D/C73E.',
    'asm_training_round2':'Play the scripted Chapter 7 training fight using Event Unit Slots 1 and 2. Choose the attacker, Hit/Miss outcome and displayed damage (0–80) for each exchange in execution order. Damage is an animation result and does not reduce actual unit HP; verified in completed emulator tests of all three rounds. Damage is ignored for a miss. Actual HP changes, dialogue and stat rewards require separate gameplay commands. Prepare and deploy both units with registered map sprites before calling this routine. These controls edit the shared native routine. Other battle flags, instruction bytes and terminators remain protected. Native routine B2/923C.',

    'asm_training_round3':'Play the scripted Chapter 7 training fight using Event Unit Slots 1 and 2. Choose the attacker, Hit/Miss outcome and displayed damage (0–80) for each exchange in execution order. Damage is an animation result and does not reduce actual unit HP; verified in completed emulator tests of all three rounds. Damage is ignored for a miss. Actual HP changes, dialogue and stat rewards require separate gameplay commands. Prepare and deploy both units with registered map sprites before calling this routine. These controls edit the shared native routine. Other battle flags, instruction bytes and terminators remain protected. Native routine B2/9289.',

    'asm_training_round':'Play the scripted Chapter 7 training fight using Event Unit Slots 1 and 2. Choose the attacker, Hit/Miss outcome and displayed damage (0–80) for each exchange in execution order. Damage is an animation result and does not reduce actual unit HP; verified in completed emulator tests of all three rounds. Damage is ignored for a miss. Actual HP changes, dialogue and stat rewards require separate gameplay commands. Prepare and deploy both units with registered map sprites before calling this routine. These controls edit the shared native routine. Other battle flags, instruction bytes and terminators remain protected. Native routine B2/91EF.',

    'asm_strength_stat_position':'Show prepared event stat gains at the selected map tile and wait for the display to finish. Originally (33, 36) for the Chapter 3 Strength village. Clear Battle Data and Add Unit Stat prepare the reward separately, originally Strength +3. These coordinates only position the popup; they do not move the village trigger or change the stat reward. Editing these values changes the shared native routine for all callers. Native routine 9D/91B9.',

    'asm_ch9_stat_position':'Show prepared event stat gains at the selected map tile and wait for the display sequence. Originally X 9, Y 7 for the Chapter 9 Defense village. Clear Battle Data and Add Unit Stat prepare the result separately; these coordinates do not change the reward or move the village trigger. These controls edit a shared native routine and affect all callers. Native routine B1/DD1A.',

    'asm_stat_position':'Show the stat gains prepared by earlier commands at the selected map tile coordinates. Clear Battle Data and Add Unit Stat prepare the result. This edits the fixed coordinates inside the shared routine used by the Chapter 3 Defense village, originally X 8 and Y 40. Every caller uses the edited position. The current catalogue has one caller. The reward amount is controlled separately by Add Unit Stat. Native routine 9D/915B.',

    'asm_fallback_weapon':'Give the selected loaded character a fallback player-item slot when the battle might of their first equippable weapon is zero. This is not an empty-inventory check. If inventory has at least seven items, first try to move slot 7 into supply; abort if that fails. Insert the chosen player-item instance at the front of inventory and run the first-weapon equip helper. Originally Julia receives the second Light tome instance (PID $5E) after receiving her Circlet in the final chapter. Choose a weapon the recipient can equip; changing this selector does not change class weapon permissions. Player-item slots are shared persistent item instances, not new copies; avoid choosing an instance already needed by another unit or event. This edits a shared native routine and affects all callers. Missing character or nonzero battle might leaves inventory unchanged. Native routine 86/C6A2.',

    'asm_check_item':'Check the selected loaded character’s inventory for the required item type. Set the event test result to True when found or False when the character is missing or the search finishes without a match. A following conditional jump uses that result. Item type matches any instance of that type. These controls edit the shared routine originally checking Lex for an Iron Axe, affecting every caller. The current catalogue has one caller. Native routine 90/8CB3.',

    'asm_event_dance':'Play the event dance presentation using the currently selected unit’s deployment, class and position. Silvia’s Chapter 4 village event prepares her with Fill Event Unit Slot 1 before this sequence. Preserve the selected-unit context when using this call. The wrapper starts the animation and halts event processing while it runs. Complete animation side effects remain under investigation. This call has no additional editable parameters. Native routine 8E/9B2A.',

    'asm_warp_away_slot1':'Fill Event Unit Slot 1 with the character who should warp away. This command starts the visual effect and pauses the event while it runs. Use a separate command to change deployment or remove the unit. In Chapter 3, the script plays the effect for Deirdre, then Manfroy. It then uses Undeploy Unit for Deirdre and Remove Unit for Manfroy. Other effects of the animation routine remain unverified. No direct parameters. Read-only. Native routines B2/90A0, 8F/BB9E, 8D/8C57, B1/DC43 and 9D/8927.',

    'asm_active_unit_coordinates':'Copy the active unit’s map coordinates into Event Unit Slot 1 during player phase (faction slot 0). First set Slot 1 X/Y to FFFF; during other phases they remain invalid. The character reference already stored in Slot 1 is preserved. Events use this before scrolling back to the acting unit after a cutscene. This routine has no additional parameters. Native routine 91/B08E.',

    'asm_restore_player_phase_music':'Restore the stored phase music when the active faction is the player (slot 0). During another faction’s phase, return immediately. Uses the same restoration setup as Restore Phase Music. The track comes from current game state. This routine has no additional parameters. Native routine B1/E8BD.',

    'asm_clear_battle_data':'Clear the temporary battle and action-result workspace, including both participants’ recorded stat gains, experience, reward money, combat values and battle rounds. Set both obtained-item fields to FFFF (no item). Use before preparing event stat bonuses to prevent leftover results from appearing in Show Event Stat Gains. The routine has no additional parameters. Native routine 84/DE18.',

    'asm_stat_gains':'Show event stat gains prepared by earlier commands. Clear Battle Data resets the result data, Add Unit Stat applies and records the actual gains, and Fill Event Unit Slot 1 supplies the affected character’s position. This routine starts the stat-gain presentation and waits for it through the event halt process. Its call has no additional editable parameters. Native routine 91/BD94.',

    'asm_hide_unit':'Hide the selected character’s map deployment. The character must already be loaded and deployed when this routine runs. This edits the character ID inside the shared native routine originally used for Midir during Edain’s abduction. Every caller of that routine uses this character. The current reference catalogue has one caller. Native routine B1/82D1.',

    'remove_area_restriction':'Unlock the selected predefined no-entry area in the current chapter. Indices 1–6 refer to chapter-specific area definitions. The command sets its unlocked bit and repeating it has no additional effect. Area boundaries are defined separately. Existing values outside 1–6 do nothing and may be preserved. Native instruction 4A 71.',

    'child_talk_target':'Set a directional talk target using the first existing primary or fallback on each side. Each side is resolved independently. None disables a fallback. This command works regardless of marriage status. Configure the conversation trigger and dialogue separately. Native instruction 4A 6A.',
    'open_village':'Clear the selected village’s closed flag and apply its open-door tiles. Select a village in this event’s chapter. Its reward and visit event are configured separately. Chapter 2 uses this when Lewyn and Silvia emerge from Village 1. Native instruction 4A 6F.',

    'delete_faction_ai':'Undeploy and delete the loaded records of all units in the selected faction whose current AI setting exactly matches this value. AI 255 is an exact value too. Revive Faction’s AI requires existing records and cannot restore records deleted here. Slot 0 is the player faction. Native instruction 4A 63.',
    'revive_faction_ai':'Revive matching dead units whose records remain loaded in the selected faction. Restore full HP, clear death, moved and status effects, and place them inside their faction’s home castle. Use a faction with a valid home castle. AI setting is an exact match. Deleted records require separate loading. Native instruction 4A 64.',

    'location_takeover':'Transfer the selected castle location to a chapter faction slot, clear its guarded state and refresh the location. If it is the previous owner faction’s main location, that entire faction slot is unloaded. Ordinary loaded units are deleted and dynamic units become factionless. Slot 0 is the player faction. Native instruction 4A 62.',
    'talk_unmarried':'Set a directional talk target only when both selected characters are unmarried. Each side independently uses its fallback if the primary character is missing. A married primary causes the command to skip rather than select the fallback. None disables that fallback. Configure the conversation dialogue and trigger separately. Native instruction 4A 69.',

    'give_item_forced':'Give a persistent Player Item ID to the recipient. If the inventory already holds seven items, send its seventh item to that unit’s personal storage first. The handler adds the new item without explicitly equipping it. Each PID retains its individual durability and kill history. Review indexed uses before reusing a PID. Fill Event Unit Slot 1 earlier if it is the recipient. Native instruction 4A 5B.',
    'modify_love_points':'Adjust love points for the selected female and male characters. Enter a signed change from -128 to +127. Deductions stop at zero. Reaching 500 makes the pair lovers. The female must be unmarried and the pair must have a valid love-data entry. The male may use Event Unit Slot 1 if filled earlier. Character names alone do not guarantee a compatible pairing. Native instruction 4A 60.',

    'give_item_equip':'Give the recipient a persistent Player Item ID and attempt to equip the received item. Equipping requires the unit to be able to use it. Each PID has its own durability and kill history. Review indexed uses before choosing a PID already assigned elsewhere. Fill Event Unit Slot 1 earlier if it is the recipient. Full-inventory behavior needs in-game verification. Native instruction 4A 58.',
    'send_inventory_supply':'Move every inventory item into the selected unit’s personal storage. Items retain their individual identities, durability and kill counts. Choose a loaded character or fill Event Unit Slot 1 earlier and select it here. If a named character cannot be found, the command is skipped. Native instruction 4A 5A.',

    'change_unit_faction':'Transfer a loaded unit to the selected chapter faction slot. Slot 0 is the player faction. A fielded unit’s deployment allegiance is updated as well. Changing factions clears its group-leader flag. Choose a character or fill Event Unit Slot 1 earlier and select it here. If a named character cannot be found, the command is skipped. Native instruction 4A 53.',
    'subtract_unit_money':'Subtract gold from the recipient’s personal funds. The balance stops at zero when the amount exceeds the available gold. Events requiring payment must check affordability separately. Choose a character or fill Event Unit Slot 1 earlier and select it here. If a named character cannot be found, the deduction is skipped. Native instruction 4A 55.',

    'set_unit_position':'Place a gameplay unit immediately at a map tile or inside a castle. Map position uses X/Y. A selected castle takes precedence over those coordinates. A missing character is loaded into the player faction. An already deployed character keeps its faction. Walking animations are handled by separate commands. Native instruction 4A 50.',
    'replace_unit':'Load the replacement character with the original unit’s deployment and personal state, including position, faction, AI, status and current HP. The replacement supplies its own character data and inventory. The original loaded record is removed. If the original is missing, the command is skipped. Test replacements in-game, especially when the characters have different HP or classes. Native instruction 4A 76.',

    'set_faction_hostility':'Set two chapter faction slots to Enemies, Allies or Neutral. The relationship changes in both directions. Slot 0 is the player faction. Select two distinct slots. Native instruction 4A 4D.',
    'deploy_group_child':'Deploy the selected Army group. If the permanent flag is set, use the replacement character for every entry matching the original character. When the flag is clear, deploy the original group. The replacement uses the same deployment record for faction, destination and AI. Check that earlier sprite preparation and later commands account for both characters. Native instruction 4A 4F.',

    'load_faction_group':'Initialize the selected faction slot from a faction group. The engine applies the group’s location ownership, loads or assigns its listed units, and sets castle residence for units in the slot. Slot 0 is the player faction. Native instruction 4A 4B.',
    'set_faction_group':'Change the faction definition referenced by an existing slot. Later game logic can use the new definition for the faction name, battle banner and group AI. The slot keeps its units and location ownership. Slot 0 is the player faction. Native instruction 4A 4C.',

    'register_group_sprites':'Prepare map-sprite graphics for every character in the selected Army group. Use the same group in the later unit loading or deployment commands that need these graphics. Native instruction 4A 4A.',
    'add_unit_stat':'Add points to a loaded unit’s personal stat. Fill Event Unit Slot 1 first if it is the recipient. The engine applies this to static and dynamic unit records and caps the stored stat at 80 HP, 30 Luck, or 15 for the other stats. New amounts are limited to 80 to avoid byte overflow on normal stats. The stat-up popup is a separate event command. Native instruction 4A 70.',

    0x25:'Animate a temporary character sprite toward a map tile. The camera follows when the sprite nears the screen edge. Select explicit coordinates, use Slot 1 for the start, or use Slot 2 for the destination. Fill the selected slot first. Invalid slot coordinates skip the movement. This animation leaves the actual unit deployment and allegiance alone. Native opcode 25.',
    'add_unit_money':'Add gold to the selected unit’s personal funds, up to a balance of 50,000. Choose a loaded character or fill Event Unit Slot 1 earlier in the event and select it as the recipient. If a named character cannot be found, the award is skipped. Native instruction 4A 54.',

    0x0d:'Show a temporary castle-name banner on the map. Name text selects an existing banner string, Box color sets its appearance, and Display duration counts frames after the banner appears. For example, 150 frames is about 2.5 seconds at 60 fps.',
    0xfffe:'Read-only, no parameters. This marker is passed over during normal playback. When the player presses Start to skip the preceding sequence, the event resumes at the command after this marker. Native marker: FE FE.',
    0x17:'Start the scripted map effect at tile X/Y. The reference event uses it in the Chapter 3 Madino seizure scene. The coordinates control the effect location. Any additional gameplay status effect is unverified. Native opcode 17.',
    0x44:'Make matching living units flicker, then hide their map deployments while keeping their alive flags. The faction is required. A specific AI setting and character must both match when selected. Any AI uses $FF and Any character uses $FFFF. Scripts can remove the units afterward with separate commands. Native opcode 44.',
    0x07:'Read the selected permanent flag and store whether it is set for Jump If True or Jump If False. Another test can overwrite the result. Native opcode 07.',
    0x28:'Load or place a unit from an Army group without an entrance animation. The Army entry supplies its destination and faction. The game reveals the deployment if the unit is alive. Choose a valid group and its one-based entry. Native opcode 28.',
    0x41:'Pan toward the X/Y already stored in Event Unit Slot 1. Speed is in pixels per update. The scroll is skipped if either coordinate is FFFF. Native opcode 41.',
    0x43:'Find a living deployed unit at the given tile X/Y and store its unit reference in the selected slot. An empty tile clears the reference. Stored camera coordinates remain as they were. Native opcode 43.',
    'remove_chapter_struct':'Remove the selected chapter’s active event record from RAM, including its temporary event flags. This is chapter-end cleanup, not deletion of chapter data from the ROM. If the chapter record is absent, no record is removed. Use the chapter being finished; removing its state before later flag checks can break event sequencing. This does not itself load the next chapter. Parameter: one-byte chapter ID. Native instruction: 4A 34.',
    'add_castle_money':'Read-only, no parameters. Pay castle income to living player units (faction slot 0). In the supported ROM the routine counts player/allied-controlled castles, subtracts two, then multiplies by 1,000 gold before adding the result to each eligible unit. This is not a flat 1,000 per castle: the source comment omits the subtraction. The amount and faction are fixed in game code, not operands of this event. Run before removing the chapter event state. Native instruction: 4A 6D.',
    'save_chapter_turncount':'Read-only, no parameters. Record the current turn count in the current chapter’s history, then set the active turn counter to FFFF and perform chapter-completion bookkeeping, including clearing the unit/terrain window processes. In Chapters 5 and Final it also accumulates the living player-unit count. This does not write a save slot or take a chapter ID. Keep it at the intended end-of-chapter point. Native instruction: 4A 78.',
    'set_unit_castle':'Place an existing loaded character inside the selected castle in the current chapter. The native routine sets castle residence, hides the field deployment and updates its coordinates while retaining the character data. It does not animate an entrance, recruit the unit or change castle ownership. If the character is not loaded, nothing happens. Parameters: two-byte character ID and one-byte chapter location ID. Use a valid castle in this event’s chapter. Native instruction: 4A 61.',
    0x3f:'Scroll the camera along a direction/distance route beginning at its position when this command executes. Initial speed is pixels per update (1-255); route steps may change it. Edit camera route creates a private copy for this caller and preserves the old route and other callers. The route pointer is managed by the route editor. Directions, tile counts, speed changes and End are supported. Existing $12 records are preserve-only: the source calls them MAP_PAUSE, but the native camera decoder handles them as no-direction distance, not normal timed pauses. Do not insert unit movement Halt/Face/Wait commands into camera routes. Native opcode: 3F.',
    'remove_unit':'Undeploy the selected character and delete their loaded unit record from RAM. This is stronger than Undeploy Unit, which retains that record. If the character is not loaded, nothing happens. This command does not itself set a death or story flag, and it does not animate a departure. Keep subsequent unit references and separate temporary-sprite movement aligned. Native instruction: 4A 65 followed by the two-byte character ID.',
    0x22:'Animate a temporary character map sprite toward destination coordinates. This is visual only: it does not deploy a character or move their gameplay unit. Explicit coordinates uses the stored start/destination. Event Slot 1 replaces START X/Y; Event Slot 2 replaces DESTINATION X/Y. Fill the selected slot first; invalid slot coordinates skip movement. Combined legacy mode uses Slot 1 first and is preserve-only. Ignored stored coordinates (including 255) can remain unchanged. New explicit coordinates must be 0-63; supported speeds are 1-5. Sprite color is visual. Disappear offscreen controls the temporary sprite. The unknown high flag is preserved. Match sprite preparation and later movement waits. Native opcode: 22.',
    0x08:'Check whether the selected chapter-local event flag is ON and store True or False for a later Jump If True / Jump If False. This reads the flag without changing it. Parameters: chapter ID and flag ID (0-79). Select the chapter in which this event runs: if that chapter is unavailable, the native handler leaves the previous test result unchanged rather than returning False. Another test can overwrite the result before a jump uses it. Example: the Prologue Sigurd/Arvis conversation checks whether Azelle died to select its dialogue. Original command: TEST_FLAG_IN_CHAPTER_SET; native opcode 08.',
    0x02:'Read-only. Continue at the destination regardless of the previous test result. This skips or repeats part of a script; it is not an Else command and does not return automatically. Its one parameter is a two-byte destination address in the event bank, which must point to the start of a command. Original command: JUMP; native opcode 02.',
    0x03:'Read-only. Continue at the destination if the stored test result is True; otherwise continue with the next command. Use a preceding check such as Check Chapter Flag. Its one parameter is a two-byte destination address in the event bank, which must point to the start of a command. Original command: JUMP_TRUE; native opcode 03.',
    0x04:'Read-only. Continue at the destination if the stored test result is False; otherwise continue with the next command. Use a preceding check such as Check Chapter Flag. Its one parameter is a two-byte destination address in the event bank, which must point to the start of a command. Original command: JUMP_FALSE; native opcode 04.'})

HELP['scripted_battle'] = (
    'Queue a scripted battle at the selected tile. The original scene has Gandolf attack Midir at Yngvi. '
    'Both units must be available when this runs. Changing the actor or target here leaves the separate battle script, '
    'its participant IDs, dialogue and subsequent Hide Unit command unchanged. Mismatches may disrupt the scene. '
    'Use the Scripted Battle Editor to update both sets of participants together. '
    'Action $0B and the battle pointer are locked.')
HELP['scripted_takeover'] = (
    'Queue an action at the selected tile without a target. The original scene uses DiMaggio at Yngvi '
    'after Set Location Takeover changes ownership. Edit ownership separately. The precise effect of action $06 '
    'is unverified. The action type and no-target value ($FFFF) are locked.')

def field_bits(command,index):
    if schema(command) in SCRIPTED_BATTLES:return ((1,0),(8,3),(0xff00,8))[index % 3]
    if command['opcode'] in (0x22,0x25):return {5:(15,0),6:(96,5),8:(16,4)}.get(index,(65535 if index==0 else 255,0))
    if command['opcode']==0x3b:return (63,0) if index==0 else (192,6)
    if command['opcode']==0x27:return {3:(7,0),5:(16,4)}.get(index,(65535 if index==0 else 255,0))
    if command['opcode']==0x23 and index==4:return (7,0)
    if command['opcode']==0x24:
        return {6:(7,0),8:(128,7),9:(15,0)}.get(index,(255 if index!=0 else 65535,0))
    return ((1 << (FIELDS.get(schema(command),[('',0,2,0,0)])[index][2]*8))-1,0)

def give_recipients(rom):
    return {**undeploy_options(rom),65535:'Event Unit Slot 1 (current event recipient)'}

def player_item_options(rom):
    from rom import character_modules
    field=next(f for f in character_modules()[0].fields if f.reference=='FE4 Player Equipment.txt')
    return {slot:name for slot,name in rom.field_options(field).items() if slot!=255}


def player_item_snapshot(rom):
    from item_expansion import enabled,table,read
    slots=enabled(rom,'slots');start=table(rom,'players')
    return start,bytes(slots),read(rom,start,max(slots,default=0))

TRANSITION_MODES={0:'Preserve live terrain / automatic reveal',1:'Reload terrain / automatic reveal',2:'Reload terrain / leave dark (separate fade-in)'}

def castle_context(rom,chapter):
    from objectives import catalogue as objective_catalogue
    records=objective_catalogue()['chapters'][chapter]['castles']
    at=0x6c760+chapter*3+rom.header
    pointer=bytes(rom.data[at:at+3]);cpu=int.from_bytes(pointer,'little');data=pc_address(cpu)+rom.header
    word=bytes(rom.data[data:data+2]);table=pc_address((cpu&0xff0000)|int.from_bytes(word,'little'))+rom.header
    count=rom.data[table]
    if count>64:raise ValueError('Unsupported chapter location count.')
    raw=bytes(rom.data[table:table+1+count*2])
    addresses={pc_address((cpu&0xff0000)|int.from_bytes(raw[1+i*2:3+i*2],'little')) for i in range(count)}
    names={};snapshot=[pointer,word,raw]
    for record in records:
        address=record['address'];at=address+rom.header
        entry=bytes(rom.data[at:at+8])
        if address not in addresses or len(entry)!=8 or entry[0]!=record['id'] or entry[2]!=0:
            raise ValueError('Castle location layout changed. Reload a supported chapter layout.')
        names[record['id']]=record['label'];snapshot.append(entry)
    return names,tuple(snapshot)

def permanent_flag_options(rom=None):
    from event_flags import GLOBAL,options
    defaults={int(key):name for key,name in catalogue().get('permanent_flags',{}).items()}
    return options(rom,GLOBAL,defaults) if rom else defaults

def undeploy_options(rom):
    from conversations import character_names
    return {key:name for key,name in character_names(rom).items() if 1<=key<=696}

def chapter_flag_options(chapter,rom=None):
    known=catalogue().get('chapter_flags',{}).get(str(chapter),{})
    from event_flags import symbols,words,options
    names={}
    if 0<=chapter<len(symbols()):
        for symbol,i in symbols()[chapter].items():
            names.setdefault(i,[]).append(words(symbol))
    defaults={i:known.get(str(i),' / '.join(names.get(i,())) or 'Unnamed flag') for i in range(80)}
    return options(rom,chapter,defaults) if rom else defaults

def temporary_options(rom,index):
    if index==0:return character_options(rom)
    return {4:{2:'Blue',4:'Red',6:'Green',8:'Yellow'},5:{0:'No',1:'Yes'}}.get(index,{})

def coordinate_move_options(rom,index):
    if index==0:return character_options(rom)
    return {6:{0:'Explicit start and destination',1:'Start from Event Unit Slot 1',2:'Destination from Event Unit Slot 2'},7:{2:'Blue',4:'Red',6:'Green',8:'Yellow'},8:{0:'No',1:'Yes'}}.get(index,{})

def deployment_options(rom,index,chapter=0):
    if index==0:return character_options(rom)
    factions={0:'Player',1:'Evans',2:'Yngvi',3:'Arvis'} if chapter==0 else {i:'Player' if i==0 else f'Faction slot {i}' for i in range(7)}
    return {1:factions,7:{2:'Blue',4:'Red',6:'Green'},8:{0:'No',1:'Yes'}}.get(index,{})

@lru_cache(maxsize=1)
def catalogue():return json.loads((DATA_DIR/'event_commands.json').read_text(encoding='utf-8'))

class EventCommands:
    def __init__(self,rom,index):
        self.rom=rom
        self.index=index
        from event_structure import decode as decode_script
        entries=catalogue()['entries']
        if index>=len(entries):
            from custom_events import extras,SPACE
            extra=extras(rom)
            if index-len(entries)>=len(extra):raise ValueError('Custom event is no longer available.')
            self.entry=extra[index-len(entries)]
            self.profile=self.entry['profile']
            start=self.profile['start']
            self.pointer=start.to_bytes(3,'little')
            self.snapshot=bytes(rom.data[rom.header+start:rom.header+start+SPACE])
        else:
            self.entry=entries[index]
            self.profile=self.entry['profile']
            at=0xfe8bf+self.entry['id']*3+rom.header;self.pointer=bytes(rom.data[at:at+3])
            if len(self.pointer)!=3:raise ValueError('Missing event pointer.')
            start=pc_address(int.from_bytes(self.pointer,'little'))
            if start==self.profile['start']:
                self.snapshot=checked(rom,self.profile)
            else:
                from event_storage import read
                self.entry,self.snapshot=read(rom,self.entry,start)
                self.profile=self.entry['profile']
        self.commands=decode_script(self.entry,self.snapshot)
        self.father_match_snapshot=None
        if any(schema(c)=='asm_father_match' for c in self.commands):
            start=FATHER_MATCH_ADDRESS+rom.header
            self.father_match_snapshot=bytes(rom.data[start:start+len(FATHER_MATCH_SIGNATURE)])
            normalized=bytearray(self.father_match_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_father_match']:
                normalized[offset:offset+size]=FATHER_MATCH_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=FATHER_MATCH_SIGNATURE:
                raise ValueError('Father-match talk routine differs from the verified code.')
        self.belhalla_state=None
        if any(schema(c)=='asm_belhalla_meteors' for c in self.commands):
            self.belhalla_state=belhalla_snapshot(rom)
        self.training_check_snapshot=None
        if any(schema(c)=='asm_training_check' for c in self.commands):
            start=TRAINING_CHECK_ADDRESS+rom.header
            self.training_check_snapshot=bytes(rom.data[start:start+len(TRAINING_CHECK_SIGNATURE)])
            normalized=bytearray(self.training_check_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_training_check']:
                normalized[offset:offset+size]=TRAINING_CHECK_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=TRAINING_CHECK_SIGNATURE:
                raise ValueError('Training eligibility routine differs from the verified code.')
        self.parent_talk_snapshot=None
        if any(schema(c)=='asm_parent_talk' for c in self.commands):
            start=DAUGHTER_TALK_ADDRESS+rom.header
            self.parent_talk_snapshot=bytes(rom.data[start:start+len(DAUGHTER_TALK_SIGNATURE)])
            normalized=bytearray(self.parent_talk_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_parent_talk']:
                normalized[offset:offset+size]=DAUGHTER_TALK_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=DAUGHTER_TALK_SIGNATURE:
                raise ValueError('Parent-based talk routine differs from the verified code.')
        self.candidate_talk_snapshot=None
        if any(schema(c)=='asm_candidate_talk' for c in self.commands):
            start=CANDIDATE_TALK_ADDRESS+rom.header
            self.candidate_talk_snapshot=bytes(rom.data[start:start+len(CANDIDATE_TALK_SIGNATURE)])
            normalized=bytearray(self.candidate_talk_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_candidate_talk']:
                normalized[offset:offset+size]=CANDIDATE_TALK_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=CANDIDATE_TALK_SIGNATURE:
                raise ValueError('Parent-based talk routine differs from the verified code.')
        self.warp_in_snapshot=None
        if any(schema(c)=='asm_warp_in' for c in self.commands):
            start=WARP_IN_ADDRESS+rom.header
            self.warp_in_snapshot=bytes(rom.data[start:start+len(WARP_IN_SIGNATURE)])
            normalized=bytearray(self.warp_in_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_warp_in']:
                normalized[offset:offset+size]=WARP_IN_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=WARP_IN_SIGNATURE:
                raise ValueError('Warp-in appearance routine differs from the verified code.')
        self.ch8_warp_states={}
        for key,(address,signature,_) in CH8_WARP_EFFECTS.items():
            if not any(schema(c)==key for c in self.commands):continue
            start=address+rom.header
            snapshot=bytes(rom.data[start:start+len(signature)])
            normalized=bytearray(snapshot)
            for _,offset,size,_,_ in FIELDS[key]:
                normalized[offset:offset+size]=signature[offset:offset+size]
            if bytes(normalized)!=signature:
                raise ValueError('Chapter 8 warp routine differs from the verified code.')
            self.ch8_warp_states[key]=snapshot
        self.warp_out_snapshot=None
        if any(schema(c)=='asm_warp_out' for c in self.commands):
            start=WARP_OUT_ADDRESS+rom.header
            self.warp_out_snapshot=bytes(rom.data[start:start+len(WARP_OUT_SIGNATURE)])
            normalized=bytearray(self.warp_out_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_warp_out']:
                normalized[offset:offset+size]=WARP_OUT_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=WARP_OUT_SIGNATURE:
                raise ValueError('Warp-in appearance routine differs from the verified code.')
        self.appearance_state=None
        self.appearance_character=None
        if any(schema(c)=='asm_appearance' for c in self.commands):
            self.appearance_state,self.appearance_character=appearance_snapshot(rom)
        self.alive_range_snapshot=None
        if any(schema(c)=='asm_alive_range' for c in self.commands):
            start=ALIVE_RANGE_ADDRESS+rom.header
            self.alive_range_snapshot=bytes(rom.data[start:start+len(ALIVE_RANGE_SIGNATURE)])
            normalized=bytearray(self.alive_range_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_alive_range']:
                normalized[offset:offset+size]=ALIVE_RANGE_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=ALIVE_RANGE_SIGNATURE:
                raise ValueError('Alive-range routine differs from the verified code.')
        self.stored_music_snapshot=None
        if any(schema(c)=='asm_stored_music' for c in self.commands):
            start=STORED_MUSIC_ADDRESS+rom.header
            self.stored_music_snapshot=bytes(rom.data[start:start+len(STORED_MUSIC_SIGNATURE)])
            normalized=self.stored_music_snapshot[:1]+STORED_MUSIC_SIGNATURE[1:3]+self.stored_music_snapshot[3:]
            if normalized!=STORED_MUSIC_SIGNATURE:
                raise ValueError('Stored phase-music routine differs from the verified code.')
        self.stat_position_snapshot=None
        if any(schema(c)=='asm_stat_position' for c in self.commands):
            start=STAT_POSITION_ADDRESS+rom.header
            self.stat_position_snapshot=bytes(rom.data[start:start+len(STAT_POSITION_SIGNATURE)])
            normalized=bytearray(self.stat_position_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_stat_position']:
                normalized[offset:offset+size]=STAT_POSITION_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=STAT_POSITION_SIGNATURE:
                raise ValueError('Fixed stat-gain display routine differs from the verified code.')
        self.ch9_stat_position_snapshot=None
        if any(schema(c)=='asm_ch9_stat_position' for c in self.commands):
            start=CH9_STAT_POSITION_ADDRESS+rom.header
            self.ch9_stat_position_snapshot=bytes(rom.data[start:start+len(CH9_STAT_POSITION_SIGNATURE)])
            normalized=bytearray(self.ch9_stat_position_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_ch9_stat_position']:
                normalized[offset:offset+size]=CH9_STAT_POSITION_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=CH9_STAT_POSITION_SIGNATURE:
                raise ValueError('Fixed stat-gain display routine differs from the verified code.')
        self.strength_stat_position_snapshot=None
        if any(schema(c)=='asm_strength_stat_position' for c in self.commands):
            start=STRENGTH_STAT_POSITION_ADDRESS+rom.header
            self.strength_stat_position_snapshot=bytes(rom.data[start:start+len(STRENGTH_STAT_POSITION_SIGNATURE)])
            normalized=bytearray(self.strength_stat_position_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_strength_stat_position']:
                normalized[offset:offset+size]=STRENGTH_STAT_POSITION_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=STRENGTH_STAT_POSITION_SIGNATURE:
                raise ValueError('Fixed stat-gain display routine differs from the verified code.')
        self.battle_round_states={}
        for key,(address,signature,_) in SCRIPTED_BATTLES.items():
            if not any(schema(c)==key for c in self.commands):continue
            start=address+rom.header
            snapshot=bytes(rom.data[start:start+len(signature)])
            normalized=bytearray(snapshot)
            for field_index,(_,offset,size,_,_) in enumerate(FIELDS[key]):
                mask,shift=field_bits({'opcode':0x45,'routine':key[4:]},field_index)
                raw=int.from_bytes(normalized[offset:offset+size],'little')
                reference=int.from_bytes(signature[offset:offset+size],'little')
                normalized[offset:offset+size]=((raw & ~mask) | (reference & mask)).to_bytes(size,'little')
            if bytes(normalized)!=signature:
                raise ValueError('Scripted battle routine differs from the verified code.')
            self.battle_round_states[key]=snapshot

        self.check_item_snapshot=None
        if any(schema(c)=='asm_check_item' for c in self.commands):
            start=CHECK_ITEM_ADDRESS+rom.header
            self.check_item_snapshot=bytes(rom.data[start:start+len(CHECK_ITEM_SIGNATURE)])
            normalized=bytearray(self.check_item_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_check_item']:
                normalized[offset:offset+size]=CHECK_ITEM_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=CHECK_ITEM_SIGNATURE:
                raise ValueError('Inventory-check routine differs from the verified code.')
        self.fallback_weapon_snapshot=None
        if any(schema(c)=='asm_fallback_weapon' for c in self.commands):
            start=FALLBACK_WEAPON_ADDRESS+rom.header
            self.fallback_weapon_snapshot=bytes(rom.data[start:start+len(FALLBACK_WEAPON_SIGNATURE)])
            normalized=bytearray(self.fallback_weapon_snapshot)
            for _,offset,size,_,_ in FIELDS['asm_fallback_weapon']:
                normalized[offset:offset+size]=FALLBACK_WEAPON_SIGNATURE[offset:offset+size]
            if bytes(normalized)!=FALLBACK_WEAPON_SIGNATURE:
                raise ValueError('Inventory-check routine differs from the verified code.')
        self.hide_snapshot=None
        if any(schema(c)=='asm_hide_unit' for c in self.commands):
            start=HIDE_UNIT_ADDRESS+rom.header
            self.hide_snapshot=bytes(rom.data[start:start+len(HIDE_UNIT_SIGNATURE)])
            normalized=self.hide_snapshot[:1]+b'\x00\x00'+self.hide_snapshot[3:]
            if normalized!=HIDE_UNIT_SIGNATURE:
                raise ValueError('Hide-unit routine code differs from the verified layout.')
        self.castle_snapshot=castle_context(rom,self.entry['chapter'])[1] if any(c['editable'] and schema(c) in ('set_unit_castle','set_unit_position','location_takeover') for c in self.commands) else None
        self.group_snapshot=bytes(rom.data[0x1c000+rom.header:0x20000+rom.header])
        self.item_snapshot=player_item_snapshot(rom)
    def dialogues(self):
        if not hasattr(self,'_dialogues'):
            try:self._dialogues=dialogue_options(self.rom)
            except ValueError:self._dialogues=[]
        return self._dialogues
    def values(self,index):
        command=self.commands[index];at=command['offset']
        if schema(command)=='asm_father_match':
            return [int.from_bytes(self.father_match_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_father_match']]
        if schema(command)=='asm_belhalla_meteors':
            return [int.from_bytes(self.belhalla_state[1][o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_belhalla_meteors']]
        if schema(command)=='asm_training_check':
            return [int.from_bytes(self.training_check_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_training_check']]
        if schema(command)=='asm_parent_talk':
            return [int.from_bytes(self.parent_talk_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_parent_talk']]
        if schema(command)=='asm_candidate_talk':
            return [int.from_bytes(self.candidate_talk_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_candidate_talk']]
        if schema(command)=='asm_warp_in':
            return [int.from_bytes(self.warp_in_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_warp_in']]
        if schema(command) in CH8_WARP_EFFECTS:
            return [int.from_bytes(self.ch8_warp_states[schema(command)][o:o+size],'little') for _,o,size,_,_ in FIELDS[schema(command)]]
        if schema(command)=='asm_warp_out':
            return [int.from_bytes(self.warp_out_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_warp_out']]
        if schema(command)=='asm_appearance':
            return [self.appearance_character]
        if schema(command)=='asm_alive_range':
            values=[int.from_bytes(self.alive_range_snapshot[o:o+size],'little') for _,o,size,_,_ in FIELDS['asm_alive_range']]
            values[2]-=1
            return values
        if schema(command)=='asm_stored_music':
            return [int.from_bytes(self.stored_music_snapshot[1:3],'little')]
        if schema(command)=='asm_stat_position':
            return [int.from_bytes(self.stat_position_snapshot[offset:offset+size],'little') for _,offset,size,_,_ in FIELDS['asm_stat_position']]
        if schema(command) in SCRIPTED_BATTLES:
            return [(int.from_bytes(self.battle_round_states[schema(command)][offset:offset+size],'little') & field_bits(command,i)[0]) >> field_bits(command,i)[1] for i,(_,offset,size,_,_) in enumerate(FIELDS[schema(command)])]
        if schema(command)=='asm_ch9_stat_position':
            return [int.from_bytes(self.ch9_stat_position_snapshot[offset:offset+size],'little') for _,offset,size,_,_ in FIELDS['asm_ch9_stat_position']]
        if schema(command)=='asm_strength_stat_position':
            return [int.from_bytes(self.strength_stat_position_snapshot[offset:offset+size],'little') for _,offset,size,_,_ in FIELDS['asm_strength_stat_position']]
        if schema(command)=='asm_check_item':
            return [int.from_bytes(self.check_item_snapshot[offset:offset+size],'little') for _,offset,size,_,_ in FIELDS['asm_check_item']]
        if schema(command)=='asm_fallback_weapon':
            return [int.from_bytes(self.fallback_weapon_snapshot[offset:offset+size],'little') for _,offset,size,_,_ in FIELDS['asm_fallback_weapon']]
        if schema(command)=='asm_hide_unit':
            return [int.from_bytes(self.hide_snapshot[1:3],'little')]
        values=[]
        for i,(_,offset,size,low,_) in enumerate(FIELDS.get(schema(command),[])):
            raw=self.snapshot[at+offset:at+offset+size]
            if low<0:
                values.append(int.from_bytes(raw,'little',signed=True))
            else:
                mask,shift=field_bits(command,i)
                values.append((int.from_bytes(raw,'little') & mask) >> shift)
        return values
    def describe(self,index):
        try:return self._describe(index)
        except (ValueError,KeyError,IndexError):return self.commands[index]['name'].replace('_',' ').title()+' (parameters unavailable)'
    def _describe(self,index):
        command=self.commands[index];fields=FIELDS.get(schema(command),[])
        values=self.values(index)
        if schema(command) in SCRIPTED_ACTIONS.values():
            names=undeploy_options(self.rom)
            actor,x,y=values[:3]
            target=' against '+names.get(values[3],str(values[3])) if len(values)==4 else ''
            return f"{command['name']} - {names.get(actor,str(actor))}{target} at ({x}, {y})"
        if schema(command)=='character_sprite':
            return 'Prepare character map sprite · '+character_options(self.rom).get(values[0],f'Character 0x{values[0]:04X}')
        if command['opcode']==0x3b:
            value=self.snapshot[command['offset']+1]
            return f'Map Transition (Event 3B) - ${value:02X}, fade interval {value & 63}'
        if schema(command)=='set_faction_hostility':
            relationship,slot_a,slot_b=values
            return f'Set Faction Hostility · Slot {slot_a} and Slot {slot_b} · '+FACTION_HOSTILITY.get(relationship,str(relationship))
        if schema(command)=='deploy_group_child':
            group,flag,original,replacement=values
            names=undeploy_options(self.rom)
            return (f'Deploy Unit Group Child · {unit_groups(self.rom).get(group,str(group))}'
                    f' · {names.get(original,str(original))} → {names.get(replacement,str(replacement))}'
                    f' if {permanent_flag_options(self.rom).get(flag,f"flag ${flag:02X}")}')
        if schema(command) in FACTION_GROUP_COMMANDS:
            slot,group=values
            name='Load Faction Group' if schema(command)=='load_faction_group' else 'Set Faction Group'
            label=faction_groups().get(group,f'Group ${group:02X}')
            return f'{name} · Slot {slot} · {label}'
        if schema(command)=='register_group_sprites':
            group=unit_groups(self.rom).get(values[0],str(values[0]))
            return 'Register Unit Group Map Sprites · '+group
        if schema(command)=='add_unit_stat':
            recipient=stat_recipients(self.rom).get(values[0],f'Character ${values[0]:02X}')
            stat=UNIT_STATS.get(values[1],f'Stat ${values[1]:02X}')
            return f'Add Unit Stat · {recipient} · {stat} +{values[2]}'
        if schema(command)=='change_unit_faction':
            recipient=give_recipients(self.rom).get(values[0],f'Character ${values[0]:04X}')
            target='Player (slot 0)' if values[1]==0 else f'Faction slot {values[1]}'
            return f'Change Unit’s Faction Slot · {recipient} → {target}'
        if schema(command) in ('add_unit_money','subtract_unit_money'):
            recipient=give_recipients(self.rom).get(values[0],f'Character ${values[0]:04X}')
            name='Add Unit Money' if schema(command)=='add_unit_money' else 'Subtract Unit Money'
            return f'{name} · {recipient} · {values[1]:,} gold'
        if schema(command)=='modify_love_points':
            female,male,amount=values
            women=undeploy_options(self.rom)
            men=give_recipients(self.rom)
            return f'Modify Love Points · {women.get(female,str(female))} / {men.get(male,str(male))} · {amount:+d}'
        if schema(command)=='send_inventory_supply':
            return 'Send Inventory to Supply · '+give_recipients(self.rom).get(values[0],f'Character ${values[0]:04X}')
        if schema(command) in ITEM_GRANT_COMMANDS:
            name={'give_item_equip':'Give Unit PID and Equip','give_item_forced':'Give Unit PID (Forced)'}.get(schema(command),'Give Player Item')
            return name+' - '+give_recipients(self.rom).get(values[0],f'Unknown recipient ${values[0]:04X}')+' / '+player_item_options(self.rom).get(values[1],f'Unknown PID ${values[1]:02X}')+f' [PID ${values[1]:02X}]'
        if schema(command) in ('set_permanent_flag',7):
            action='Set' if schema(command)=='set_permanent_flag' else 'Check'
            return f'{action} Permanent Flag {values[0]} - '+permanent_flag_options(self.rom).get(values[0],'Unknown flag')
        if schema(command) in (8,75,76):
            from events import CHAPTERS
            chapter,flag=values
            action={8:'Check Chapter Flag',75:'Set Flag if in Chapter',76:'Unset Flag if in Chapter'}[schema(command)]
            return f'{action} · {CHAPTERS[chapter]} · {flag} - '+chapter_flag_options(chapter,self.rom)[flag]
        if schema(command)=='asm_father_match':
            names=undeploy_options(self.rom)
            character,father,target=[names.get(value,str(value)) for value in values]
            return f'Set Talk Target if Father Matches · {character} → {target} · Father {father}'
        if schema(command)=='asm_belhalla_meteors':
            return 'Play Belhalla Mage Attack Sequence · 5 casters / 5 meteor waves'
        if schema(command)=='asm_training_check':
            names=undeploy_options(self.rom)
            return f'Check Two Units Ready for Training · {names.get(values[0],str(values[0]))} < Lv {values[1]} / {names.get(values[2],str(values[2]))} < Lv {values[3]}'
        if schema(command) in ('asm_parent_talk','asm_candidate_talk'):
            names=undeploy_options(self.rom)
            labels=[names.get(value,str(value)) for value in values]
            return f'Set Talk Target by Father · {labels[1]} · Father {labels[0]} · '+', '.join(labels[2:])
        if schema(command) in CH8_WARP_EFFECTS:
            return f'Play Cutscene Warp-{CH8_WARP_EFFECTS[schema(command)][2]} at Coordinates · {warp_in_classes(self.rom).get(values[0],str(values[0]))} · ({values[1]}, {values[2]})'
        if schema(command)=='asm_warp_out':
            return f'Play Cutscene Warp-Out at Coordinates · {warp_in_classes(self.rom).get(values[0],str(values[0]))} · ({values[1]}, {values[2]})'
        if schema(command)=='asm_warp_in':
            return f'Play Cutscene Warp-In Appearance · {warp_in_classes(self.rom).get(values[0],str(values[0]))} · ({values[1]}, {values[2]})'
        if schema(command)=='asm_appearance':
            action='Place' if command['routine']=='place_appearance' else 'Reveal'
            return action+' Scripted Appearance · '+undeploy_options(self.rom).get(values[0],str(values[0]))
        if schema(command)=='asm_alive_range':
            return f'Check Any Unit Alive in Generation Range · Faction {values[0]} · IDs {values[1]}–{values[2]}'
        if schema(command) in SCRIPTED_BATTLES:
            return command['name']+' · '+'; '.join(f'Slot {values[i]+1}: '+('Miss' if values[i+1] else f'Hit, {values[i+2]} displayed damage') for i in range(0,len(values),3))
        if schema(command) in ('asm_stat_position','asm_ch9_stat_position','asm_strength_stat_position'):
            return f'Show Event Stat Gains at Fixed Coordinates · ({values[0]}, {values[1]})'
        if schema(command)=='asm_fallback_weapon':
            return 'Give Fallback Weapon if No Usable Weapon · '+undeploy_options(self.rom).get(values[0],str(values[0]))+' / '+player_item_options(self.rom).get(values[1],str(values[1]))+f' [PID ${values[1]:02X}]'
        if schema(command)=='asm_check_item':
            return 'Check if '+undeploy_options(self.rom).get(values[0],str(values[0]))+' has '+check_item_options(self.rom).get(values[1],str(values[1]))
        if schema(command)=='asm_hide_unit':
            return 'Run ASM · Hide map deployment · '+undeploy_options(self.rom).get(values[0],str(values[0]))
        if schema(command)=='remove_area_restriction':
            return f'Remove Area Restriction · Area {values[0]}'
        if schema(command) in FACTION_AI_COMMANDS:
            name='Delete Faction’s AI' if schema(command)=='delete_faction_ai' else 'Revive Faction’s AI'
            return f'{name} · Faction slot {values[0]} · AI {values[1]}'
        if schema(command)=='location_takeover':
            slot,location=values
            label=castle_context(self.rom,self.entry['chapter'])[0].get(location,f'Location {location}')
            return f'Set Location Takeover · {label} → Faction slot {slot}'
        if schema(command)=='open_village':
            location=values[0]
            return 'Open Village · '+village_options(self.rom,self.entry['chapter']).get(location,f'Location {location}')
        if schema(command) in ('talk_unmarried','child_talk_target'):
            labels=[unmarried_options(self.rom,i).get(value,str(value)) for i,value in enumerate(values)]
            name='Set Child Talk Target' if schema(command)=='child_talk_target' else 'Set Talk Target if Unmarried'
            return f'{name} · {labels[0]} → {labels[1]} · Fallbacks {labels[2]} / {labels[3]}'
        if schema(command)=='set_unit_position':
            character,castle,x,y=values
            destination=f'Map ({x}, {y})' if castle==255 else castle_context(self.rom,self.entry['chapter'])[0].get(castle,f'Castle {castle}')
            return 'Set Unit Position · '+undeploy_options(self.rom).get(character,str(character))+' · '+destination
        if schema(command)=='replace_unit':
            names=undeploy_options(self.rom)
            return 'Replace Unit · '+names.get(values[0],str(values[0]))+' → '+names.get(values[1],str(values[1]))
        if schema(command)=='set_unit_castle':
            names=castle_context(self.rom,self.entry['chapter'])[0]
            return 'Set Unit in Castle - '+undeploy_options(self.rom).get(values[0],str(values[0]))+' / '+names.get(values[1],f'Unknown castle {values[1]}')
        if schema(command)=='remove_unit':
            return 'Remove Unit - '+undeploy_options(self.rom).get(values[0],f'Unknown character ${values[0]:04X}')
        if schema(command)=='undeploy_unit':
            return 'Undeploy Unit - '+undeploy_options(self.rom).get(values[0],f'Unknown character ${values[0]:04X}')
        if schema(command)=='deploy_group':
            return 'Deploy Unit Group - '+unit_groups(self.rom).get(values[0],f'Unknown group {values[0]}')
        if command['opcode']==0x23:
            return 'Load Unit by Group · '+unit_groups(self.rom).get(values[0],str(values[0]))+' / '+group_units(self.rom,values[0]).get(values[1],{}).get('label',f'Entry {values[1]}')+f' · Start {values[2]}, {values[3]} · Speed {values[4]}'
        if command['opcode']==0x42:
            names=character_options(self.rom)
            return 'Fill Event Unit Slot · '+names.get(values[0],f'Character ${values[0]:04X}')+f' → Slot {1 if values[1]==0 else 2}'
        if schema(command)=='talk_target':
            names=talk_options(self.rom,0);targets=talk_options(self.rom,1)
            return 'Set Talk Target · '+names.get(values[0],f'Character ${values[0]:02X}')+' → '+targets.get(values[1],f'Character ${values[1]:02X}')
        if command['opcode']==0x0d:
            pointer,color,duration=values
            name=CASTLE_NAMES.get(pointer,f'Text ${pointer:06X}')
            box=CASTLE_NAME_COLORS.get(color,f'Color ${color:02X}')
            return f'Castle Name · {name} · {box} · {duration} frames'
        if command['opcode'] in (0x0c,0x14):
            labels={o['pointer']:o['label'] for o in self.dialogues()}
            label=labels.get(values[0],f'Existing scene ${values[0]:06X}')
            if command['opcode']==0x14:
                mode=self.snapshot[command['offset']+5]
                return 'Dialogue with BG · '+label+' · '+BACKGROUNDS.get(values[1],f'Background {values[1]}')+f' · Type {mode} (read-only) · Fade {values[2]}'
            return 'Dialogue · '+label
        if audio_kind(command):
            return command['name'].replace('_',' ').title()+' · '+audio_options(command).get(values[0],f'Existing unknown ${values[0]:04X}')+f' (${values[0]:04X})'
        return command['name'].replace('_',' ').title()+(' · '+', '.join(f'{field[0]}: {value}' for field,value in zip(fields,values)) if fields else '')
    def write(self,updates):
        current=EventCommands(self.rom,self.index)
        if current.entry.get('settings')!=self.entry.get('settings'):
            raise ValueError('Trigger settings changed. Reload the event.')
        if current.pointer!=self.pointer or current.snapshot!=self.snapshot or current.hide_snapshot!=self.hide_snapshot or current.fallback_weapon_snapshot!=self.fallback_weapon_snapshot or current.check_item_snapshot!=self.check_item_snapshot or current.battle_round_states!=self.battle_round_states or current.strength_stat_position_snapshot!=self.strength_stat_position_snapshot or current.ch9_stat_position_snapshot!=self.ch9_stat_position_snapshot or current.stat_position_snapshot!=self.stat_position_snapshot or current.stored_music_snapshot!=self.stored_music_snapshot or current.alive_range_snapshot!=self.alive_range_snapshot or current.appearance_state!=self.appearance_state or current.ch8_warp_states!=self.ch8_warp_states or current.warp_out_snapshot!=self.warp_out_snapshot or current.warp_in_snapshot!=self.warp_in_snapshot or current.candidate_talk_snapshot!=self.candidate_talk_snapshot or current.parent_talk_snapshot!=self.parent_talk_snapshot or current.training_check_snapshot!=self.training_check_snapshot or current.belhalla_state!=self.belhalla_state or current.father_match_snapshot!=self.father_match_snapshot:
            raise ValueError('Event bytes changed while this editor was open. Reload before writing.')
        if any(type(i) is int and 0<=i<len(self.commands) and (self.commands[i]['opcode'] in (0x23,0x28) or schema(self.commands[i]) in ('deploy_group','register_group_sprites','deploy_group_child')) for i in updates) and current.group_snapshot!=self.group_snapshot:
            raise ValueError('Army deployment data changed. Reload before editing group loads.')
        if any(type(i) is int and 0<=i<len(self.commands) and schema(self.commands[i]) in (*ITEM_GRANT_COMMANDS,'asm_fallback_weapon') for i in updates) and current.item_snapshot!=self.item_snapshot:
            raise ValueError('Player item identities changed. Reload before editing item grants.')
        if any(type(i) is int and 0<=i<len(self.commands) and schema(self.commands[i]) in ('set_unit_castle','set_unit_position','location_takeover') for i in updates) and current.castle_snapshot!=self.castle_snapshot:
            raise ValueError('Castle data changed while this editor was open. Reload before writing.')
        edits={};details=[]
        appearance_changes={values[0] for index,values in updates.items()
                            if type(index) is int and 0<=index<len(self.commands)
                            and schema(self.commands[index])=='asm_appearance'
                            and len(values)==1 and type(values[0]) is int
                            and values[0]!=self.appearance_character}
        if len(appearance_changes)>1:
            raise ValueError('The shared appearance helpers must use the same character.')
        for index,values in updates.items():
            if type(index) is not int or not 0<=index<len(self.commands):raise ValueError('Unknown command selection.')
            command=self.commands[index];fields=FIELDS.get(schema(command))
            if not command['editable'] or fields is None:raise ValueError('This command is read-only.')
            if schema(command)=='character_sprite' and (len(values)!=1 or type(values[0]) is not int or values[0] not in character_options(self.rom)):
                raise ValueError('Choose a character with a valid map-sprite assignment.')
            if len(values)!=len(fields):raise ValueError('Incorrect command parameter count.')
            if schema(command)=='scripted_battle' and values[0]==values[3] and list(values)!=self.values(index):
                raise ValueError('Choose a different target for the scripted battle.')
            if schema(command) in ('deploy_group','register_group_sprites'):
                if type(values[0]) is not int or values[0] not in unit_groups(self.rom):raise ValueError('Choose a valid Army deployment group.')
                group_units(self.rom,values[0])
            if command['opcode'] in (0x23,0x28):
                if any(type(v) is not int for v in values):raise ValueError('Group load parameters must be whole numbers.')
                if values[0] not in unit_groups(self.rom) or values[1] not in group_units(self.rom,values[0]):raise ValueError('Choose a valid unit entry in the selected deployment group.')
            if command['opcode'] in (0x22,0x25) and all(type(v) is int for v in values):
                mode=values[6]
                explicit=values[3:5] if mode in (1,3) else values[1:3] if mode==2 else values[1:5]
                if mode!=self.values(index)[6] and any(not 0<=v<64 for v in explicit):raise ValueError('Set valid explicit coordinates (0-63) for the selected coordinate source.')
            if schema(command)=='set_unit_position' and values[1]==255:
                if any(value!=old for value,old in zip(values,self.values(index))) and any(type(v) is not int or not 0<=v<64 for v in values[2:]):
                    raise ValueError('Map coordinates must be 0–63.')
            if schema(command)=='replace_unit' and values[0]==values[1] and list(values)!=self.values(index):
                raise ValueError('Choose two different characters.')
            if schema(command)=='set_faction_hostility' and values[1]==values[2] and list(values)!=self.values(index):
                raise ValueError('Choose two distinct faction slots.')
            if schema(command)=='deploy_group_child' and list(values)!=self.values(index):
                units=group_units(self.rom,values[0])
                if values[2] not in {unit['character'] for unit in units.values() if unit['character']}:
                    raise ValueError('Choose an original character present in the selected Army group.')
            if schema(command)=='asm_alive_range' and all(type(v) is int for v in values) and values[1]>values[2]:
                raise ValueError('First generation ID must not exceed the last generation ID.')
            for field_index,((label,offset,size,low,high),value,old) in enumerate(zip(fields,values,self.values(index))):
                if type(value) is not int or (not low<=value<=high and value!=old):raise ValueError(f'{label} must be {low}–{high}.')
                if schema(command) in SCRIPTED_ACTIONS.values() and field_index in (0,3) and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed character for the scripted action.')
                if schema(command)=='asm_belhalla_meteors' and label.endswith('direction') and value!=old and value not in BELHALLA_DIRECTIONS:
                    raise ValueError('Choose direction code 0 or 4.')
                if schema(command)=='asm_father_match' and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed character.')
                if schema(command)=='asm_training_check' and field_index in (0,2) and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed training character.')
                if schema(command) in ('asm_parent_talk','asm_candidate_talk') and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed character.')
                if schema(command) in ('asm_warp_in','asm_warp_out','asm_ch8_warp_in','asm_ch8_warp_out') and field_index==0 and value!=old and value not in warp_in_classes(self.rom):
                    raise ValueError('Choose a listed sprite class.')
                if schema(command)=='asm_appearance' and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a named character for the appearance.')
                if schema(command)=='asm_fallback_weapon' and value!=old and value not in (undeploy_options(self.rom) if field_index==0 else player_item_options(self.rom)):
                    raise ValueError('Choose a listed character or player-item slot.')
                if schema(command)=='asm_check_item' and value!=old and value not in (undeploy_options(self.rom) if field_index==0 else check_item_options(self.rom)):
                    raise ValueError('Choose a listed character and item type.')
                if schema(command)=='asm_hide_unit' and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a named character to hide.')
                if schema(command)=='location_takeover' and field_index==1 and value!=old and value not in castle_context(self.rom,self.entry['chapter'])[0]:
                    raise ValueError('Choose a castle location in this chapter.')
                if schema(command)=='open_village' and value!=old and value not in village_options(self.rom,self.entry['chapter']):
                    raise ValueError('Choose a verified village in this chapter.')
                if schema(command) in ('talk_unmarried','child_talk_target') and value!=old and value not in unmarried_options(self.rom,field_index):
                    raise ValueError('Choose a named byte-sized character or None for a fallback.')
                if schema(command)=='set_unit_position' and value!=old:
                    if field_index==0 and value not in undeploy_options(self.rom):
                        raise ValueError('Choose a listed character.')
                    if field_index==1 and value!=255 and value not in castle_context(self.rom,self.entry['chapter'])[0]:
                        raise ValueError('Choose a castle in this chapter or Map position.')
                if schema(command)=='replace_unit' and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed character.')
                if schema(command)=='set_unit_castle' and value!=old and value not in (undeploy_options(self.rom) if field_index==0 else castle_context(self.rom,self.entry['chapter'])[0]):
                    raise ValueError(f'{label}: choose a listed character or castle in this chapter.')
                if command['opcode']==0x44 and field_index==2 and value!=old and value!=65535 and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed character or Any character.')
                if schema(command) in FACTION_GROUP_COMMANDS and field_index==1 and value!=old and value not in faction_groups():
                    raise ValueError('Choose a listed faction group.')
                if schema(command)=='deploy_group_child' and value!=old:
                    if field_index==1 and value not in permanent_flag_options():
                        raise ValueError('Choose a named permanent flag.')
                    if field_index==3 and value not in undeploy_options(self.rom):
                        raise ValueError('Choose a listed replacement character.')
                if schema(command)=='add_unit_stat' and field_index==0 and value!=old and value not in stat_recipients(self.rom):
                    raise ValueError('Choose a listed recipient or Event Unit Slot 1.')
                if schema(command) in ('add_unit_money','subtract_unit_money','change_unit_faction','send_inventory_supply') and field_index==0 and value!=old and value not in give_recipients(self.rom):
                    raise ValueError('Choose a listed recipient or Event Unit Slot 1.')
                if schema(command)=='modify_love_points' and field_index<2 and value!=old:
                    choices=undeploy_options(self.rom) if field_index==0 else give_recipients(self.rom)
                    if value not in choices:
                        raise ValueError('Choose a listed character or Event Unit Slot 1 for the male.')
                if schema(command) in ITEM_GRANT_COMMANDS and value!=old and value not in (give_recipients(self.rom) if field_index==0 else player_item_options(self.rom)):
                    raise ValueError(f'{label}: choose a listed recipient or persistent item slot.')
                if command['opcode'] in (0x22,0x25) and value!=old and coordinate_move_options(self.rom,field_index) and value not in coordinate_move_options(self.rom,field_index):
                    raise ValueError(f'{label}: choose a listed option.')
                if command['opcode']==0x27 and value!=old and temporary_options(self.rom,field_index) and value not in temporary_options(self.rom,field_index):
                    raise ValueError(f'{label}: choose a listed option.')
                if command['opcode']==0x3b and field_index==1 and value!=old and value not in TRANSITION_MODES:
                    raise ValueError('Choose a verified transition mode.')
                if schema(command) in ('set_permanent_flag',0x07) and value!=old and value not in permanent_flag_options():
                    raise ValueError('Choose a named permanent flag. Existing unknown flags may be preserved.')
                if schema(command) in ('undeploy_unit','remove_unit') and value!=old and value not in undeploy_options(self.rom):
                    raise ValueError('Choose a listed character.')
                if command['opcode']==0x42 and field_index==0 and value!=old and value not in character_options(self.rom):
                    raise ValueError('Choose a character with a valid unit assignment.')
                if command['opcode']==0x0d and field_index==0 and value!=old:
                    if value not in CASTLE_NAMES or pc_address(value)+self.rom.header>=len(self.rom.data):
                        raise ValueError('Name text: choose a listed castle banner.')
                if command['opcode']==0x14 and field_index==1 and value!=old and value not in BACKGROUNDS:
                    raise ValueError('Choose a listed dialogue background.')
                if schema(command)=='talk_target' and value!=old and value not in talk_options(self.rom,field_index):
                    raise ValueError(f'{label}: choose a named character with a one-byte ID.')
                if command['opcode']==0x24 and deployment_options(self.rom,field_index,self.entry['chapter']) and value!=old and value not in deployment_options(self.rom,field_index,self.entry['chapter']):
                    raise ValueError(f'{label}: choose a listed option.')
                if command['opcode'] in (0x0c,0x14) and field_index==0 and value!=old and value not in {o['pointer'] for o in self.dialogues()}:
                    raise ValueError('Dialogue scene: choose a supported scene from Find dialogue.')
                if field_index==0 and (command.get('shared_scene') or
                        ('growth' in self.entry and command['opcode'] in (12,20) and value!=old)):
                    from scripted_battle import private
                    if private(value):raise ValueError('Choose a non-private dialogue for this inserted command.')
                if value!=old and audio_kind(command) and value not in audio_options(command):
                    raise ValueError(f'{label}: choose an ID from the audio catalogue. Existing unknown values may be kept unchanged.')
                if value!=old:
                    if schema(command)=='asm_appearance':
                        for operand in APPEARANCE_CHARACTER_ADDRESSES:
                            edits[operand+self.rom.header]=value.to_bytes(2,'little')
                        details.append(f'Appearance character {old} → {value} in placement and reveal helpers')
                        continue
                    address=(FATHER_MATCH_ADDRESS if schema(command)=='asm_father_match' else BELHALLA_ADDRESS if schema(command)=='asm_belhalla_meteors' else TRAINING_CHECK_ADDRESS if schema(command)=='asm_training_check' else CANDIDATE_TALK_ADDRESS if schema(command)=='asm_candidate_talk' else DAUGHTER_TALK_ADDRESS if schema(command)=='asm_parent_talk' else CH8_WARP_EFFECTS[schema(command)][0] if schema(command) in CH8_WARP_EFFECTS else WARP_OUT_ADDRESS if schema(command)=='asm_warp_out' else WARP_IN_ADDRESS if schema(command)=='asm_warp_in' else ALIVE_RANGE_ADDRESS if schema(command)=='asm_alive_range' else STORED_MUSIC_ADDRESS if schema(command)=='asm_stored_music' else SCRIPTED_BATTLES[schema(command)][0] if schema(command) in SCRIPTED_BATTLES else STRENGTH_STAT_POSITION_ADDRESS if schema(command)=='asm_strength_stat_position' else CH9_STAT_POSITION_ADDRESS if schema(command)=='asm_ch9_stat_position' else STAT_POSITION_ADDRESS if schema(command)=='asm_stat_position' else FALLBACK_WEAPON_ADDRESS if schema(command)=='asm_fallback_weapon' else CHECK_ITEM_ADDRESS if schema(command)=='asm_check_item' else HIDE_UNIT_ADDRESS if schema(command)=='asm_hide_unit' else self.profile['start']+command['offset'])+offset+self.rom.header
                    encoded_value=value+1 if schema(command)=='asm_alive_range' and field_index==2 else value
                    mask,shift=field_bits(command,field_index)
                    previous=int.from_bytes(edits.get(address,self.rom.data[address:address+size]),'little')
                    edits[address]=((previous & ~mask) | ((encoded_value << shift) & mask)).to_bytes(size,'little')
                    details.append(f'Command {index+1}: {label} {old} → {value}')
        # Validate the entire draft before touching memory; only write the selected operands.
        for address,data in edits.items():self.rom.data[address:address+len(data)]=data
        if edits and 'custom' in self.entry:
            from custom_events import reseal
            reseal(self.rom)
        if edits and 'growth' in self.entry:
            from event_storage import reseal
            reseal(self.rom.data,self.rom.header,self.entry)
        return details


def dialogue_options(rom):
    from dialogue import catalogue as scenes,Dialogue,readable,check_profile
    check_profile(rom)
    result=[]
    for entry in scenes()['entries']:
        try:model=Dialogue(rom,entry)
        except ValueError:continue
        result.append(dict(entry=entry,pointer=int.from_bytes(model.pointer,'little'),label=entry['group']+' · '+entry['label'],text=readable(model.text)))
    return result


def talk_options(rom,index):
    from conversations import character_names
    result={value:name for value,name in character_names(rom).items() if 1<=value<=255}
    if index==1:result={0:'None (clear talk target)',**result}
    return result


def unit_groups(rom):
    metadata=json.loads((DATA_DIR/'army_groups.json').read_text(encoding='utf-8'))
    return {i:('Prologue' if e['chapter']==0 else 'Final Chapter' if e['chapter']==11 else f"Chapter {e['chapter']}")+' / '+e['group'] for i,e in enumerate(metadata)}

def group_units(rom,group):
    from conversations import character_names
    groups=unit_groups(rom)
    if type(group) is not int or group not in groups:raise ValueError('Unknown deployment group.')
    base=0x1c000+rom.header
    offsets=[int.from_bytes(rom.data[base+i*2:base+i*2+2],'little') for i in groups]
    offset=offsets[group]
    if offset<len(groups)*2 or offset>=0x4000 or (offset-116)%8:raise ValueError('Invalid army deployment pointer.')
    end=min([v for v in offsets if v>offset]+[0x4000])
    if group==57:end=min(end,offset+13*8)
    names=character_names(rom);result={};terminated=False
    for pos in range(offset,end-7,8):
        raw=rom.data[base+pos:base+pos+8];character=int.from_bytes(raw[:2],'little')
        if character==65535:terminated=True;break
        entry=len(result)+1
        result[entry]=dict(label=f"{entry}: "+names.get(character,f'Character ${character:04X}'),character=character,x=raw[2],y=raw[3],leader=bool(raw[4]),ai=raw[5],faction=raw[6],formation=raw[7])
    if not terminated and group!=57:raise ValueError('Army deployment group has no valid end marker.')
    return result
