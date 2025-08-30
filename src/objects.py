from dataclasses import InitVar, dataclass, field

from trainerbase.common.helpers import suppress_memory_exceptions
from trainerbase.gameobject import GameBool, GameFloat, GameInt, GameUnsignedInt
from trainerbase.memory import Address

from gameselection import selected_game
from memory import (
    focused_entity_address,
    last_updated_stat_address,
    last_used_item_count_address,
    lock_state_offset,
    pc_hero_address,
    player_position_offset,
    xp_extra_offset,
)


@dataclass
class Position:
    base_address: InitVar[Address]
    x: GameFloat = field(init=False)
    y: GameFloat = field(init=False)
    z: GameFloat = field(init=False)

    def __post_init__(self, base_address: Address):
        self.x = GameFloat(base_address)
        self.y = GameFloat(base_address + 0x20)
        self.z = GameFloat(base_address + 0x10)


@dataclass
class Entity:
    base_address: InitVar[Address]

    hp: GameInt = field(init=False)
    max_hp: GameInt = field(init=False)
    mana: GameInt = field(init=False)
    max_mana: GameInt = field(init=False)
    strength: GameInt = field(init=False)
    dexterity: GameInt = field(init=False)
    lock_state: GameInt = field(init=False)
    xp: GameInt = field(init=False)
    xp_to_level_up: GameInt = field(init=False)
    lp: GameInt = field(init=False)
    is_dead: GameBool = field(init=False)
    position: Position = field(init=False)

    def __post_init__(self, base_address: Address):
        self.hp = GameInt(base_address + 0x0)
        self.max_hp = GameInt(base_address + 0x4)
        self.mana = GameInt(base_address + 0x8)
        self.max_mana = GameInt(base_address + 0xC)
        self.strength = GameInt(base_address + 0x10)
        self.dexterity = GameInt(base_address + 0x14)
        self.lock_state = GameInt(base_address + lock_state_offset)

        xp_address = base_address + xp_extra_offset
        self.xp = GameInt(xp_address)
        self.xp_to_level_up = GameInt(xp_address + 0x4)
        self.lp = GameInt(xp_address + 0x8)

        self.is_dead = GameBool(base_address + 0x404)
        self.position = Position(base_address + player_position_offset)

    @suppress_memory_exceptions
    def kill(self):
        self.hp.value = 0

    @suppress_memory_exceptions
    def resurrect(self):
        if selected_game.is_gothic2_platform:
            self.is_dead.value = False
        self.hp.value = self.max_hp.value if self.max_hp.value > 0 else 100

    @suppress_memory_exceptions
    def set_low_hp(self):
        self.hp.value = 1


pc_hero = Entity(pc_hero_address)
focused_entity = Entity(focused_entity_address)
last_updated_stat = GameInt(last_updated_stat_address)
last_used_item_count = GameUnsignedInt(last_used_item_count_address)
