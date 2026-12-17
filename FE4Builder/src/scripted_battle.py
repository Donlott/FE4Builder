"""Fixed-size Prologue siege battle at B1/82B7."""
from dataclasses import dataclass
from event_commands import EventCommands, catalogue, schema, undeploy_options
from dialogue import decode, readable
from portraits import pc_address
from dialogue_storage import REGIONS

ADDRESS = 0x3182B7
# The slot high byte, reserved byte, and terminator remain part of the event hash.
BATTLE_MASKS = ((ADDRESS, 3), (ADDRESS+4, 2), (ADDRESS+7, 7))


@dataclass(frozen=True)
class Battle:
    attacker: int
    defender: int
    slot: int
    opening: int
    secondary: int
    flags: int

    @property
    def fatal(self):
        return self.flags & 10 == 10


def preview(rom, pointer):
    if not pointer:
        return 'None'
    try:
        at = pc_address(pointer)
        if 0x400000 <= at < 0x7e0000:
            return readable(decode(rom.data, at+rom.header)[0])
    except (IndexError, ValueError):
        pass
    return None


def private(pointer):
    if not pointer:
        return False
    try:
        at = pc_address(pointer)
    except ValueError:
        return False
    return any(base <= at < base+size for base,size in REGIONS)


class ScriptedBattle:
    def __init__(self, rom):
        self.rom = rom
        index = next(i for i,e in enumerate(catalogue()['entries'])
                     if e['label']=='Prologue Edain Abduction')
        self.event = EventCommands(rom,index)
        self.index = next(i for i,c in enumerate(self.event.commands) if schema(c)=='scripted_battle')
        self.actor,self.x,self.y,self.target = self.event.values(self.index)
        self.hidden = int.from_bytes(self.event.hide_snapshot[1:3],'little')
        self.names = undeploy_options(rom)
        at = ADDRESS + rom.header
        data = rom.data[at:at+16]
        def word(i,n=2):
            return int.from_bytes(data[i:i+n],'little')
        self.original = Battle(word(4), word(0), word(2), word(7,3), word(10,3), data[13])
        if data[13] & 0xf0 or data[14:] != b'\xff\xff':
            raise ValueError('Unsupported scripted attack flags or battle length.')

    def choices(self):
        # Private scenes can move when edited. Never create an untracked alias.
        return [row for row in self.event.dialogues() if not private(row['pointer'])]

    def warnings(self,b):
        lines = []
        if (self.actor,self.target)!=(b.attacker,b.defender):
            lines.append('Saving also sets the event actor and target to these participants. Both must be deployed.')
        if b.attacker!=77 or b.defender!=7:
            lines.append('Other scenes and dialogue still refer to the original characters.')
        if not b.fatal or b.defender!=self.hidden or not b.flags & 1:
            lines.append(f'The next Hide Unit command still hides {self.names.get(self.hidden,self.hidden)}, even if alive.')
        if not b.flags & 1:
            lines.append('The defender needs a weapon in range. Defeating the original attacker may disrupt later events.')
        for label,ptr in [('Opening',b.opening),('Secondary',b.secondary)]:
            if preview(self.rom,ptr) is None:
                lines.append(f'{label} dialogue ${ptr:06X} is unreadable. Clear or replace it to avoid garbled text.')
        return lines

    def write(self,b):
        if any(type(value) is not int for value in (b.attacker,b.defender,b.slot,b.flags,b.opening,b.secondary)):
            raise ValueError('Battle fields must be whole numbers.')
        if b.attacker not in self.names or b.defender not in self.names or b.attacker==b.defender:
            raise ValueError('Choose two different characters.')
        if not 1<=b.slot<=7 or not 0<=b.flags<=15:
            raise ValueError('Choose inventory slot 1-7 and supported attack flags.')
        old = self.original
        for ptr,previous in ((b.opening,old.opening),(b.secondary,old.secondary)):
            if ptr==previous:
                continue
            if private(previous):
                raise ValueError('This dialogue has a private allocation. Edit its text in the Dialogue Editor.')
            if ptr and not any(o['pointer']==ptr for o in self.choices()):
                raise ValueError('Choose a listed dialogue or None.')
            if ptr and preview(self.rom,ptr) is None:
                raise ValueError('Selected dialogue is unreadable.')
        if not b.fatal and preview(self.rom,b.secondary) is None:
            raise ValueError('Clear or replace the invalid secondary dialogue for a surviving target.')
        # EventCommands verifies the entire snapshot, including the embedded battle.
        details = self.event.write({self.index:[b.attacker,self.x,self.y,b.defender]})
        at = ADDRESS+self.rom.header
        for label,offset,size in [('defender',0,2),('slot',2,1),('attacker',4,2),
                                  ('opening',7,3),('secondary',10,3),('flags',13,1)]:
            value = getattr(b,label)
            if value!=getattr(old,label):
                self.rom.data[at+offset:at+offset+size] = value.to_bytes(size,'little')
                details.append(f'Battle {label}: {getattr(old,label)} -> {value}')
        return details
