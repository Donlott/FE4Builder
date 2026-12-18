"""Shared classification for the Event Editor and command reference."""

GROUPS = {
    'Script flow and timing': '2 3 4 52 253 65534 65535',
    'Flags and chapter progress': '7 8 75 76 set_permanent_flag remove_chapter_struct save_chapter_turncount',
    'Camera and screen transitions': '57 58 59 63 64 65 70 71',
    'Music and sound': '14 17 18 19 asm_stored_music asm_restore_player_phase_music',
    'Dialogue and relationships': '12 20 talk_target talk_unmarried child_talk_target modify_love_points asm_candidate_talk asm_parent_talk asm_father_match',
    'Unit loading and deployment': '35 36 40 deploy_group deploy_group_child undeploy_unit remove_unit replace_unit set_unit_position asm_hide_unit asm_alive_range asm_refresh_all_units',
    'Unit slots and movement': '66 67 asm_active_unit_coordinates 34 37 39 42 43',
    'Sprites and appearances': 'character_sprite register_group_sprites 41 asm_warp_in asm_warp_out asm_ch8_warp_in asm_ch8_warp_out asm_warp_away_slot1 asm_appearance asm_prepare_slot1_appearance asm_prepare_arion_appearance asm_place_arion_scene_appearance asm_reveal_arion_scene_appearance',
    'Factions and AI': 'load_faction_group set_faction_group set_faction_hostility change_unit_faction delete_faction_ai revive_faction_ai 68 asm_faction_death_fade_wait',
    'Castles and map changes': '13 set_unit_castle location_takeover scripted_takeover asm_castle_seizure_notice add_castle_money open_village remove_area_restriction update_locations_map_changes',
    'Items and money': 'give_item give_item_equip give_item_forced send_inventory_supply add_unit_money subtract_unit_money asm_inventory_overflow asm_item_obtained_popup asm_check_item asm_fallback_weapon',
    'Stats and results': 'add_unit_stat asm_clear_battle_data asm_stat_gains asm_stat_position asm_strength_stat_position asm_ch9_stat_position',
    'Scripted battles and effects': 'scripted_battle 23 asm_training_check asm_training_round asm_training_round2 asm_training_round3 asm_arvis_attack asm_belhalla_meteors asm_event_dance asm_holy_weapon_shine asm_julius_death_effect',
}

def command_groups(uses):
    groups = {name:[int(k) if k.isdigit() else k for k in keys.split()]
              for name, keys in GROUPS.items()}
    groups['Epilogue scenes'] = sorted(k for k in uses if 'epilogue' in str(k))
    return groups
