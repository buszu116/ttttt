from typing import override
import keyboard

from dearpygui import dearpygui as dpg
from trainerbase.common.keyboard import SimpleHotkeyHandler
from trainerbase.gui.helpers import add_components, simple_trainerbase_menu
from trainerbase.gui.misc import HorizontalUI, HotkeyHandlerUI, SeparatorUI, TextUI
from trainerbase.gui.objects import GameObjectUI
from trainerbase.gui.scripts import ScriptUI
from trainerbase.gui.tapper import TapperUI
from trainerbase.gui.teleport import TeleportUI
from trainerbase.gui.types import AbstractUIComponent
from trainerbase.process import kill_game_process

from gameselection import selected_game
from objects import (
    last_updated_stat,
    last_used_item_count,
)
from scripts import XPMultiplier, hp_regeneration, mana_regeneration, multiply_xp
from teleport import teleport_focused_entity_to_pc_hero, teleport_pc_hero_to_focused_entity, tp
from expui import ExpUI


def _show_desktop():
    # Pokaż pulpit (Win+D); suppress, by nie poszło dalej do gry
    keyboard.press_and_release('windows+d')


class CustomTeleportUI(TeleportUI):
    @override
    def on_clip_coords(self):
        dpg.set_clipboard_text(repr(list(self.tp.get_coords())))


class XPMultiplierUI(ScriptUI[XPMultiplier]):
    def __init__(self, script: XPMultiplier, label: str, hotkey: str | None = None, *, tts_on_hotkey: bool = True):
        super().__init__(script, label, hotkey, tts_on_hotkey=tts_on_hotkey)
        self.factor_dpg_tag = "xp_multiplier_factor"

    def add_to_ui(self) -> None:
        super().add_to_ui()
        dpg.add_slider_int(
            tag=self.factor_dpg_tag,
            label="XP Multiplier",
            min_value=1,
            max_value=10,
            clamped=True,
            default_value=self.script.factor,
            callback=self.on_multiplier_factor_update,
        )

    def on_multiplier_factor_update(self):
        self.script.factor = dpg.get_value(self.factor_dpg_tag)


@simple_trainerbase_menu("Universal Trainer for Gothic I and II Based Games", 770, 470)
def run_menu():
    with dpg.tab_bar():
        with dpg.tab(label="Main"):
            add_components(
                TextUI(f"Detected game: {selected_game.name}"),
                SeparatorUI(),
                ScriptUI(hp_regeneration, "HP Regeneration", "F6"),
                ScriptUI(mana_regeneration, "Mana Regeneration", "F7"),
                XPMultiplierUI(multiply_xp, "Multiply XP", "F8"),
                SeparatorUI(),
                GameObjectUI(
                    last_used_item_count,
                    "Last Used Item Count",
                    set_hotkey="Shift+O",
                    default_setter_input_value=999,
                ),
            )

        # USUŃ zakładki „PC Hero” i „Focused Entity” – wymóg
        # (nic tu nie dodajemy)

        with dpg.tab(label="Teleport"):
            add_components(
                HotkeyHandlerUI(
                    SimpleHotkeyHandler(teleport_focused_entity_to_pc_hero, "Shift+Alt+U"),
                    "Teleport Focused Entity to PC Hero",
                ),
                HotkeyHandlerUI(
                    SimpleHotkeyHandler(teleport_pc_hero_to_focused_entity, "Shift+Alt+Y"),
                    "Teleport PC Hero to Focused Entity",
                ),
                SeparatorUI(),
                CustomTeleportUI(tp),
            )

        with dpg.tab(label="EXP"):
            add_components(ExpUI())

        if selected_game is selected_game.NEW_BALANCE:
            with dpg.tab(label="New Balance Specific"):
                add_components(
                    TextUI("E.g. Stamina"),
                    GameObjectUI(last_updated_stat, "Last Updated Stat", default_setter_input_value=9999),
                )

        with dpg.tab(label="Misc"):
            add_components(
                HotkeyHandlerUI(SimpleHotkeyHandler(kill_game_process, "Ctrl+Alt+K"), "Kill Game Process"),
                # NOWY SKRÓT: Shift+F12 – pokaż pulpit
                HotkeyHandlerUI(SimpleHotkeyHandler(_show_desktop, "Shift+F12"), "Pokaż pulpit (minimize all)"),
                SeparatorUI(),
                TapperUI(key="F11", default_delay=0.35),
            )
