from typing import override

from trainerbase.common.helpers import regenerate
from trainerbase.gameobject import GameInt
from trainerbase.logger import logger
from trainerbase.scriptengine import AbstractBaseScript, ScriptEngine, system_script_engine

from objects import pc_hero


regeneration_script_engine = ScriptEngine(delay=1)


class XPMultiplier(AbstractBaseScript):
    def __init__(self, xp: GameInt, factor: int = 5):
        self.last_check_xp = -1
        self.xp = xp
        self.factor = factor

    @override
    def __call__(self):
        if 0 < self.last_check_xp < self.xp.value:
            extra_xp = (self.xp.value - self.last_check_xp) * (self.factor - 1)
            logger.debug(
                "XP Changed."
                f" Previous: {self.last_check_xp}."
                f" Current: {self.xp.value}."
                f" Factor: {self.factor}."
                f" Should be added: {extra_xp}."
            )
            self.xp.value += extra_xp
        self.last_check_xp = self.xp.value


multiply_xp = system_script_engine.register_script(XPMultiplier(pc_hero.xp))


@regeneration_script_engine.simple_script
def hp_regeneration():
    regenerate(pc_hero.hp, pc_hero.max_hp, percent=1, min_value=1)


@regeneration_script_engine.simple_script
def mana_regeneration():
    regenerate(pc_hero.mana, pc_hero.max_mana, percent=2, min_value=2)
