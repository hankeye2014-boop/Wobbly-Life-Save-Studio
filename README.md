# 晃晃人生 · 单机存档管理器 / Wobbly Life Save Studio

[English README / 英文说明](README.en.md)

> 中文名：**晃晃人生 · 单机存档管理器**
> English name: **Wobbly Life Save Studio**
> 仓库名 / Repository: `Wobbly-Life-Save-Studio`

一个免费、开源、带中文图形界面的《晃晃人生》（Wobbly Life）**单机存档编辑工具**。直接解析游戏存档的 .NET BinaryFormatter（MS-NRBF）格式，只改动目标字段，不注入游戏进程、不联网、不含任何联机功能。

**中文简介**：这是一个给 Steam 版《晃晃人生》用的单机存档管理器，可以改金钱、统计项和游戏设置，支持导入 100% 全解锁存档来合并全部服饰与载具，每次修改前自动备份、可一键还原。界面为中文，单文件 exe 开箱即用，源码完全公开可审查。

**English summary**: A free, open-source offline save editor for Wobbly Life (Steam, Windows). Directly parses the game's .NET BinaryFormatter (MS-NRBF) save format to edit money, stats and player settings, and can merge all clothing/vehicle unlocks from a 100%-unlocked save. Chinese GUI, automatic backups, single-file Windows build, no game process injection and no networking.

## 功能 / Features

| 标签页 / Tab | 功能 / What it does |
|---|---|
| 金钱与统计 / Money & Stats | 显示与修改金钱（一键 1,000 / 10,000 / 50,000 / 999,999）、雪人摧毁数、毒桶喂食数、糖果杖计数 |
| 游戏设置 / Settings | FOV、鼠标灵敏度、手柄震动强度、反转 Y 轴、简易抓取、小地图锁定、角色 HUD 显示 |
| 全服饰 / 全载具 / Unlocks | 显示当前解锁件数；导入一份 100% 全解锁存档，合并全部服饰/载具清单，并回填你原有的金钱 |
| 备份与恢复 / Backups | 查看所有备份、立即备份、一键恢复选中备份、打开备份目录 |
| 说明 / About | 工具原理与功能边界说明 |

- 自动定位 Steam 存档，支持多存档槽切换
- **每次写入前自动备份**，只修改目标字段的若干字节，其余内容原样保留
- 完整解析校验，格式不符时提示失败而不是写坏文件

## 使用 / Usage

1. **完全退出游戏**（否则游戏退出时会把旧存档写回去）
2. 下载 Release 里的 `WobblyStudio.exe` 双击运行，或用源码运行（见下）
3. 在「金钱与统计」里输入金额并应用
4. 想要全解锁：在「全服饰 / 全载具」页打开 [Wobbly Life 100 Save](https://www.nexusmods.com/wobblylife/mods/133?tab=files) 下载一份全解锁存档，解压出 `PlayerData_1.sav`，用「选择全解锁存档」→「立即合并全解锁」
5. 重新进入游戏读取对应存档槽

存档目录（Steam / Windows）：

```
%USERPROFILE%\AppData\LocalLow\RubberBandGames\Wobbly Life\Save\
```

## 从源码运行 / Build from source

```bash
pip install PyQt5
python WobblyStudio.py

# 打包成单文件 GUI 程序（无控制台黑框）
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name WobblyStudio WobblyStudio.py
```

仅依赖 `PyQt5`（打包时另需 `pyinstaller`），Python 3.8+，Windows。

## 原理与限制 / How it works & limits

存档是 .NET `BinaryFormatter` 序列化（MS-NRBF）格式。本工具实现了一个只读 MS-NRBF 解析器来定位字段偏移，再用 `struct.pack_into` 精确写入，因此无需游戏程序集、无需注入进程。

**无法通过存档安全实现的功能**：

- **移速**：运行时角色属性，存档中没有该字段。
- **凭空生成全服饰 / 全载具**：衣柜与车库存的是已解锁物品的 GUID 列表，而全部物品的 GUID 由 Unity Addressables 在运行时动态映射。已核查游戏目录内 4682 个 bundle 与 catalog（2 万多个资源 GUID），与存档 GUID 无可推导关系；猜测并写入 GUID 会导致物品不显示甚至坏档。因此采用「导入现成全解锁存档并合并」的可靠做法。

如果你确实需要移速等功能，可行路径只有**自己当房主的单人/私房 BepInEx 模组**，请勿用于公开联机房间。

## 免责声明 / Disclaimer

本工具**仅限单人离线存档**使用，不提供、也不打算提供任何联机作弊功能。软件按「原样」提供，不附带任何担保；使用前请自行备份存档。作者不对存档损坏、数据丢失或违反游戏服务条款的后果负责。

## 许可证 / License

[MIT](LICENSE)
