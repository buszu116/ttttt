import keyboard

from trainerbase.main import run

from gameselection import selected_game
from gui import run_menu
from injections import (
    gothic1_update_focused_entity_pointer,
    gothic1_update_last_used_item_count_pointer,
    gothic2_update_focused_entity_pointer,
    gothic2_update_last_used_item_count_pointer,
    update_last_updated_stat_pointer,
)
from scripts import regeneration_script_engine


def _install_global_key_blocks():
    # WYŁĄCZ: End Dash / Shift+End Dash Rollback (zastępujemy własnym użyciem End do "Stop ataku")
    keyboard.add_hotkey('end', lambda: None, suppress=True)
    keyboard.add_hotkey('shift+end', lambda: None, suppress=True)
    # WYŁĄCZ: klawisz Z (fishbot)
    keyboard.add_hotkey('z', lambda: None, suppress=True)
    # UWAGA: End jest blokowany systemowo, ale nasze handlery z suppress=True nadal działają (w ExpUI)


def on_startup():
    _install_global_key_blocks()
    regeneration_script_engine.start()

    if selected_game.is_gothic2_platform:
        gothic2_update_last_used_item_count_pointer.inject()
        gothic2_update_focused_entity_pointer.inject()

    if selected_game is selected_game.GOTHIC_I:
        gothic1_update_last_used_item_count_pointer.inject()
        gothic1_update_focused_entity_pointer.inject()

    if selected_game is selected_game.NEW_BALANCE:
        update_last_updated_stat_pointer.inject()


def on_shutdown():
    regeneration_script_engine.stop()


if __name__ == "__main__":
    run(run_menu, on_startup, on_shutdown)
