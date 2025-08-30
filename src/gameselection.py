from enum import IntEnum, auto
from pathlib import Path
from time import sleep

from pymem.process import base_module
from trainerbase.logger import logger
from trainerbase.process import pm


class SelectedGame(IntEnum):
    GOTHIC_I = auto()
    GOTHIC_II = auto()
    ARCHOLOS = auto()
    NEW_BALANCE = auto()
    LEGEND_OF_AHSSUN = auto()

    @property
    def is_gothic2_platform(self):
        return self in (self.GOTHIC_II, self.ARCHOLOS, self.NEW_BALANCE, self.LEGEND_OF_AHSSUN)


def _get_game_folder_folder() -> Path:
    while (base_module_info := base_module(pm.process_handle)) is None:
        logger.debug("Failed to get the main module info, retrying...")
        sleep(0.25)
    return Path(base_module_info.filename).parent.parent


def _is_new_balance(game_folder: Path) -> bool:
    gothic_keys_file = game_folder / "System" / "Gothic_Keys.ini"
    return gothic_keys_file.exists() and "KEY_USE_FAST_STAMINA_POTION" in gothic_keys_file.read_text()


def _is_legend_of_ahssun(game_folder: Path) -> bool:
    return (game_folder / "Data" / "LoA.mod").exists()


def _detect_gothic_2_mod(game_folder: Path) -> 'SelectedGame':
    if _is_new_balance(game_folder):
        return SelectedGame.NEW_BALANCE
    elif _is_legend_of_ahssun(game_folder):
        return SelectedGame.LEGEND_OF_AHSSUN
    else:
        return SelectedGame.GOTHIC_II


def _detect_game() -> 'SelectedGame':
    game_folder = _get_game_folder_folder()
    match game_folder.name:
        case "Gothic Online" | "Gothic 2":
            selected_game = _detect_gothic_2_mod(game_folder)
        case "TheChroniclesOfMyrtana":
            selected_game = SelectedGame.ARCHOLOS
        case "gothic":
            selected_game = SelectedGame.GOTHIC_I
        case _:
            raise RuntimeError("Failed to determine the current game")
    logger.info(f"Detected game: {selected_game.name}")
    return selected_game


selected_game = _detect_game()
