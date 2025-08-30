from functools import partial
from time import sleep
import math

from trainerbase.common.helpers import suppress_memory_exceptions
from trainerbase.common.teleport import Coords, Teleport, Vector3
from trainerbase.config import trainerbase_config

from gameselection import selected_game
from objects import Entity, focused_entity, pc_hero


@suppress_memory_exceptions
def teleport_entity_to_entity(to_be_teleported: Entity, to_take_coords_of: Entity):
    to_be_teleported.position.x.value = to_take_coords_of.position.x.value
    to_be_teleported.position.y.value = to_take_coords_of.position.y.value
    to_be_teleported.position.z.value = to_take_coords_of.position.z.value


teleport_config: dict[str, dict[str, Coords[float]]] = trainerbase_config["teleport"]

teleport_config[selected_game.NEW_BALANCE.name] = {
    **teleport_config[selected_game.GOTHIC_II.name],
    **teleport_config[selected_game.NEW_BALANCE.name],
}

selected_game_teleport_labels = teleport_config[selected_game.name]

tp = Teleport(
    pc_hero.position.x,
    pc_hero.position.y,
    pc_hero.position.z,
    selected_game_teleport_labels,
    dash_coefficients=Vector3(240, 240, 240),
    minimal_movement_vector_length=30,
)

teleport_focused_entity_to_pc_hero = partial(teleport_entity_to_entity, focused_entity, pc_hero)
teleport_pc_hero_to_focused_entity = partial(teleport_entity_to_entity, pc_hero, focused_entity)


def teleport_pc_hero_to_coords(x: float, y: float, z: float) -> None:
    pc_hero.position.x.value = float(x)
    pc_hero.position.y.value = float(y)
    pc_hero.position.z.value = float(z)


def move_pc_hero_to_coords(x: float, y: float, z: float, *, step: float = 30.0, delay: float = 0.012) -> None:
    x0 = float(pc_hero.position.x.value)
    y0 = float(pc_hero.position.y.value)
    z0 = float(pc_hero.position.z.value)

    dx = float(x) - x0
    dy = float(y) - y0
    dz = float(z) - z0
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    if dist < 1e-3:
        return

    steps = max(1, int(dist / step))
    for i in range(1, steps + 1):
        nx = x0 + dx * (i / steps)
        ny = y0 + dy * (i / steps)
        nz = z0 + dz * (i / steps)
        teleport_pc_hero_to_coords(nx, ny, nz)
        sleep(delay)
