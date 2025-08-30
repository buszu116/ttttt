from typing import Dict, List, Tuple, Optional
import time
import math
import keyboard

from dearpygui import dearpygui as dpg
from trainerbase.config import trainerbase_config
from trainerbase.gui.types import AbstractUIComponent
from trainerbase.gui.helpers import add_components
from trainerbase.gui.misc import HotkeyHandlerUI
from trainerbase.common.keyboard import SimpleHotkeyHandler

from gameselection import selected_game
from objects import pc_hero
from teleport import teleport_pc_hero_to_coords, move_pc_hero_to_coords

CoordsType = Tuple[float, float, float]


class ExpUI(AbstractUIComponent):
    DPG_TAG_PREFIX = "ExpUI_"
    # Zmieniona kolejność i nazwy (Spis Mobów -> Wyprawy na końcu)
    CATEGORIES = [
        "Spis NPC",
        "Spis teleportów",
        "Spis Questów",
        "Expowiska",
        "Spis Bossów",
        "Wyprawy",
    ]

    def __init__(self):
        # Persist w trainerbase_config (plikowa pamięć)
        self.exp_config = trainerbase_config.setdefault("exp", {})
        self.game_config = self.exp_config.setdefault(selected_game.name, {})
        for cat in self.CATEGORIES:
            self.game_config.setdefault(cat, {})

        self.name_input_tags: Dict[str, str] = {}
        self.listbox_tags: Dict[str, str] = {}
        self.coord_text_tags: Dict[str, str] = {}
        self.queue: List[Dict] = []  # element: {"action": str, "category": str, "label": str, "coords": tuple|None, "delay_ms": int}
        self.queue_table_tag = f"{self.DPG_TAG_PREFIX}queue_table"
        self.category_combo_tag = f"{self.DPG_TAG_PREFIX}category_combo"
        self.entry_combo_tag = f"{self.DPG_TAG_PREFIX}entry_combo"

        # Dodatkowe UI/tagi dla Wypraw
        self.expedition_name_input = f"{self.DPG_TAG_PREFIX}expedition_name"
        self.expedition_list = f"{self.DPG_TAG_PREFIX}expedition_list"
        self.expedition_actions_table = f"{self.DPG_TAG_PREFIX}expedition_actions"

        # Klawisze obrotu (Gothic 2)
        self.turn_left_key = 'q'
        self.turn_right_key = 'e'

        # Status ataku (PgUp/End)
        self._attack_active = False

        # Globalne hotkeye dla ataku – rejestrujemy raz
        keyboard.add_hotkey('pgup', self._start_crossbow_attack, suppress=True)
        keyboard.add_hotkey('end', self._stop_crossbow_attack, suppress=True)

    def _cat_tag(self, cat: str, suffix: str) -> str:
        slug = cat.replace(" ", "_")
        return f"{self.DPG_TAG_PREFIX}{slug}_{suffix}"

    def add_to_ui(self) -> None:
        with dpg.tab_bar():
            for cat in self.CATEGORIES:
                with dpg.tab(label=cat):
                    # Specjalna sekcja dla „Wyprawy”
                    if cat == "Wyprawy":
                        self._add_expeditions_ui()
                        dpg.add_separator()
                        dpg.add_text("Zapis i nawigacja po pozycjach (Wyprawy także zapisują współrzędne)")
                    else:
                        dpg.add_text("Zapis i nawigacja po pozycjach")

                    name_tag = self._cat_tag(cat, "name")
                    self.name_input_tags[cat] = name_tag
                    dpg.add_input_text(tag=name_tag, label="Nazwa wpisu", hint="np. Imię NPC / nazwa miejsca")

                    # ZMIANA HOTKEYÓW: [Shift+Ctrl+PageDown] zapis
                    dpg.add_button(
                        label="Zapisz bieżącą pozycję do tej listy",
                        callback=self.save_current_position,
                        user_data=cat
                    )
                    add_components(
                        HotkeyHandlerUI(
                            SimpleHotkeyHandler(lambda: self.save_current_position(None, None, cat), "Shift+Ctrl+PageDown"),
                            "Zapisz (Shift+Ctrl+PageDown)"
                        )
                    )

                    list_tag = self._cat_tag(cat, "list")
                    self.listbox_tags[cat] = list_tag
                    dpg.add_listbox(
                        tag=list_tag,
                        label="Zapisane wpisy",
                        items=list(self.game_config[cat].keys()),
                        num_items=7,
                        callback=self.on_select_entry,
                        user_data=cat
                    )

                    with dpg.group(horizontal=True):
                        go_label = "Idź (WSQE – symulacja)" if selected_game.is_gothic2_platform else "Idź (symulacja)"
                        dpg.add_button(
                            label=go_label,
                            callback=self.walk_selected,
                            user_data=cat
                        )
                        dpg.add_button(
                            label="Test – pokaż aktualne kordynaty",
                            callback=lambda s,a,u=cat: self._show_current_coords(u)
                        )

                    coord_tag = self._cat_tag(cat, "coords")
                    self.coord_text_tags[cat] = coord_tag
                    dpg.add_text(default_value="Kordynaty: -", tag=coord_tag)

        dpg.add_separator()
        dpg.add_text("Tabela akcji")

        dpg.add_combo(self.CATEGORIES, tag=self.category_combo_tag, label="Kategoria",
                      default_value=self.CATEGORIES[0], callback=self._on_category_combo_changed)
        dpg.add_combo(self._current_category_entries(), tag=self.entry_combo_tag, label="Wpis",
                      default_value=self._first_entry_or_empty())

        with dpg.group(horizontal=True):
            dpg.add_button(label="Dodaj do kolejki (Go to)", callback=self.on_add_to_queue_goto)
            dpg.add_button(label="Dodaj do kolejki (Atak z kuszy)", callback=self.on_add_to_queue_attack)

        with dpg.table(header_row=True, tag=self.queue_table_tag,
                       borders_innerH=True, borders_innerV=True, borders_outerH=True, borders_outerV=True,
                       policy=dpg.mvTable_SizingStretchProp):
            dpg.add_table_column(label="Akcja")
            dpg.add_table_column(label="Kategoria")
            dpg.add_table_column(label="Wpis")
            dpg.add_table_column(label="Kordynaty")
            dpg.add_table_column(label="Delay (m:s:ms)")  # NOWA kolumna – opóźnienie
            dpg.add_table_column(label="Usuń")

        dpg.add_button(label="Wykonaj czynności", callback=self.execute_queue)

    # --- Sekcja Wyprawy ---
    def _add_expeditions_ui(self) -> None:
        dpg.add_text("Wyprawy – twórz własne pliki z kolejkami akcji")
        with dpg.group(horizontal=True):
            dpg.add_input_text(tag=self.expedition_name_input, hint="Nazwa nowej wyprawy")
            dpg.add_button(label="Utwórz wyprawę (plik)", callback=self._create_expedition_file)
        dpg.add_listbox(
            tag=self.expedition_list,
            label="Dostępne wyprawy",
            items=list(self.game_config["Wyprawy"].keys()),
            num_items=6,
            callback=self._on_select_expedition
        )
        dpg.add_text("Akcje wyprawy (jak tabela akcji)")
        with dpg.table(header_row=True, tag=self.expedition_actions_table,
                       borders_innerH=True, borders_innerV=True, borders_outerH=True, borders_outerV=True,
                       policy=dpg.mvTable_SizingStretchProp):
            dpg.add_table_column(label="Akcja")
            dpg.add_table_column(label="Kategoria")
            dpg.add_table_column(label="Wpis")
            dpg.add_table_column(label="Kordynaty")
            dpg.add_table_column(label="Delay (m:s:ms)")
            dpg.add_table_column(label="Usuń")

    def _create_expedition_file(self):
        name = dpg.get_value(self.expedition_name_input).strip()
        if not name:
            return
        # Każda wyprawa ma własną listę akcji (kolejkę)
        self.game_config["Wyprawy"].setdefault(name, {"queue": []})
        dpg.configure_item(self.expedition_list, items=list(self.game_config["Wyprawy"].keys()))
        dpg.set_value(self.expedition_list, name)
        self._refresh_expedition_table(name)

    def _on_select_expedition(self):
        name = dpg.get_value(self.expedition_list)
        if not name:
            return
        self._refresh_expedition_table(name)

    def _refresh_expedition_table(self, expedition: str):
        children = dpg.get_item_children(self.expedition_actions_table, 1)
        if children:
            for child in children:
                dpg.delete_item(child)
        queue = self.game_config["Wyprawy"].get(expedition, {}).get("queue", [])
        for idx, item in enumerate(queue):
            with dpg.table_row(parent=self.expedition_actions_table):
                dpg.add_text(item.get("action", "?"))
                dpg.add_text(item.get("category", ""))
                dpg.add_text(item.get("label", ""))
                c = item.get("coords", (0.0, 0.0, 0.0))
                dpg.add_text(f"{c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f}")
                # Delay edytowalny (m, s, ms)
                mins_tag = f"{self.DPG_TAG_PREFIX}exp_{expedition}_{idx}_min"
                secs_tag = f"{self.DPG_TAG_PREFIX}exp_{expedition}_{idx}_sec"
                msec_tag = f"{self.DPG_TAG_PREFIX}exp_{expedition}_{idx}_msec"
                mins, secs, msec = self._ms_to_tuple(item.get("delay_ms", 0))
                with dpg.group(horizontal=True):
                    dpg.add_input_int(default_value=mins, width=60, tag=mins_tag, min_value=0, step=1)
                    dpg.add_input_int(default_value=secs, width=60, tag=secs_tag, min_value=0, step=1)
                    dpg.add_input_int(default_value=msec, width=80, tag=msec_tag, min_value=0, step=10)
                dpg.add_button(label="Usuń", callback=lambda s,a,u=(expedition, idx): self._remove_expedition_item(u))

    def _remove_expedition_item(self, data):
        expedition, index = data
        q = self.game_config["Wyprawy"][expedition]["queue"]
        if 0 <= index < len(q):
            q.pop(index)
            self._refresh_expedition_table(expedition)

    # --- Helpers kategorii/wyborów ---
    def _current_category(self) -> str:
        val = dpg.get_value(self.category_combo_tag)
        return val if val else self.CATEGORIES[0]

    def _current_category_entries(self) -> List[str]:
        return list(self.game_config[self._current_category()].keys())

    def _first_entry_or_empty(self) -> str:
        items = self._current_category_entries()
        return items[0] if items else ""

    def _on_category_combo_changed(self):
        entries = self._current_category_entries()
        dpg.configure_item(self.entry_combo_tag, items=entries)
        dpg.set_value(self.entry_combo_tag, self._first_entry_or_empty())

    # --- Operacje na wpisach ---
    def save_current_position(self, sender, app_data, user_data):
        category = user_data
        name = dpg.get_value(self.name_input_tags[category]).strip()
        if not name:
            name = f"pos_{len(self.game_config[category]) + 1}"
        coords = (
            float(pc_hero.position.x.value),
            float(pc_hero.position.y.value),
            float(pc_hero.position.z.value),
        )
        self.game_config[category][name] = list(coords)

        dpg.configure_item(self.listbox_tags[category], items=list(self.game_config[category].keys()))
        dpg.set_value(self.listbox_tags[category], name)

        if self._current_category() == category:
            self._on_category_combo_changed()

    def on_select_entry(self, sender, app_data, user_data):
        category = user_data
        label = dpg.get_value(self.listbox_tags[category])
        if not label:
            dpg.set_value(self.coord_text_tags[category], "Kordynaty: -")
            return
        coords = self.game_config[category][label]
        dpg.set_value(self.coord_text_tags[category], f"Kordynaty: {coords[0]:.2f}, {coords[1]:.2f}, {coords[2]:.2f}")

    def _get_selected_coords_in_category(self, category: str) -> Optional[Tuple[float, float, float]]:
        label = dpg.get_value(self.listbox_tags[category])
        if not label:
            return None
        x, y, z = self.game_config[category][label]
        return float(x), float(y), float(z)

    def _plane_pos(self) -> Tuple[float, float]:
        return float(pc_hero.position.x.value), float(pc_hero.position.y.value)

    def _show_current_coords(self, category: str) -> None:
        x, y, z = pc_hero.position.x.value, pc_hero.position.y.value, pc_hero.position.z.value
        dpg.set_value(self.coord_text_tags[category], f"Aktualne: {x:.2f}, {y:.2f}, {z:.2f}")

    def _sample_forward_vec(self, press_time: float = 0.035, settle: float = 0.015) -> Tuple[float, float]:
        p0x, p0y = self._plane_pos()
        keyboard.press('w'); time.sleep(press_time); keyboard.release('w')
        time.sleep(settle)
        p1x, p1y = self._plane_pos()
        vx, vy = (p1x - p0x), (p1y - p0y)
        n = math.hypot(vx, vy)
        if n < 1e-4:
            return 1.0, 0.0
        return vx / n, vy / n

    def walk_selected(self, sender, app_data, user_data):
        category = user_data
        coords = self._get_selected_coords_in_category(category)
        if not coords:
            return
        if getattr(selected_game, "is_gothic2_platform", False):
            self.wsad_walk_to_coords(*coords)  # w grze to WSQE
        else:
            move_pc_hero_to_coords(*coords)

    def wsad_walk_to_coords(self, x: float, y: float, z: float, step: float = 60.0, delay: float = 0.02):
        tx, ty = float(x), float(y)
        fwd_x, fwd_y = self._sample_forward_vec(press_time=0.03, settle=0.015)
        last_px, last_py = self._plane_pos()

        max_iters = 3000
        iters = 0
        while iters < max_iters:
            iters += 1
            px, py = self._plane_pos()
            dx, dy = tx - px, ty - py
            dist = math.hypot(dx, dy)
            if dist <= step:
                break

            dot = dx * fwd_x + dy * fwd_y
            cross = fwd_x * dy - fwd_y * dx  # >0 = cel po lewej
            angle = abs(math.atan2(cross, dot))

            move_press = min(0.12, max(0.05, 0.04 + dist / 2500.0))
            turn_press_max = move_press * 0.10
            turn_needed = angle > 0.18
            turn_press = 0.0
            turn_key = None

            if turn_needed:
                turn_press = min(turn_press_max, 0.01 + 0.05 * (angle / math.pi))
                turn_key = self.turn_left_key if cross > 0 else self.turn_right_key

            keyboard.press('w')
            if turn_key is not None and turn_press > 0.0:
                keyboard.press(turn_key)
                time.sleep(turn_press)
                keyboard.release(turn_key)
                remaining = max(0.0, move_press - turn_press)
                time.sleep(remaining)
            else:
                time.sleep(move_press)
            keyboard.release('w')

            time.sleep(delay)

            npx, npy = self._plane_pos()
            mvx, mvy = (npx - last_px), (npy - last_py)
            mvn = math.hypot(mvx, mvy)
            if mvn > 1e-4:
                fwd_x, fwd_y = mvx / mvn, mvy / mvn
            last_px, last_py = npx, npy

        for k in ('w', self.turn_left_key, self.turn_right_key):
            try:
                keyboard.release(k)
            except Exception:
                pass

    # --- Kolejka akcji ---
    def on_add_to_queue_goto(self):
        category = self._current_category()
        label = dpg.get_value(self.entry_combo_tag)
        if not label:
            return
        coords = tuple(self.game_config[category].get(label, [0.0, 0.0, 0.0]))
        self.queue.append({"action": "Go to", "category": category, "label": label, "coords": coords, "delay_ms": 0})
        self._refresh_queue_table()

    def on_add_to_queue_attack(self):
        self.queue.append({"action": "Atak", "category": "-", "label": "Atak z kuszy (PgUp/End)", "coords": None, "delay_ms": 0})
        self._refresh_queue_table()

    def _ms_to_tuple(self, ms: int) -> Tuple[int, int, int]:
        minutes = ms // 60000
        ms -= minutes * 60000
        seconds = ms // 1000
        ms -= seconds * 1000
        return minutes, seconds, ms

    def _tuple_to_ms(self, minutes: int, seconds: int, msec: int) -> int:
        return max(0, minutes) * 60000 + max(0, seconds) * 1000 + max(0, msec)

    def _refresh_queue_table(self):
        children = dpg.get_item_children(self.queue_table_tag, 1)
        if children:
            for child in children:
                dpg.delete_item(child)

        for idx, item in enumerate(self.queue):
            with dpg.table_row(parent=self.queue_table_tag):
                dpg.add_text(item["action"])
                dpg.add_text(item.get("category", ""))
                dpg.add_text(item.get("label", ""))
                coords = item.get("coords")
                if coords:
                    dpg.add_text(f"{coords[0]:.2f}, {coords[1]:.2f}, {coords[2]:.2f}")
                else:
                    dpg.add_text("-")
                # Edycja delay
                mins_tag = f"{self.DPG_TAG_PREFIX}q_{idx}_min"
                secs_tag = f"{self.DPG_TAG_PREFIX}q_{idx}_sec"
                msec_tag = f"{self.DPG_TAG_PREFIX}q_{idx}_msec"
                mins, secs, msec = self._ms_to_tuple(item.get("delay_ms", 0))
                with dpg.group(horizontal=True):
                    dpg.add_input_int(default_value=mins, width=60, tag=mins_tag, min_value=0, step=1,
                                      callback=lambda s,a,i=idx: self._on_delay_changed(i))
                    dpg.add_input_int(default_value=secs, width=60, tag=secs_tag, min_value=0, step=1,
                                      callback=lambda s,a,i=idx: self._on_delay_changed(i))
                    dpg.add_input_int(default_value=msec, width=80, tag=msec_tag, min_value=0, step=10,
                                      callback=lambda s,a,i=idx: self._on_delay_changed(i))
                dpg.add_button(
                    label="Usuń",
                    callback=self._remove_queue_item,
                    user_data=idx
                )

    def _on_delay_changed(self, idx: int):
        mins_tag = f"{self.DPG_TAG_PREFIX}q_{idx}_min"
        secs_tag = f"{self.DPG_TAG_PREFIX}q_{idx}_sec"
        msec_tag = f"{self.DPG_TAG_PREFIX}q_{idx}_msec"
        m = int(dpg.get_value(mins_tag) or 0)
        s = int(dpg.get_value(secs_tag) or 0)
        ms = int(dpg.get_value(msec_tag) or 0)
        self.queue[idx]["delay_ms"] = self._tuple_to_ms(m, s, ms)

    def _remove_queue_item(self, sender, app_data, user_data):
        index = user_data
        if 0 <= index < len(self.queue):
            self.queue.pop(index)
            self._refresh_queue_table()

    def execute_queue(self):
        # Wykonywanie opóźnień i akcji
        for item in list(self.queue):
            delay_ms = int(item.get("delay_ms", 0))
            if delay_ms > 0:
                time.sleep(delay_ms / 1000.0)

            if item["action"] == "Go to":
                coords = item.get("coords")
                if coords:
                    self.wsad_walk_to_coords(coords[0], coords[1], coords[2])
            elif item["action"] == "Atak":
                self._start_crossbow_attack()
                # krótki „pik”, by od razu zaczął
                time.sleep(0.1)

    # --- Atak z kuszy (PgUp / End) ---
    def _start_crossbow_attack(self):
        if self._attack_active:
            return
        self._attack_active = True
        # Wciśnij Ctrl + W i trzymaj
        keyboard.press('ctrl')
        keyboard.press('w')

    def _stop_crossbow_attack(self):
        if not self._attack_active:
            return
        self._attack_active = False
        # Puść Ctrl + W
        try:
            keyboard.release('w')
        finally:
            keyboard.release('ctrl')
