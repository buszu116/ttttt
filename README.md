# Universal Trainer for Gothic I and II Based Games

## Screenshots

(Might be outdated if some new feature was released)

![Main](./assets/gui_main.png)

![Objects](./assets/gui_pc_hero.png)

![Teleport](./assets/gui_focused_entity.png)

![Game Dependent](./assets/gui_teleport.png)

## Supported Game Versions

Confirmed to work on these versions. May or may not work on others.

### Gothic I

Steam, build 10298050

Supports [Steam Fix](https://worldofplayers.ru/threads/39256/), 2023-10-01

### Gothic II

Steam, build 10042765

Supports [Steam Fix](https://worldofplayers.ru/threads/39562/), 2023-08-15

### Archolos

Steam:

- build 11608980 (v1.2.10)
- build 14711187 (v1.2.11)

### New Balance

RPG Russia, tested on 4.0.12 (2024-12-10)

### Legend of Ahssûn

World of Players, v1.2.0

### Other Mods

Also tested on these mods, but there is no special support for them: e.g. exclusive features, teleport labels, etc.

- Velaya: Tale of a Warrior
- The Long Voyage Home
- Odyssee

## How To Run

### Prepare your environment (once)

1. Install [uv](https://docs.astral.sh/uv/)

    Using scoop

    ```bash
    scoop install uv
    ```

    Without scoop

    ```ps1
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    ```

2. Install [MS C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
as they are required to build some dependencies

### Run

#### Using [Make](https://www.gnu.org/software/make/)

```bash
make
```

#### If Make is not installed

```bash
uv run python src/main.py
```
