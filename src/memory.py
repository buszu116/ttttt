"""
Gothic 1

Possible player offsets:

- 0x46A3DC
- 0x46C570
- 0x4DBBB0 (stable)

HP offsets = [0x184]
XP extra offset = 0x198

==============================

Gothic 2, Archolos, New Balance

Possible player offsets:

- 0x4CECBC
- 0x4D0E58
- 0x6B2684 (stable)

HP offsets = [0x1B8]
XP extra offset = 0x274
"""

from trainerbase.memory import Address, allocate
from trainerbase.process import pm

from gameselection import selected_game


if selected_game is selected_game.GOTHIC_I:
    player_base_static_address = 0x4DBBB0
    player_offsets = [0x184]
    xp_extra_offset = 0x198
    player_position_offset = -0x13C
    inventory_item_count_offset = 0x2E4
    lock_state_offset = 0x8C
elif selected_game.is_gothic2_platform:
    player_base_static_address = 0x6B2684
    player_offsets = [0x1B8]
    xp_extra_offset = 0x274
    player_position_offset = -0x170
    inventory_item_count_offset = 0x32C
    lock_state_offset = 0x7C
else:
    raise ValueError(f"What offsets should I use for {selected_game}?")

pc_hero_address = Address(pm.base_address + player_base_static_address, player_offsets)

last_updated_stat_address = Address(allocate(), [0x0])
last_used_item_count_address = Address(allocate(), [inventory_item_count_offset])
focused_entity_address = Address(allocate(), player_offsets)
