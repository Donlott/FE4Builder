# Event command reference

FE4Builder recognizes **140 command types** across 557 scripts (12,128 command occurrences). 83 types have editing controls. The rest are read-only.

Find a task below or search by command name, opcode or event label. Each entry gives one example you can open in Maps & Events → Event Editor. Counts refer to script entries, regardless of how often they run in game.

Function | Types | Editable | Read-only
---|---:|---:|---:
[Script flow and timing](#script-flow-and-timing) | 7 | 1 | 6
[Flags and chapter progress](#flags-and-chapter-progress) | 7 | 6 | 1
[Camera and screen transitions](#camera-and-screen-transitions) | 8 | 7 | 1
[Music and sound](#music-and-sound) | 6 | 4 | 2
[Dialogue and relationships](#dialogue-and-relationships) | 9 | 9 | 0
[Unit loading and deployment](#unit-loading-and-deployment) | 12 | 11 | 1
[Unit slots and movement](#unit-slots-and-movement) | 8 | 5 | 3
[Sprites and appearances](#sprites-and-appearances) | 13 | 7 | 6
[Factions and AI](#factions-and-ai) | 8 | 7 | 1
[Castles and map changes](#castles-and-map-changes) | 9 | 6 | 3
[Items and money](#items-and-money) | 10 | 8 | 2
[Stats and results](#stats-and-results) | 6 | 4 | 2
[Scripted battles and effects](#scripted-battles-and-effects) | 11 | 8 | 3
[Epilogue scenes](#epilogue-scenes) | 26 | 0 | 26

## Reading the entries

Each Run ASM routine and Run Event Condition operation has its own entry. Set Scripted Action has two variants. Editable fields are the controls exposed by the editor. Other operands can remain locked. Read-only commands can still use parameters or depend on earlier commands.

The catalogue covers the bundled chapter scripts. Custom routines and chapter trigger tables are outside this list. The editor checks the ROM layout before allowing changes. Shared routine edits can affect several events.

For a stat reward, start with **Clear Battle Data**, then **Add Unit Stat**, then **Show Event Stat Gains**. For conditional dialogue, check a flag before **Jump If True** or **Jump If False**. Check the existing destination before changing the test.

## Script flow and timing

### End Event

`FF FF` · 559 uses · Example **Prologue Opening**

**Read-only**

Read-only, no parameters. End this event script and return control to the event engine. This is the two-byte terminator FF FF; it does not by itself end the chapter or choose an objective, dialogue or music track.

### Event Dummy

`FE FE` · 1 use · Example **Prologue Opening**

**Read-only**

Read-only, no parameters. This marker is passed over during normal playback. When the player presses Start to skip the preceding sequence, the event resumes at the command after this marker. Native marker: FE FE.

### Go To

`$02` · 93 uses · Example **Prologue Opening**

**Read-only**

Read-only. Continue at the destination regardless of the previous test result. This skips or repeats part of a script; it is not an Else command and does not return automatically. Its one parameter is a two-byte destination address in the event bank, which must point to the start of a command. Original command: JUMP; native opcode 02.

### Jump If False

`$04` · 78 uses · Example **Chapter01Ending**

**Read-only**

Read-only. Continue at the destination if the stored test result is False; otherwise continue with the next command. Use a preceding check such as Check Chapter Flag. Its one parameter is a two-byte destination address in the event bank, which must point to the start of a command. Original command: JUMP_FALSE; native opcode 04.

### Jump If True

`$03` · 84 uses · Example **Prologue Sigurd Arvis Talk**

**Read-only**

Read-only. Continue at the destination if the stored test result is True; otherwise continue with the next command. Use a preceding check such as Check Chapter Flag. Its one parameter is a two-byte destination address in the event bank, which must point to the start of a command. Original command: JUMP_TRUE; native opcode 03.

### Pause

`$34` · 1283 uses · Example **Prologue Opening**

**Editable** — Pause ticks

Delay before the next command, in event timer ticks. This does not change dialogue waits or movement timing.

### Yield

`$FD` · 3406 uses · Example **Prologue Opening**

**Read-only**

Read-only, no parameters. Yield ends the current event-processing pass and resumes at the following command on a later update, normally the next frame when the event engine is ready. It gives other game systems time to update. It is not a fixed-duration pause or a wait for a particular animation, movement or dialogue to finish.

## Flags and chapter progress

### Check Chapter Flag

`$08` · 95 uses · Example **Prologue Sigurd Arvis Talk**

**Editable** — Chapter, Event flag

Check whether the selected chapter-local event flag is ON and store True or False for a later Jump If True / Jump If False. This reads the flag without changing it. Parameters: chapter ID and flag ID (0-79). Select the chapter in which this event runs: if that chapter is unavailable, the native handler leaves the previous test result unchanged rather than returning False. Another test can overwrite the result before a jump uses it. Example: the Prologue Sigurd/Arvis conversation checks whether Azelle died to select its dialogue. Original command: TEST_FLAG_IN_CHAPTER_SET; native opcode 08.

### Check Permanent Flag

`$07` · 52 uses · Example **Chapter04Opening**

**Editable** — Permanent flag

Read the selected permanent flag and store whether it is set for Jump If True or Jump If False. Another test can overwrite the result. Native opcode 07.

### Remove Chapter Struct

`Run Event Condition $4A / $34` · 15 uses · Example **Prologue Ending**

**Editable** — Chapter

Remove the selected chapter’s active event record from RAM, including its temporary event flags. This is chapter-end cleanup, not deletion of chapter data from the ROM. If the chapter record is absent, no record is removed. Use the chapter being finished; removing its state before later flag checks can break event sequencing. This does not itself load the next chapter. Parameter: one-byte chapter ID. Native instruction: 4A 34.

### Save Chapter Turncount

`Run Event Condition $4A / $78` · 15 uses · Example **Prologue Ending**

**Read-only**

Read-only, no parameters. Record the current turn count in the current chapter’s history, then set the active turn counter to FFFF and perform chapter-completion bookkeeping, including clearing the unit/terrain window processes. In Chapters 5 and Final it also accumulates the living player-unit count. This does not write a save slot or take a chapter ID. Keep it at the intended end-of-chapter point. Native instruction: 4A 78.

### Set Flag If In Chapter

`$4B` · 52 uses · Example **Prologue Evans Spawn**

**Editable** — Chapter, Event flag

Turn ON the selected chapter-local event flag only if that chapter is active; otherwise continue without changing flags. Flags are switches read by other events, not direct terrain or unit actions. A later map-update command may be needed. IDs 0-79 are implemented by the native handler. Names describe reference-ROM uses, not guaranteed behavior in a custom ROM.

### Set Permanent Flag

`Run Event Condition $4A / $36` · 18 uses · Example **Prologue Quan Died**

**Editable** — Permanent flag

Turn ON a global story/progression flag that persists across chapters. This command only sets the flag: it does not itself kill, deploy, undeploy or recruit a unit. Other game logic determines its effects, including later chapters. Permanent means persistent, not irreversible; Unset Permanent Flag can clear it. Names reflect the reference ROM and may have different uses in custom events. Native instruction: 4A 36 followed by one flag byte.

### Unset Flag If In Chapter

`$4C` · 18 uses · Example **Prologue Evans Spawn**

**Editable** — Chapter, Event flag

Turn OFF the selected chapter-local event flag only if that chapter is active; otherwise continue without changing flags. Clearing a flag does not directly replay events or change terrain. IDs 0-79 are implemented by the native handler. Names describe reference-ROM uses, not guaranteed behavior in a custom ROM.

## Camera and screen transitions

### Fade In By Timer

`$46` · 23 uses · Example **Prologue Opening**

**Editable** — Fade timing

Native fade-in timing parameter (1–255). This is not a duration in seconds; test the transition in-game.

### Fade Out By Timer

`$47` · 76 uses · Example **Prologue Opening**

**Editable** — Fade timing

Native fade-out timing parameter (1–255). This is not a duration in seconds; test the transition in-game.

### Map Scroll

`$40` · 149 uses · Example **Prologue Quan Group Spawn**

**Editable** — Camera X, Camera Y, Scroll speed

Pan the camera smoothly to X/Y (0–63), measured in map tiles at the upper-left of the screen. Scroll speed accepts 1–255; larger values move faster. Zero is rejected because it cannot advance the scroll. Units and terrain stay in place. Keep the destination within the chapter camera area and test the scene in-game.

### Map Scroll To Event Unit Slot 1

`$41` · 80 uses · Example **Chapter01Eldigan Retreat**

**Editable** — Scroll speed

Pan toward the X/Y already stored in Event Unit Slot 1. Speed is in pixels per update. The scroll is skipped if either coordinate is FFFF. Native opcode 41.

### Map Transition (Event 3B)

`$3B` · 26 uses · Example **Prologue Opening**

**Editable** — Fade interval, Transition mode

Map Transition (legacy name: Event 3B), opcode 3B, has one packed parameter byte. Bits 0-5 specify the fade interval: larger values fade more slowly. Zero is not instant; a visible-screen test took about 64 seconds to reach black. Bit 40 selects additional map setup; tests confirm it reloads terrain from ROM rather than preserving live terrain edits. Prologue tests preserved already-applied bridge changes through the active map-change record, ruined/closed villages, castle ownership and tested deployment state. Unrecorded terrain edits can be lost. Chapter 6 tests also preserved a ruined village and existing castle guard state. Finish temporary sprite routes at End before this transition: moving or merely halted routes stalled a later movement wait in tests. Yield for dialogue completion before transitioning: overlapping dialogue with leave-dark mode stalled in tests. Camera setup may recenter the view. Chapter 1 recorded forest changes and three repeated transitions also passed. Untested chapters and side effects remain under investigation. Bit 80 takes precedence over bit 40, suppresses automatic fade-in and lets the event continue while dark; use a separate fade-in to reveal the scene. Existing zero values can be intentional when the screen is already dark. It does not replace Update Location and Map Change Events: changed bridge flags needed that separate command in tests. No unit or map tile is selected by this parameter.

### Scripted Map Scroll

`$3F` · 13 uses · Example **Prologue Opening**

**Editable** — Initial scroll speed

Scroll the camera along a direction/distance route beginning at its position when this command executes. Initial speed is pixels per update (1-255); route steps may change it. Edit camera route creates a private copy for this caller and preserves the old route and other callers. The route pointer is managed by the route editor. Directions, tile counts, speed changes and End are supported. Existing $12 records are preserve-only: the source calls them MAP_PAUSE, but the native camera decoder handles them as no-direction distance, not normal timed pauses. Do not insert unit movement Halt/Face/Wait commands into camera routes. Native opcode: 3F.

### Set Camera Position

`$3A` · 56 uses · Example **Prologue Opening**

**Editable** — Camera X, Camera Y

Move the camera to these map coordinates (0–63). This changes the camera only; units and terrain stay in place.

### Set Camera To Event Unit Slot 1

`$39` · 19 uses · Example **Prologue Yngvi Seized**

**Read-only**

Read-only, no parameters. Use Event Unit Slot 1’s stored coordinates as the map cursor/camera focus. The native handler updates cursor offsets relative to the current view, rather than directly writing camera scroll coordinates. If either stored coordinate is invalid, nothing happens. Fill Slot 1 first. There is no separate Slot 2 counterpart in the standard event command set.

## Music and sound

### Play SFX Byte

`$11` · 6 uses · Example **Prologue Evans Spawn**

**Editable** — Byte sound effect

Choose an observed byte sound effect. Preview audio auditions the selected draft using the same sound-driver queue.

### Play SFX Word

`$12` · 902 uses · Example **Prologue Opening**

**Editable** — Word sound command

Choose an observed full word sound-driver command. Some control fading/volume rather than play an effect; preview can include background music. The full 16-bit word is preserved.

### Play Song

`$0E` · 375 uses · Example **Prologue Quan Group Spawn**

**Editable** — Music track

Choose the music played by this existing command. Preview audio auditions the selected draft without saving it.

### Restore Phase Music

`$13` · 298 uses · Example **Prologue Quan Group Spawn**

**Read-only**

Read-only, no parameters. Restore the map music stored for the current phase after an event temporarily plays another song. The stored phase track can reflect the chapter, active faction or victory situation; this does not simply restore the last song played. Use Play Song to select a specific track.

### Restore Phase Music on Player Phase

`Run ASM $45 / restore_player_phase_music` · 2 uses · Example **Chapter Final Julius Died**

**Read-only**

Restore the stored phase music when the active faction is the player (slot 0). During another faction’s phase, return immediately. Uses the same restoration setup as Restore Phase Music. The track comes from current game state. This routine has no additional parameters. Native routine B1/E8BD.

### Set Stored Phase Music

`Run ASM $45 / stored_music` · 2 uses · Example **Chapter05Ethlyn Died**

**Editable** — Music track

Set the stored phase-music track used by a later Restore Phase Music command. This routine writes the stored track without immediately requesting playback. The selector edits the shared native routine used by two Chapter 5 events, originally Army of Thracia. Both callers use the selected song. Native routine 9D/C421.

## Dialogue and relationships

### Dialogue

`$0C` · 409 uses · Example **Prologue Quan Group Spawn**

**Editable** — Dialogue scene

Choose a dialogue by chapter, scene name or text using Find dialogue. This replaces only the existing command’s 3-byte pointer. Open in Dialogue Editor edits the text used by this command; settle pending event changes first. Dialogue controls portraits, speakers and pauses inside its own script.

### Dialogue With BG

`$14` · 204 uses · Example **Prologue Opening**

**Editable** — Dialogue scene, Background, Fade timing

Play a dialogue scene against the selected background. Find dialogue searches scene names and text; Open in Dialogue Editor edits this command’s text reference. Fade timing is the native transition parameter, not seconds. Dialogue Type is shown read-only and preserved because its presentation modes are not fully verified. Test the complete scene in-game.

### Modify Love Points

`Run Event Condition $4A / $60` · 51 uses · Example **Chapter04Erinys Silvia Adjacent**

**Editable** — Female character, Male character, Love point change

Adjust love points for the selected female and male characters. Enter a signed change from -128 to +127. Deductions stop at zero. Reaching 500 makes the pair lovers. The female must be unmarried and the pair must have a valid love-data entry. The male may use Event Unit Slot 1 if filled earlier. Character names alone do not guarantee a compatible pairing. Native instruction 4A 60.

### Set Child Talk Target

`Run Event Condition $4A / $6A` · 15 uses · Example **Chapter06Opening**

**Editable** — Primary initiator, Primary target, Fallback initiator, Fallback target

Set a directional talk target using the first existing primary or fallback on each side. Each side is resolved independently. None disables a fallback. This command works regardless of marriage status. Configure the conversation trigger and dialogue separately. Native instruction 4A 6A.

### Set Talk Target

`Run Event Condition $4A / $68` · 55 uses · Example **Prologue Quan Group Spawn**

**Editable** — Initiator, Target

Set the initiator’s talk-target information. This replaces their previous target and is directional: A → B does not also set B → A. Target None clears the stored target. Both IDs are one byte. This does not create a conversation, recruit a character or select dialogue; keep the separate chapter talk trigger aligned using Recruitment & Conversations. The initiator must exist when this event executes.

### Set Talk Target If Unmarried

`Run Event Condition $4A / $69` · 24 uses · Example **Chapter01Edain Group Spawn**

**Editable** — Primary initiator, Primary target, Fallback initiator, Fallback target

Set a directional talk target only when both selected characters are unmarried. Each side independently uses its fallback if the primary character is missing. A married primary causes the command to skip rather than select the fallback. None disables that fallback. Configure the conversation dialogue and trigger separately. Native instruction 4A 69.

### Set Talk Target by Father

`Run ASM $45 / parent_talk` · 1 use · Example **Chapter07Dahna Seized**

**Editable** — Father to check, Talk initiator, First candidate, Second candidate, Third candidate

Set the initiator’s talk target to the first loaded candidate whose recorded father matches Father to check. Candidates are checked in the displayed priority order. If none matches or the initiator is missing, keep the existing talk target. Originally adult Finn checks Nanna, Lana and Larcei for father Finn after Dahna is seized. Father IDs use the first-generation character identity, which can differ from the adult initiator. Configure dialogue and conversation triggers separately. These settings edit a shared routine. Native routine B2/8F0F.

### Set Talk Target by Father - Candidate List

`Run ASM $45 / candidate_talk` · 1 use · Example **Chapter10Rados Seized**

**Editable** — Father to check, Talk initiator, First candidate, Second candidate, Third candidate

Set the initiator’s talk target to the first loaded candidate whose recorded father matches Father to check. Candidates are checked in priority order. If none matches or the initiator is missing, keep the existing target. Originally Seliph checks Lene, Fee and Tine for father Lewyn after Rados is seized in Chapter 10. This prepares the Talk option without starting dialogue. Configure conversation triggers separately. These settings edit a shared native routine. Native routine 8D/88D8.

### Set Talk Target if Father Matches

`Run ASM $45 / father_match` · 1 use · Example **Chapter08Seliph_Ced Hawk Talk**

**Editable** — Character to check, Required father, Talk target

If the selected loaded character’s recorded father matches Required father, set that character’s directional talk target to Talk target. If the character is missing or the father differs, keep the existing target. The target is written by ID without checking that it is loaded. Originally Ced checks for father Lewyn and receives Seliph as his target in Chapter 8. Father uses the first-generation character identity. Configure conversation triggers and dialogue separately. These controls edit the shared native routine. Native routine 8F/BF19.

## Unit loading and deployment

### Check Any Unit Alive in Generation Range

`Run ASM $45 / alive_range` · 2 uses · Example **Chapter05Ending**

**Editable** — Faction slot, First generation ID, Last generation ID

Check whether any loaded unit in the selected faction has a generation ID within the inclusive first-to-last range and is not marked dead. Set the event test result for a following conditional jump. Generation IDs are roster positions, separate from character record IDs; names here refer to the first generation. Both Chapter 5 ending calls share these settings. Defaults are player slot 0 and IDs 2–24 (Naoise through Brigid), excluding Sigurd. Native routine 9D/C9F9.

### Deploy Unit Group

`Run Event Condition $4A / $4E` · 50 uses · Example **Prologue Opening**

**Editable** — Unit group

Apply the selected Army deployment group to gameplay units, usually after scripted entrances. The native routine can load units and updates faction, destination, AI, commander status and formation from Army records. This is not an entrance animation. Keep this group aligned with earlier loading and sprite-preparation commands. The preview shows current Army records, not a simulation of runtime unit state.

### Deploy Unit Group Child

`Run Event Condition $4A / $4F` · 3 uses · Example **Chapter07Ulster Spawn**

**Editable** — Unit group, Permanent flag, Original character, Replacement character

Deploy the selected Army group. If the permanent flag is set, use the replacement character for every entry matching the original character. When the flag is clear, deploy the original group. The replacement uses the same deployment record for faction, destination and AI. Check that earlier sprite preparation and later commands account for both characters. Native instruction 4A 4F.

### Hide Unit

`Run ASM $45 / hide_unit` · 1 use · Example **Prologue Edain Abduction**

**Editable** — Character to hide

Hide the selected character’s map deployment. The character must already be loaded and deployed when this routine runs. This edits the character ID inside the shared native routine originally used for Midir during Edain’s abduction. Every caller of that routine uses this character. The current reference catalogue has one caller. Native routine B1/82D1.

### Load Unit Direct

`$24` · 62 uses · Example **Prologue Opening**

**Editable** — Character, Faction slot, Start X, Start Y, Destination X, Destination Y, Movement speed, Sprite color, Group leader, AI setting

Deploy an existing character and animate their entrance from Start to Destination. Faction slots are local to this chapter; sprite color does not change allegiance. Group leader marks the commander. AI setting is the native 0–15 value, whose behavior depends on the faction AI. Movement speed changes only the entrance animation; other movement flags are preserved. Prepare the matching map sprite earlier in the event. Avoid deploying the same character twice, and review later dialogue and movement commands after replacing a character.

### Load Unit Group

`$23` · 621 uses · Example **Prologue Opening**

**Editable** — Unit group, Entry in group, Start X, Start Y, Movement speed

Load one unit from an Army Editor deployment group and animate its entrance from Start X/Y to the record’s destination. Group entries are numbered from 1. Character, destination, faction, AI, commander and formation come from the selected Army record. The stored sprite-color byte is preserved: the native handler chooses the displayed color from allegiance. Movement speed changes the entrance animation only; other movement flags are preserved. Reusing a deployment can affect an already-loaded unit. Keep sprite preparation and later scene commands aligned.

### Load Unit Group (Silent)

`$28` · 426 uses · Example **Prologue Opening**

**Editable** — Unit group, Entry in group

Load or place a unit from an Army group without an entrance animation. The Army entry supplies its destination and faction. The game reveals the deployment if the unit is alive. Choose a valid group and its one-based entry. Native opcode 28.

### Refresh All Units - Clear Acted and Sleep Flags

`Run ASM $45 / refresh_all_units` · 1 use · Example **Chapter05Ending**

**Read-only**

Clear the grayed/acted and asleep deployment flags across the entire deployment table, for all factions. Read each buffered deployment state, clear these two flags, and store the result in both the active and buffered state tables. This makes acted units available again. It does not heal HP or restore weapon durability. Used during the Chapter 5 ending before the surviving units are arranged near Velthomer. No additional parameters. Native routine B2/98FF.

### Remove Unit

`Run Event Condition $4A / $65` · 49 uses · Example **Prologue Ending**

**Editable** — Character

Undeploy the selected character and delete their loaded unit record from RAM. This is stronger than Undeploy Unit, which retains that record. If the character is not loaded, nothing happens. This command does not itself set a death or story flag, and it does not animate a departure. Keep subsequent unit references and separate temporary-sprite movement aligned. Native instruction: 4A 65 followed by the two-byte character ID.

### Replace Unit

`Run Event Condition $4A / $76` · 1 use · Example **Chapter07Kutuzov Fenrir Found**

**Editable** — Original character, Replacement character

Load the replacement character with the original unit’s deployment and personal state, including position, faction, AI, status and current HP. The replacement supplies its own character data and inventory. The original loaded record is removed. If the original is missing, the command is skipped. Test replacements in-game, especially when the characters have different HP or classes. Native instruction 4A 76.

### Set Unit Position

`Run Event Condition $4A / $50` · 63 uses · Example **Prologue Opening**

**Editable** — Character, Castle or map position, Map X, Map Y

Place a gameplay unit immediately at a map tile or inside a castle. Map position uses X/Y. A selected castle takes precedence over those coordinates. A missing character is loaded into the player faction. An already deployed character keeps its faction. Walking animations are handled by separate commands. Native instruction 4A 50.

### Undeploy Unit

`Run Event Condition $4A / $66` · 24 uses · Example **Prologue Quan Died**

**Editable** — Character

Remove the selected character from active deployment and deployment-based unit lists while retaining their character data in RAM. This does not kill the character or erase stats/equipment. If the character is not loaded, nothing happens. Departure animations, dialogue and story flags are separate commands; keep them aligned. Native instruction: 4A 66 followed by the two-byte character ID, low byte first.

## Unit slots and movement

### Continue from Map Sprite Halt

`$2B` · 33 uses · Example **Prologue Evans Spawn**

**Read-only**

Read-only, no parameters. Resume active scripted map sprites paused at a Halt step in their movement routes. This affects all active scripted movers rather than a selected character. For example, a sprite can halt at a bridge while the event lowers it, then continue along the rest of its route. This does not restart completed routes or wait for resumed movement to finish; use Wait Until Map Sprites Halting when later commands need to wait. Native opcode: 2B (one byte). The source label uses Form as a typo for From.

### Copy Active Unit Coordinates to Event Unit Slot 1

`Run ASM $45 / active_unit_coordinates` · 8 uses · Example **Chapter08Ishtar Died**

**Read-only**

Copy the active unit’s map coordinates into Event Unit Slot 1 during player phase (faction slot 0). First set Slot 1 X/Y to FFFF; during other phases they remain invalid. The character reference already stored in Slot 1 is preserved. Events use this before scrolling back to the acting unit after a cutscene. This routine has no additional parameters. Native routine 91/B08E.

### Fill Event Unit Slot

`$42` · 218 uses · Example **Prologue Yngvi Seized**

**Editable** — Character, Slot

Look up an existing character and store its unit reference and current map coordinates in Event Unit Slot 1 or 2. This replaces the previous contents of that slot; it does not spawn or move the character. A failed lookup clears its reference and marks the coordinates invalid. Coordinates are captured when this command runs, so fill the slot again after movement if later commands need an updated position.

### Fill Event Unit Slot By Coords

`$43` · 2 uses · Example **Chapter05Ending**

**Editable** — Tile X, Tile Y, Event slot

Find a living deployed unit at the given tile X/Y and store its unit reference in the selected slot. An empty tile clears the reference. Stored camera coordinates remain as they were. Native opcode 43.

### Move Temporary By Script

`$27` · 110 uses · Example **Prologue Evans Spawn**

**Editable** — Character, Start X, Start Y, Movement speed, Sprite color, Disappear offscreen

Animate a temporary character map sprite along the existing movement script. This is visual only: it does not deploy or recruit a unit. Start X/Y are map tiles; sprite color does not change allegiance. Initial speed can be changed by the route. Basic parameter edits preserve the route. Edit movement route creates a private copy and updates only this command pointer. Prepare matching sprite graphics and keep later waits aligned. Unknown route commands stop the preview; no route data is changed.

### Move Temporary To Coords

`$22` · 19 uses · Example **Prologue Sigurd Arvis Talk**

**Editable** — Character, Start X, Start Y, Destination X, Destination Y, Movement speed, Coordinate source, Sprite color, Disappear offscreen

Animate a temporary character map sprite toward destination coordinates. This is visual only: it does not deploy a character or move their gameplay unit. Explicit coordinates uses the stored start/destination. Event Slot 1 replaces START X/Y; Event Slot 2 replaces DESTINATION X/Y. Fill the selected slot first; invalid slot coordinates skip movement. Combined legacy mode uses Slot 1 first and is preserve-only. Ignored stored coordinates (including 255) can remain unchanged. New explicit coordinates must be 0-63; supported speeds are 1-5. Sprite color is visual. Disappear offscreen controls the temporary sprite. The unknown high flag is preserved. Match sprite preparation and later movement waits. Native opcode: 22.

### Move Temporary To Coords Follow

`$25` · 2 uses · Example **Chapter03Lachesis Eldigan Talk**

**Editable** — Character, Start X, Start Y, Destination X, Destination Y, Movement speed, Coordinate source, Sprite color

Animate a temporary character sprite toward a map tile. The camera follows when the sprite nears the screen edge. Select explicit coordinates, use Slot 1 for the start, or use Slot 2 for the destination. Fill the selected slot first. Invalid slot coordinates skip the movement. This animation leaves the actual unit deployment and allegiance alone. Native opcode 25.

### Wait Until Map Sprites Halting

`$2A` · 246 uses · Example **Prologue Opening**

**Read-only**

Read-only, no parameters. Wait until every active scripted moving map sprite has finished moving or reached a halt point in its movement script. This covers event-controlled sprites, not every unit on the map. If no scripted sprites are active, continue immediately. A halt can be temporary: Continue From Map Sprite Halt resumes halted movement scripts. This command waits for movement readiness; it does not stop sprites itself.

## Sprites and appearances

### Place Scripted Appearance

`Run ASM $45 / place_appearance` · 4 uses · Example **Chapter08Ishtar Leave**

**Editable** — Character appearing

Choose the character used by the paired Chapter 8 appearance placement and reveal helpers. This edits both shared character IDs together and affects both Ishtar events. Placement uses coordinates prepared by the preceding appearance effect; reveal unhides the living character and signals the effect to continue. Keep the earlier Register Character Map Sprite and later Fill Event Unit Slot / Remove Unit commands aligned with this choice. The animation synchronization flag stays fixed. Replacements need in-game testing. Native wrappers 8F/BB91 and 8F/BB99.

### Place Scripted Appearance — Arion scene

`Run ASM $45 / place_arion_scene_appearance` · 1 use · Example **Chapter09Arion Died**

**Read-only**

Place the configured scripted-appearance character at the coordinates calculated by the preceding preparation command, and keep the unit hidden until the subsequent reveal command. Used for Julius appearing beside Arion in Chapter 9. Load/deploy the character if needed; use faction slot 4 when assigning an undeployed unit, while an already deployed unit retains its faction. This wrapper shares the placement helper and character operand with the Chapter 8 Place Scripted Appearance command, originally Julius. Changing that shared character setting affects both chapters; keep registration, reveal, slot references and removal commands aligned. Run Prepare Scripted Appearance beside Event Slot 1 first. No direct parameters exposed here; read-only. Native routine B1/DC36; shared helper 8F/BBFC.

### Play Cutscene Warp-In Appearance

`Run ASM $45 / warp_in` · 1 use · Example **Chapter03Madino Seized**

**Editable** — Sprite class, Map X, Map Y, Sprite color

Play a cutscene warp-in appearance with the selected sprite class at map tile X/Y. Used for Manfroy after Madino is seized, originally Dark Bishop at (38, 53). The wrapper prepares animation graphics and position; subsequent movement is a separate command. Update that movement’s starting coordinates when relocating this effect. Sprite color uses allegiance palette values 0 Blue (player), 1 Red (enemy), 2 Green (neutral), 3 Yellow (other). This affects the appearance sprite’s palette. These fields edit the shared native routine. Native routine 9D/8930.

### Play Cutscene Warp-In at Coordinates

`Run ASM $45 / ch8_warp_in` · 1 use · Example **Chapter08Ishtar Spawn**

**Editable** — Sprite class, Map X, Map Y, Sprite color

Play a temporary cutscene warp-in with the selected sprite class, map X/Y and allegiance color. Originally red Sage at (49, 10). Used during Ishtar’s Chapter 8 arrival scene. This visual effect does not select or move a gameplay character. Ishtar is deployed separately by Load Unit Direct after the arrival effect; align its start coordinates and sprite preparation when relocating or changing the effect. Color 0 Blue, 1 Red, 2 Green, 3 Yellow. The additional internal setting stays fixed at 1. These settings edit a shared native routine; all callers are affected. The event waits for the effect to finish. Native routine 8F/BAFC.

### Play Cutscene Warp-Out at Coordinates

`Run ASM $45 / warp_out` · 1 use · Example **Chapter Final Opening**

**Editable** — Sprite class, Map X, Map Y, Sprite color

Play a temporary cutscene warp-out sprite at the selected map X/Y and wait for the effect to finish. Choose its sprite class and allegiance color: 0 Blue (player), 1 Red (enemy), 2 Green (neutral), 3 Yellow (other). Originally Dark Prince at (61, 6), red, during the final chapter opening at Velthomer. There is no character ID: this effect does not select, remove or relocate a gameplay unit. Configure gameplay deployment changes separately. These settings edit the shared native routine; all callers use the edited values. Native routine B1/DF12.

### Play Cutscene Warp-Out at Coordinates — Chapter 8

`Run ASM $45 / ch8_warp_out` · 1 use · Example **Chapter08Ishtar Spawn**

**Editable** — Sprite class, Map X, Map Y, Sprite color

Play a temporary cutscene warp-out with the selected sprite class, map X/Y and allegiance color. Originally red Sage at (44, 30). Used during Ishtar’s Chapter 8 arrival scene. This visual effect does not select or move a gameplay character. Ishtar is deployed separately by Load Unit Direct after the arrival effect; align its start coordinates and sprite preparation when relocating or changing the effect. Color 0 Blue, 1 Red, 2 Green, 3 Yellow. The additional internal setting stays fixed at 1. These settings edit a shared native routine; all callers are affected. The event waits for the effect to finish. Native routine 8F/BAD0.

### Prepare Scripted Appearance beside Event Slot 1

`Run ASM $45 / prepare_slot1_appearance` · 2 uses · Example **Chapter08Ishtar Leave**

**Read-only**

Prepare a scripted appearance beside the coordinates in Event Unit Slot 1. Request the tile one space to the right and use the movement/terrain helper, with Ishtar’s class movement profile, to resolve the appearance location. Prepare a red Dark Prince effect and pause the event for animation synchronization. Used in both Chapter 8 Ishtar departure/death scenes after filling Slot 1 with Ishtar. Follow with the paired Place Scripted Appearance and Reveal Scripted Appearance commands, which separately place and reveal Julius. The embedded Ishtar ID controls the placement calculation, not the arriving character. Location calculation and animation helpers are shared with other scenes. No direct parameters; read-only. Native routine 8F/BB85.

### Prepare Scripted Appearance beside Event Slot 1 — Arion scene

`Run ASM $45 / prepare_arion_appearance` · 1 use · Example **Chapter09Arion Died**

**Read-only**

Prepare a scripted appearance beside the coordinates in Event Unit Slot 1. Request the tile one space to the right and use the shared movement/terrain helper, with Chapter 9 Arion’s class movement profile, to resolve the appearance location. Prepare a red Dark Prince effect and pause the event for animation synchronization. Used in Arion’s Chapter 9 defeat scene after filling Slot 1 with Arion. The subsequent placement and reveal commands separately place and reveal Julius. The embedded Arion ID controls the placement calculation, not the arriving character. This wrapper uses the same helper as the Chapter 8 Ishtar variant; edits to that shared helper would affect both scenes. No direct parameters; read-only. Native routine B1/DC2A.

### Register Character Map Sprite

`Run Event Condition $4A / $49` · 55 uses · Example **Prologue Opening**

**Editable** — Prepare map sprite for

Prepare the selected character’s map-sprite graphics. This does not spawn, move or recruit that character. Match the graphics required by the later deployment/movement commands.

### Register Unit Group Map Sprites

`Run Event Condition $4A / $4A` · 50 uses · Example **Prologue Opening**

**Editable** — Unit group

Prepare map-sprite graphics for every character in the selected Army group. Use the same group in the later unit loading or deployment commands that need these graphics. Native instruction 4A 4A.

### Reveal Scripted Appearance — Arion scene

`Run ASM $45 / reveal_arion_scene_appearance` · 1 use · Example **Chapter09Arion Died**

**Read-only**

Reveal the configured scripted-appearance character, originally Julius, during Arion’s Chapter 9 scene. Look up its loaded unit and deployment, unhide it if alive, and set animation synchronization flag $0008 in $7F4C07 so the appearance sequence can continue. Run the preparation and placement commands first; this call does not choose coordinates or deploy the character. It calls the same reveal helper and uses the same character operand as Chapter 8 Reveal Scripted Appearance. Changing the shared appearance-character setting affects both chapters; align sprite registration, placement, slot references and removal commands. No direct parameters exposed here; read-only. Native routine B1/DC3E; shared helper 8F/BC11.

### Wait Unit Sprite Decompressed

`$29` · 837 uses · Example **Prologue Opening**

**Read-only**

Read-only, no parameters. Wait until sprite decompression has finished and the unit movement setup engine is idle. This allows pending graphics/loading setup to complete; it does not guarantee that all units have finished walking. Use Wait Until Map Sprites Halting to synchronize scripted movement.

### Warp Away Unit at Slot 1

`Run ASM $45 / warp_away_slot1` · 23 uses · Example **Chapter03Madino Seized**

**Read-only**

Fill Event Unit Slot 1 with the character who should warp away. This command starts the visual effect and pauses the event while it runs. Use a separate command to change deployment or remove the unit. In Chapter 3, the script plays the effect for Deirdre, then Manfroy. It then uses Undeploy Unit for Deirdre and Remove Unit for Manfroy. Other effects of the animation routine remain unverified. No direct parameters. Read-only. Native routines B2/90A0, 8F/BB9E, 8D/8C57, B1/DC43 and 9D/8927.

## Factions and AI

### Change Unit’s Faction Slot

`Run Event Condition $4A / $53` · 21 uses · Example **Chapter01Sigurd Ayra Talk**

**Editable** — Character, Destination faction slot

Transfer a loaded unit to the selected chapter faction slot. Slot 0 is the player faction. A fielded unit’s deployment allegiance is updated as well. Changing factions clears its group-leader flag. Choose a character or fill Event Unit Slot 1 earlier and select it here. If a named character cannot be found, the command is skipped. Native instruction 4A 53.

### Delete Faction’s AI

`Run Event Condition $4A / $63` · 20 uses · Example **Chapter02Lewyn Erinys Talk**

**Editable** — Faction slot, AI setting

Undeploy and delete the loaded records of all units in the selected faction whose current AI setting exactly matches this value. AI 255 is an exact value too. Revive Faction’s AI requires existing records and cannot restore records deleted here. Slot 0 is the player faction. Native instruction 4A 63.

### Faction Unit Death

`$44` · 11 uses · Example **Chapter05Sigurd Byron Talk**

**Editable** — Faction slot, AI setting, Character

Make matching living units flicker, then hide their map deployments while keeping their alive flags. The faction is required. A specific AI setting and character must both match when selected. Any AI uses $FF and Any character uses $FFFF. Scripts can remove the units afterward with separate commands. Native opcode 44.

### Load Faction Group

`Run Event Condition $4A / $4B` · 3 uses · Example **Chapter03Ending**

**Editable** — Faction slot, Faction group

Initialize the selected faction slot from a faction group. The engine applies the group’s location ownership, loads or assigns its listed units, and sets castle residence for units in the slot. Slot 0 is the player faction. Native instruction 4A 4B.

### Revive Faction’s AI

`Run Event Condition $4A / $64` · 1 use · Example **Chapter07Ulster Spawn**

**Editable** — Faction slot, AI setting

Revive matching dead units whose records remain loaded in the selected faction. Restore full HP, clear death, moved and status effects, and place them inside their faction’s home castle. Use a faction with a valid home castle. AI setting is an exact match. Deleted records require separate loading. Native instruction 4A 64.

### Set Faction Group

`Run Event Condition $4A / $4C` · 3 uses · Example **Chapter06Larcei Creidne_Iucharba Talk**

**Editable** — Faction slot, Faction group

Change the faction definition referenced by an existing slot. Later game logic can use the new definition for the faction name, battle banner and group AI. The slot keeps its units and location ownership. Slot 0 is the player faction. Native instruction 4A 4C.

### Set Faction Hostility

`Run Event Condition $4A / $4D` · 39 uses · Example **Chapter01Nordion Spawn**

**Editable** — Relationship, Faction slot A, Faction slot B

Set two chapter faction slots to Enemies, Allies or Neutral. The relationship changes in both directions. Slot 0 is the player faction. Select two distinct slots. Native instruction 4A 4D.

### Wait for Faction Death Fade

`Run ASM $45 / faction_death_fade_wait` · 1 use · Example **Chapter Final Julius Died**

**Read-only**

Wait for the preceding faction death/fade sequence before continuing the event. In the final chapter, this follows Faction Unit Death targeting Julius and precedes his removal. The wrapper only calls the engine event-halt helper; it does not select a character or faction or start the death effect itself. Use with the preceding animation sequence, rather than as a general timed pause. No additional parameters. Native routine B1/E8B8.

## Castles and map changes

### Add Castle Money

`Run Event Condition $4A / $6D` · 10 uses · Example **Prologue Ending**

**Read-only**

Read-only, no parameters. Pay castle income to living player units (faction slot 0). In the supported ROM the routine counts player/allied-controlled castles, subtracts two, then multiplies by 1,000 gold before adding the result to each eligible unit. This is not a flat 1,000 per castle: the source comment omits the subtraction. The amount and faction are fixed in game code, not operands of this event. Run before removing the chapter event state. Native instruction: 4A 6D.

### Castle Name

`$0D` · 55 uses · Example **Prologue Opening**

**Editable** — Name text, Box color, Display duration (frames)

Show a temporary castle-name banner on the map. Name text selects an existing banner string, Box color sets its appearance, and Display duration counts frames after the banner appears. For example, 150 frames is about 2.5 seconds at 60 fps.

### Open Village

`Run Event Condition $4A / $6F` · 1 use · Example **Chapter02Lewyn Silvia Spawn**

**Editable** — Village

Clear the selected village’s closed flag and apply its open-door tiles. Select a village in this event’s chapter. Its reward and visit event are configured separately. Chapter 2 uses this when Lewyn and Silvia emerge from Village 1. Native instruction 4A 6F.

### Remove Area Restriction

`Run Event Condition $4A / $71` · 21 uses · Example **Chapter02Agusti Spawn**

**Editable** — Restriction index

Unlock the selected predefined no-entry area in the current chapter. Indices 1–6 refer to chapter-specific area definitions. The command sets its unlocked bit and repeating it has no additional effect. Area boundaries are defined separately. Existing values outside 1–6 do nothing and may be preserved. Native instruction 4A 71.

### Set Location Takeover

`Run Event Condition $4A / $62` · 2 uses · Example **Prologue Edain Abduction**

**Editable** — New owner faction slot, Location

Transfer the selected castle location to a chapter faction slot, clear its guarded state and refresh the location. If it is the previous owner faction’s main location, that entire faction slot is unloaded. Ordinary loaded units are deleted and dynamic units become factionless. Slot 0 is the player faction. Native instruction 4A 62.

### Set Scripted Action - Takeover Scene ($06)

`Set Scripted Action $4D / $5F / $06` · 1 use · Example **Prologue Edain Abduction**

**Editable** — Acting character, Action X, Action Y

Queue an action at the selected tile without a target. The original scene uses DiMaggio at Yngvi after Set Location Takeover changes ownership. Edit ownership separately. The precise effect of action $06 is unverified. The action type and no-target value ($FFFF) are locked.

### Set Unit In Castle

`Run Event Condition $4A / $61` · 46 uses · Example **Prologue Ending**

**Editable** — Character, Castle

Place an existing loaded character inside the selected castle in the current chapter. The native routine sets castle residence, hides the field deployment and updates its coordinates while retaining the character data. It does not animate an entrance, recruit the unit or change castle ownership. If the character is not loaded, nothing happens. Parameters: two-byte character ID and one-byte chapter location ID. Use a valid castle in this event’s chapter. Native instruction: 4A 61.

### Show Pending Castle Seizure Notification

`Run ASM $45 / castle_seizure_notice` · 2 uses · Example **Chapter03Madino Seized**

**Read-only**

Show the pending castle-seizure notification using the location ID stored by the preceding gameplay action. The routine checks that a matching result is pending and that notification suppression is clear, opens a notice using the castle name, then marks that pending notice as handled. There is no hardcoded castle or additional editable parameter. The exact on-screen wording remains unverified. Native routine 81/B1ED.

### Update Location And Map Change Events

`Run Event Condition $4A / $5C` · 35 uses · Example **Prologue Evans Spawn**

**Read-only**

Read-only, no parameters. Refresh the current chapter location entries (such as castles and villages), then re-evaluate its scripted map changes using the current event flags. For example, after clearing Bridge Raised and setting Bridge Lowered in the Prologue, this applies the lowered bridge defined in the chapter map-change data. This command does not choose a tile, location or flag itself; its results come from the existing chapter definitions. Native instruction: 4A 5C (Run Event Condition / Update Location and Map Change Events).

## Items and money

### Add Unit Money

`Run Event Condition $4A / $54` · 1 use · Example **Chapter02Beowulf Talk Success**

**Editable** — Recipient, Gold amount

Add gold to the selected unit’s personal funds, up to a balance of 50,000. Choose a loaded character or fill Event Unit Slot 1 earlier in the event and select it as the recipient. If a named character cannot be found, the award is skipped. Native instruction 4A 54.

### Check Character Has Item

`Run ASM $45 / check_item` · 1 use · Example **Chapter01Lex Brave Axe**

**Editable** — Character, Required item type

Check the selected loaded character’s inventory for the required item type. Set the event test result to True when found or False when the character is missing or the search finishes without a match. A following conditional jump uses that result. Item type matches any instance of that type. These controls edit the shared routine originally checking Lex for an Iron Axe, affecting every caller. The current catalogue has one caller. Native routine 90/8CB3.

### Give Fallback Weapon if No Usable Weapon

`Run ASM $45 / fallback_weapon` · 1 use · Example **Chapter Final Belhalla Spawn**

**Editable** — Character, Player item slot

Give the selected loaded character a fallback player-item slot when the battle might of their first equippable weapon is zero. This is not an empty-inventory check. If inventory has at least seven items, first try to move slot 7 into supply; abort if that fails. Insert the chosen player-item instance at the front of inventory and run the first-weapon equip helper. Originally Julia receives the second Light tome instance (PID $5E) after receiving her Circlet in the final chapter. Choose a weapon the recipient can equip; changing this selector does not change class weapon permissions. Player-item slots are shared persistent item instances, not new copies; avoid choosing an instance already needed by another unit or event. This edits a shared native routine and affects all callers. Missing character or nonzero battle might leaves inventory unchanged. Native routine 86/C6A2.

### Give Unit PID

`Run Event Condition $4A / $57` · 37 uses · Example **Prologue Sigurd Arvis Talk**

**Editable** — Recipient, Player item slot

Give the recipient a persistent Player Item ID (PID), not a generic weapon type. Each slot has its own item identity, durability and kill history in the save. Event Unit Slot 1 (FFFF) targets the unit stored there, such as a village visitor; an invalid or missing context cannot be inferred by the editor. Inventory capacity and whether this slot was already claimed affect runtime behavior. Reusing a slot can conflict with other rewards, starting equipment or shops; indexed appearances are clues, not guaranteed exhaustive execution paths. This variant does not explicitly equip the item. Native instruction: 4A 57, two-byte recipient, one-byte PID.

### Give Unit PID Forced

`Run Event Condition $4A / $5B` · 6 uses · Example **Chapter01Deirdre Spawn**

**Editable** — Recipient, Player item slot

Give a persistent Player Item ID to the recipient. If the inventory already holds seven items, send its seventh item to that unit’s personal storage first. The handler adds the new item without explicitly equipping it. Each PID retains its individual durability and kill history. Review indexed uses before reusing a PID. Fill Event Unit Slot 1 earlier if it is the recipient. Native instruction 4A 5B.

### Give Unit PID and Equip

`Run Event Condition $4A / $58` · 7 uses · Example **Chapter04Lewyn Silesse Visit**

**Editable** — Recipient, Player item slot

Give the recipient a persistent Player Item ID and attempt to equip the received item. Equipping requires the unit to be able to use it. Each PID has its own durability and kill history. Review indexed uses before choosing a PID already assigned elsewhere. Fill Event Unit Slot 1 earlier if it is the recipient. Full-inventory behavior needs in-game verification. Native instruction 4A 58.

### Open Supply Menu for Pending Inventory Overflow

`Run ASM $45 / inventory_overflow` · 1 use · Example **Chapter02Ending**

**Read-only**

Open the supply-selection interface for the unit recorded by an earlier item grant as having inventory overflow. Prepare that unit’s eighth item, start the interface, and clear the pending overflow marker. If no overflow is pending, return immediately. The earlier grant supplies the unit and item context. Chapter 2 calls this after the Knight Ring obtained popup. This call has no additional editable parameters. Native routine 81/B259.

### Send Inventory To Supply

`Run Event Condition $4A / $5A` · 3 uses · Example **Chapter05Leonster Spawn**

**Editable** — Character

Move every inventory item into the selected unit’s personal storage. Items retain their individual identities, durability and kill counts. Choose a loaded character or fill Event Unit Slot 1 earlier and select it here. If a named character cannot be found, the command is skipped. Native instruction 4A 5A.

### Show Pending Item Obtained Popup

`Run ASM $45 / item_obtained_popup` · 1 use · Example **Chapter02Ending**

**Read-only**

Show the item-obtained popup for a pending item reward. Read the stored Player Item ID, resolve its item name, open the popup, then mark the pending notification as handled. The item and recipient come from the earlier reward command. Chapter 2 uses this after giving Lachesis the Knight Ring. Inventory overflow handling is a separate routine. This call has no additional editable parameters. Native routine 81/B223.

### Subtract Unit Money

`Run Event Condition $4A / $55` · 1 use · Example **Chapter02Beowulf Talk Success**

**Editable** — Recipient, Gold amount

Subtract gold from the recipient’s personal funds. The balance stops at zero when the amount exceeds the available gold. Events requiring payment must check affordability separately. Choose a character or fill Event Unit Slot 1 earlier and select it here. If a named character cannot be found, the deduction is skipped. Native instruction 4A 55.

## Stats and results

### Add Unit Stat

`Run Event Condition $4A / $70` · 113 uses · Example **Chapter03Village Defense**

**Editable** — Recipient, Stat, Points to add

Add points to a loaded unit’s personal stat. Fill Event Unit Slot 1 first if it is the recipient. The engine applies this to static and dynamic unit records and caps the stored stat at 80 HP, 30 Luck, or 15 for the other stats. New amounts are limited to 80 to avoid byte overflow on normal stats. The stat-up popup is a separate event command. Native instruction 4A 70.

### Clear Battle Data

`Run ASM $45 / clear_battle_data` · 81 uses · Example **Chapter03Village Defense**

**Read-only**

Clear the temporary battle and action-result workspace, including both participants’ recorded stat gains, experience, reward money, combat values and battle rounds. Set both obtained-item fields to FFFF (no item). Use before preparing event stat bonuses to prevent leftover results from appearing in Show Event Stat Gains. The routine has no additional parameters. Native routine 84/DE18.

### Show Event Stat Gains

`Run ASM $45 / stat_gains` · 78 uses · Example **Chapter05Arden On Cliff**

**Read-only**

Show event stat gains prepared by earlier commands. Clear Battle Data resets the result data, Add Unit Stat applies and records the actual gains, and Fill Event Unit Slot 1 supplies the affected character’s position. This routine starts the stat-gain presentation and waits for it through the event halt process. Its call has no additional editable parameters. Native routine 91/BD94.

### Show Event Stat Gains at Fixed Coordinates

`Run ASM $45 / stat_position` · 1 use · Example **Chapter03Village Defense**

**Editable** — Map X, Map Y

Show the stat gains prepared by earlier commands at the selected map tile coordinates. Clear Battle Data and Add Unit Stat prepare the result. This edits the fixed coordinates inside the shared routine used by the Chapter 3 Defense village, originally X 8 and Y 40. Every caller uses the edited position. The current catalogue has one caller. The reward amount is controlled separately by Add Unit Stat. Native routine 9D/915B.

### Show Event Stat Gains at Fixed Coordinates - Chapter 3 Strength Village

`Run ASM $45 / strength_stat_position` · 1 use · Example **Chapter03Village Strength**

**Editable** — Map X, Map Y

Show prepared event stat gains at the selected map tile and wait for the display to finish. Originally (33, 36) for the Chapter 3 Strength village. Clear Battle Data and Add Unit Stat prepare the reward separately, originally Strength +3. These coordinates only position the popup; they do not move the village trigger or change the stat reward. Editing these values changes the shared native routine for all callers. Native routine 9D/91B9.

### Show Event Stat Gains at Fixed Coordinates - Chapter 9

`Run ASM $45 / ch9_stat_position` · 1 use · Example **Chapter09Village4Special**

**Editable** — Map X, Map Y

Show prepared event stat gains at the selected map tile and wait for the display sequence. Originally X 9, Y 7 for the Chapter 9 Defense village. Clear Battle Data and Add Unit Stat prepare the result separately; these coordinates do not change the reward or move the village trigger. These controls edit a shared native routine and affect all callers. Native routine B1/DD1A.

## Scripted battles and effects

### Berserk Cast

`$17` · 1 use · Example **Chapter03Madino Seized**

**Editable** — Tile X, Tile Y

Start the scripted map effect at tile X/Y. The reference event uses it in the Chapter 3 Madino seizure scene. The coordinates control the effect location. Any additional gameplay status effect is unverified. Native opcode 17.

### Check Two Units Ready for Training

`Run ASM $45 / training_check` · 1 use · Example **Chapter07Dalvin Tristan Adjacent**

**Editable** — First character, First level limit (exclusive), Second character, Second level limit (exclusive)

Check whether both selected characters are loaded, each is below its exclusive level limit, and each has a nonzero equipped-weapon bitfield. Limit 11 accepts levels 1–10. Return True for success or False for a following conditional jump. Each successful lookup stores the character’s unit reference in Event Slot 1 or 2; slot coordinates stay as they were. A failed check can leave partial slot updates. Originally checks Dalvin and Tristan before their Chapter 7 training scene. Keep the separate animations, dialogue and stat rewards aligned when changing characters. These settings edit the shared routine. Native routine B2/932B.

### Play Belhalla Mage Attack Sequence

`Run ASM $45 / belhalla_meteors` · 1 use · Example **Chapter05Ending**

**Editable** — caster positions and directions, wave centres and individual impact tiles

Play the Chapter 5 Belhalla mage casting and five-wave meteor sequence. Casters are looked up by their map coordinates. WARNING: a missing caster may leave the sequence waiting indefinitely; ensure a suitable loaded, deployed unit occupies every caster tile when this runs. Direction codes 0 and 4 are the two values used by the reference scene. Each wave has a centre for the effect and a fixed list of affected tiles used for the temporary graying/flash presentation. Keep the caster and target deployments aligned with these coordinates. Edits affect shared tables and preserve the five casters, five waves, list lengths and timing. Some shared animation gameplay side effects remain unverified. Native wrapper 9D/C735.

### Play Event Dance Animation

`Run ASM $45 / event_dance` · 4 uses · Example **Chapter04Village Safeguard Silvia**

**Read-only**

Play the event dance presentation using the currently selected unit’s deployment, class and position. Silvia’s Chapter 4 village event prepares her with Fill Event Unit Slot 1 before this sequence. Preserve the selected-unit context when using this call. The wrapper starts the animation and halts event processing while it runs. Complete animation side effects remain under investigation. This call has no additional editable parameters. Native routine 8E/9B2A.

### Play Holy Weapon Shine at Slot 1

`Run ASM $45 / holy_weapon_shine` · 7 uses · Example **Chapter04Lewyn Silesse Visit**

**Read-only**

Play the holy-weapon shine presentation for the unit referenced by Event Unit Slot 1. Fill Slot 1 with a loaded, deployed character first. The routine clears the temporary battle-result workspace and prepares the unit’s class, position and weapon information before starting the effect and halting the event while it runs. Grant the weapon separately with Give Unit PID and Equip. In Chapter 4, the event gives Lewyn Forseti before the throne room dialogue, then fills Slot 1 with Lewyn and plays this effect. In Chapter 5, Sigurd receives Tyrfing before the dialogue with Byron. After removing Byron, the event fills Slot 1 with Sigurd and plays the shine. At Velthomer in the final chapter, Julia receives Naga before the hallway dialogue. The event then fills Slot 1 with Julia and plays the shine before restoring phase music. No direct parameters. Read-only. Identical native routines B0/CFDE, 8D/8BE5, 8E/99BC, 9D/C0FA and B1/E583 share this name.

### Play Scripted Battle - Arvis Attacks Sigurd

`Run ASM $45 / arvis_attack` · 1 use · Example **Chapter05Ending**

**Editable** — Attacking unit, Outcome, Displayed damage

Play one scripted attack using Event Unit Slots 1 and 2. In the Chapter 5 ending, Slot 2 (Arvis) attacks Slot 1 (Sigurd). Choose which slot attacks, Hit or Miss, and a damage value from 0 to 80. A miss ignores damage. In emulator tests this value did not reduce actual HP or kill the target. The editor preserves the original $0040 flag, whose purpose remains unconfirmed. These settings change the native routine for all callers. The ending narration runs separately. Native routine 9D/C73E.

### Play Scripted Training Fight - Round 1

`Run ASM $45 / training_round` · 1 use · Example **Chapter07Dalvin Tristan Adjacent**

**Editable** — Attacking unit, Outcome, Displayed damage

Play the scripted Chapter 7 training fight using Event Unit Slots 1 and 2. Choose the attacker, Hit/Miss outcome and displayed damage (0–80) for each exchange in execution order. Damage is an animation result and does not reduce actual unit HP; verified in completed emulator tests of all three rounds. Damage is ignored for a miss. Actual HP changes, dialogue and stat rewards require separate gameplay commands. Prepare and deploy both units with registered map sprites before calling this routine. These controls edit the shared native routine. Other battle flags, instruction bytes and terminators remain protected. Native routine B2/91EF.

### Play Scripted Training Fight - Round 2

`Run ASM $45 / training_round2` · 1 use · Example **Chapter07Dalvin Tristan Adjacent**

**Editable** — Attacking unit, Outcome, Displayed damage

Play the scripted Chapter 7 training fight using Event Unit Slots 1 and 2. Choose the attacker, Hit/Miss outcome and displayed damage (0–80) for each exchange in execution order. Damage is an animation result and does not reduce actual unit HP; verified in completed emulator tests of all three rounds. Damage is ignored for a miss. Actual HP changes, dialogue and stat rewards require separate gameplay commands. Prepare and deploy both units with registered map sprites before calling this routine. These controls edit the shared native routine. Other battle flags, instruction bytes and terminators remain protected. Native routine B2/923C.

### Play Scripted Training Fight - Round 3

`Run ASM $45 / training_round3` · 1 use · Example **Chapter07Dalvin Tristan Adjacent**

**Editable** — Exchange 1 Attacking unit, Exchange 1 Outcome, Exchange 1 Displayed damage, Exchange 2 Attacking unit, Exchange 2 Outcome, Exchange 2 Displayed damage, Exchange 3 Attacking unit, Exchange 3 Outcome, Exchange 3 Displayed damage, Exchange 4 Attacking unit, Exchange 4 Outcome, Exchange 4 Displayed damage

Play the scripted Chapter 7 training fight using Event Unit Slots 1 and 2. Choose the attacker, Hit/Miss outcome and displayed damage (0–80) for each exchange in execution order. Damage is an animation result and does not reduce actual unit HP; verified in completed emulator tests of all three rounds. Damage is ignored for a miss. Actual HP changes, dialogue and stat rewards require separate gameplay commands. Prepare and deploy both units with registered map sprites before calling this routine. These controls edit the shared native routine. Other battle flags, instruction bytes and terminators remain protected. Native routine B2/9289.

### Set Scripted Action - Battle ($0B)

`Set Scripted Action $4D / $5F / $0B` · 1 use · Example **Prologue Edain Abduction**

**Editable** — Acting character, Action X, Action Y, Target character

Queue a scripted battle at the selected tile. The original scene has Gandolf attack Midir at Yngvi. Both units must be available when this runs. Changing the actor or target here leaves the separate battle script, its participant IDs, dialogue and subsequent Hide Unit command unchanged. Mismatches may disrupt the scene. Use the Scripted Battle Editor to update both sets of participants together. Action $0B and the battle pointer are locked.

**Scripted Battle Editor** — For Gandolf and Midir, edit both participants together, inventory slot, opening and secondary dialogue, striking side, hit, critical and lethal damage. The script has room for one exchange. Clear or replace the unreadable secondary dialogue before allowing survival. The later Hide Unit command can still hide Midir.

### Start Julius’s Death Effect

`Run ASM $45 / julius_death_effect` · 1 use · Example **Chapter Final Julius Died**

**Read-only**

Warning! Use this effect in the original final chapter sequence. Outside that sequence, the effect may not finish. The battlefield fades to black and gradually reappears. The event resumes while the effect continues. The original script handles Julius’s death and removal separately with Faction Unit Death, Wait for Faction Death Fade and Remove Unit, in that order. No direct parameters. Read-only. Native routine B1/E8AF.

## Epilogue scenes

### Bring Agustria’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_agustria_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Bring the prepared Agustria epilogue group into Belhalla. Check its range in the main participant table and set the event True/False result for a following conditional jump. Start asynchronous movement for the selected main and supporting participants toward (42, 24), using their Event Slot 1 coordinates, blue sprites, speed 4 and a 32-tick interval between movement launches. The shared helper places arriving units inside castle ID 0. Requires Set Up Epilogue to prepare participants and deployments. Follow with Wait Until Map Sprites Halting as the original ending script does; this call does not wait for everyone to arrive. The group range and timing belong to this wrapper; destination and movement settings are shared with other epilogue entrances. No direct parameters; read-only. Native routine B2/96DD.

### Bring Chalphy’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_chalphy_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue, starting with the Oifey entry. If none qualify for Chalphy, the result is False and the original event jumps to Silesse. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/9850.

### Bring Dozel’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_dozel_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue. If none qualify for Dozel, the result is False and the original event jumps to Edda. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 25 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/97B1.

### Bring Edda’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_edda_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue. If none qualify for Edda, the result is False and the original event jumps to Velthomer. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/97E6.

### Bring Friege’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_friege_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue. If none qualify for Friege, the result is False and the original event jumps to Dozel. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/977C.

### Bring Isaach’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_isaach_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Bring the prepared Isaach epilogue group into Belhalla. Check the Isaach range of the main participant table and set the event True/False result for a following conditional jump. Start an asynchronous movement process for the selected main and supporting participants, using their current slot coordinates, destination (42, 24), blue sprites, speed 4 and a 25-tick interval between movement launches. Arriving units are placed inside castle ID 0. Run Set Up Epilogue first. Use the subsequent Wait Until Map Sprites Halting command to synchronize the scene; this call does not itself wait for everyone to arrive. Group range and timing are stored in this wrapper, while the destination and movement settings are shared with other epilogue entrance routines. No direct parameters; read-only. Native routine B2/9673.

### Bring New Thracia’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_new_thracia_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Bring the prepared New Thracia epilogue group into Belhalla. Check its range in the main participant table and set the event True/False result for a following conditional jump. Start asynchronous movement for the selected main and supporting participants toward (42, 24), using their Event Slot 1 coordinates, blue sprites, speed 4 and a 30-tick interval between movement launches. The shared helper places arriving units inside castle ID 0. Requires Set Up Epilogue to prepare participants and deployments. Follow with Wait Until Map Sprites Halting as the original ending script does; this call does not wait for everyone to arrive. The group range and timing belong to this wrapper; destination and movement settings are shared with other epilogue entrances. No direct parameters; read-only. Native routine B2/96A8.

### Bring Silesse’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_silesse_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue, from Ced through Lewyn’s daughter. If none qualify for Silesse, the result is False and the original event jumps to the final dialogue sequence. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 20 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/9885.

### Bring Velthomer’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_velthomer_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue. If none qualify for Velthomer, the result is False and the original event jumps to Chalphy. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 25 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/981B.

### Bring Verdane’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_verdane_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Bring the prepared Verdane epilogue group into Belhalla. Check its range in the main participant table and set the event True/False result for a following conditional jump. Start asynchronous movement for the selected main and supporting participants toward (42, 24), using their Event Slot 1 coordinates, blue sprites, speed 4 and a 20-tick interval between movement launches. The shared helper places arriving units inside castle ID 0. Requires Set Up Epilogue to prepare participants and deployments. Follow with Wait Until Map Sprites Halting as the original ending script does; this call does not wait for everyone to arrive. The group range and timing belong to this wrapper; destination and movement settings are shared with other epilogue entrances. No direct parameters; read-only. Native routine B2/9712.

### Bring Yngvi’s Epilogue Group into Belhalla

`Run ASM $45 / epilogue_yngvi_entrance` · 1 use · Example **Chapter Final Ending**

**Read-only**

Check the main participants prepared by Set Up Epilogue. If none qualify for Yngvi, the result is False and the original event jumps to Friege. Otherwise the result is True. The group moves from each participant’s Event Slot 1 position to Belhalla (42, 24) using blue sprites at speed 4. Units start 25 ticks apart and enter castle ID 0 on arrival. Use Wait Until Map Sprites Halting before the dialogue because this command returns while movement is in progress. No direct parameters. Read-only. Native routine B2/9747.

### Move Seliph’s Epilogue Group into Castle

`Run ASM $45 / epilogue_castle_group` · 1 use · Example **Chapter Final Ending**

**Read-only**

Move Seliph’s prepared epilogue group into castle ID 0. Read Seliph from the main participant table, his supporting participant (normally his wife) if present, and Julia if included. Run Set Up Epilogue first so these tables and deployments are prepared. This changes actual castle/deployment state and hides their map sprites; it is not merely a visual hide effect. Character choices come from the epilogue tables. Used immediately after Set Up Epilogue in the final chapter ending. No direct parameters; read-only. Native routine B2/94C0.

### Play Battle of Belhalla Epilogue

`Run ASM $45 / belhalla_epilogue` · 1 use · Example **Chapter05Ending**

**Read-only**

Play the Chapter 5 ending narration after Arvis attacks Sigurd. The map turns sepia as the narration and first-generation portraits appear. The event waits until the scene fades to black. The attack and chapter cleanup are separate commands. In emulator tests, this scene left Sigurd alive with his HP unchanged. No direct parameters. Read-only. Native routine 82/94CF.

### Send Agustria’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_agustria_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

Start the prepared Agustria epilogue group’s departure from Belhalla after its ending dialogue. Animate the selected main and supporting participants from (42, 24) toward (34, 22), using blue sprites, speed 4, disappearance at the destination and a 40-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the participant tables prepared by Set Up Epilogue. This wrapper does not perform a participant check or set a new True/False result. Movement is asynchronous; follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination belong to this wrapper; starting coordinates and movement settings come from a shared departure helper. No direct parameters; read-only. Native routine B2/96F4.

### Send Chalphy’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_chalphy_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Chalphy ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (39, 31). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Silesse. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/9867.

### Send Dozel’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_dozel_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Dozel ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (39, 31). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Edda. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/97C8.

### Send Edda’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_edda_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Edda ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (48, 31). Blue sprites move at speed 4 and start 35 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Velthomer. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/97FD.

### Send Friege’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_friege_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Friege ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (34, 22). Blue sprites move at speed 4 and start 30 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Dozel. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/9793.

### Send Isaach’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_isaach_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

Start the prepared Isaach epilogue group’s departure from Belhalla after its ending dialogue. Animate selected main and supporting participants from (42, 24) toward (45, 16), with blue sprites, speed 4, disappearance at the destination and a 45-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the epilogue participant tables prepared by Set Up Epilogue. This wrapper does not perform the entrance command’s participant check or set a new True/False result. Movement is asynchronous; follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination are stored in this wrapper; starting coordinates and movement settings come from a shared departure helper. No direct parameters; read-only. Native routine B2/968A.

### Send New Thracia’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_new_thracia_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

Start the prepared New Thracia epilogue group’s departure from Belhalla after its ending dialogue. Animate the selected main and supporting participants from (42, 24) toward (48, 31), using blue sprites, speed 4, disappearance at the destination and a 55-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the participant tables prepared by Set Up Epilogue. This wrapper does not perform a participant check or set a new True/False result. Movement is asynchronous; follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination belong to this wrapper; starting coordinates and movement settings come from a shared departure helper. No direct parameters; read-only. Native routine B2/96BF.

### Send Silesse’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_silesse_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Silesse ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (45, 16). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to the final dialogue sequence. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/989C.

### Send Velthomer’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_velthomer_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Velthomer ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (45, 16). Blue sprites move at speed 4 and start 35 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Chalphy. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/9832.

### Send Verdane’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_verdane_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

Start the prepared Verdane epilogue group’s departure from Belhalla after its ending dialogue. Animate the selected main and supporting participants from (42, 24) toward (34, 22), using blue sprites, speed 4, disappearance at the destination and a 45-tick interval between movement launches. After each movement finishes, the shared helper places the underlying unit inside castle ID 0. Requires the participant tables prepared by Set Up Epilogue. This wrapper does not perform a participant check or set a new True/False result. Movement is asynchronous. Follow with Wait Until Map Sprites Halting as the original event does. Group range, interval and destination belong to this wrapper. Starting coordinates and movement settings come from a shared departure helper. This read-only command has no direct parameters. Native routine B2/9729.

### Send Yngvi’s Epilogue Group out of Belhalla

`Run ASM $45 / epilogue_yngvi_exit` · 1 use · Example **Chapter Final Ending**

**Read-only**

After the Yngvi ending dialogue, send the group prepared by Set Up Epilogue from Belhalla (42, 24) to (39, 31). Blue sprites move at speed 4 and start 45 ticks apart. Each sprite disappears on arrival and the game places its unit inside castle ID 0. This command starts movement without waiting for it to finish. The original event uses Wait Until Map Sprites Halting and Yield before continuing to Friege. This command skips the participant check and leaves the True/False result unchanged. No direct parameters. Read-only. Native routine B2/975E.

### Set Up Epilogue

`Run ASM $45 / setup_epilogue` · 1 use · Example **Chapter Final Ending**

**Read-only**

Prepare the final chapter epilogue. Mark save slots matching the active playthrough as completed in SRAM and update their checksums. Evaluate ending participants, regional assignments and dialogue using the epilogue rules. Clear acted/grayed and asleep deployment flags, place the selected main and supporting characters at preset regional positions, and unhide living units. Record whether participants exist outside the Belhalla group for later ending logic. This is ending initialization with persistent save effects, rather than a general scene-placement helper. Character choices and positions come from separate routines and tables. No direct parameters; read-only. Native routine B2/9396.

### Start World Map Epilogue

`Run ASM $45 / world_map_epilogue` · 1 use · Example **Chapter Final Ending**

**Read-only**

Warning! This command leaves normal chapter gameplay. Use it only at the end of an event, immediately before End Event. It sets the current chapter ID to $FFFF, fades out the chapter map and starts the world map narration about the fate of the kingdoms of Jugdral. No direct parameters. Read-only. Native routine B1/E7A1.
