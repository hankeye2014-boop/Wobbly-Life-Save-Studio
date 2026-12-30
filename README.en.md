# Wobbly Life Save Studio / 晃晃人生 · 单机存档管理器

[中文说明 / Chinese README](README.md)

> English name: **Wobbly Life Save Studio**
> 中文名: **晃晃人生 · 单机存档管理器**
> Repository: `Wobbly-Life-Save-Studio`

A free, open-source **offline save editor** for Wobbly Life (Steam, Windows) with a Chinese GUI. It parses the game's .NET BinaryFormatter (MS-NRBF) save files directly, patches only the target fields, and never injects into the game process or touches the network.

**English summary**: Edit money, statistics and player settings; merge all clothing/vehicle unlocks from a 100%-unlocked save; automatic backup before every write with one-click restore. Ships as a single-file Windows executable, and the full source is open for review.

**中文简介**：免费开源的单机存档管理器，可修改金钱、统计项与游戏设置，支持导入全解锁存档合并服饰与载具，自动备份、中文界面、单文件 exe，不注入进程、不联网、不含联机功能。

## Features

| Tab | What it does |
|---|---|
| Money & Stats | Read/write money (quick buttons for 1,000 / 10,000 / 50,000 / 999,999), snowmen destroyed, toxic barrels fed, candy canes |
| Settings | FOV, mouse sensitivity, controller vibration, invert Y, simple grab, minimap lock, character HUD |
| Unlocks | Show current unlock counts; import a 100%-unlocked save and merge every clothing/vehicle entry while keeping your own money |
| Backups | List backups, create one now, restore any selected backup, open backup folder |
| About | How the tool works and what it cannot do |

- Auto-detects the Steam save folder and supports multiple save slots
- **Automatic backup before each write**; only the target bytes change
- Full parse validation: refuses to write when the format does not match

## Usage

1. **Quit the game completely** first, otherwise it overwrites the save on exit
2. Run `WobblyStudio.exe` from Releases, or run from source (below)
3. Enter the desired amount in "Money & Stats" and apply
4. For full unlocks: open [Wobbly Life 100 Save](https://www.nexusmods.com/wobblylife/mods/133?tab=files) from the Unlocks tab, extract `PlayerData_1.sav`, then choose it and click "Merge"
5. Launch the game and load the corresponding save slot

Save location (Steam / Windows):

```
%USERPROFILE%\AppData\LocalLow\RubberBandGames\Wobbly Life\Save\
```

## Build from source

```bash
pip install PyQt5
python WobblyStudio.py

# single-file GUI build (no console window)
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name WobblyStudio WobblyStudio.py
```

Requires Python 3.8+, Windows, and `PyQt5` (`pyinstaller` only for building).

## How it works & limits

Saves are .NET `BinaryFormatter` (MS-NRBF) streams. This tool implements a read-only MS-NRBF parser to locate field offsets and writes them precisely with `struct.pack_into` — no game assemblies, no process injection.

**Not possible through the save file**:

- **Movement speed** is a runtime character property and is not stored in the save.
- **Generating every clothing/vehicle from scratch**: the wardrobe and garage store GUID lists of unlocked items, while the full GUID set is resolved dynamically by Unity Addressables at runtime. All 4,682 local bundles and the catalog (20,000+ resource GUIDs) were checked and no derivable relation to save GUIDs exists; writing guessed GUIDs can corrupt the save. Merging a real 100%-unlocked save is therefore the only reliable approach.

For movement speed and similar runtime features, the only viable path is a **BepInEx mod in your own single-player/private lobby**. Do not use this in public online lobbies.

## Disclaimer

**For single-player / offline saves only.** No online-cheat functionality is provided or planned. Provided "as is", without warranty of any kind; always back up your saves. The author is not responsible for save corruption, data loss, or any consequences of violating a game's terms of service.

## License

[MIT](LICENSE)
