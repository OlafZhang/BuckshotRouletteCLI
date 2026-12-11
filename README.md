# Buckshot Roulette CLI(dev.)

## Introduction

Buckshot Roulette in CLI

A CLI implementation of Mike Klubnika's Buckshot Roulette game.

Original Author : Mike Klubnika

Still Developing & debuging, create an issue if you found a bug.(Simplified Chinese is preferred, followed by English)

## 简介

《恶魔轮盘》命令行版

Mike Klubnika的《恶魔轮盘》游戏的命令行界面实现

原作者: Mike Klubnika

目前仍在开发和debuging，可能存在bug，欢迎发issue（优先使用简体中文，其次是英语）

## Requirements

Python3 required, minimum supported version not tested, possibly >=3.8.

rich`[>=13.8.0]` required ,install it by this command.

    `pip install -r requirements.txt`

or install directly:

    `pip install rich>=13.8.0`

You may use `pip3` instead of `pip` on macOS/Linux.

Besides, your terminal should support Emoji display, basically all supported on Windows/macOS/Linux over SSH and terminal on GUI.

## 依赖

需要Python3，未测试具体版本，应该要求Python3.8及以上版本

需要rich`[>=13.8.0]`库，通过以下命令安装：

    `pip install -r requirements.txt`

或者直接安装：

    `pip install rich>=13.8.0`

在macOS和Linux上，你可能需要用`pip3`命令而不是`pip`。

另外，你的终端需要支持emoji显示，现在Windows/macOS/通过SSH连接的Linux命令行和Linux图形界面下的终端基本上都已支持。

## Emoji supported terminal/支持emoji的终端

    ✅：Support/支持
    ❌: Unsupport/不支持
    ⚠️：Support but have display problem/支持，但存在显示问题

| 💻 | ❓ |
| ----------- | ----------- |
| MobaXterm | ⚠️ |
| Xshell | ⚠️ |
| Termux | ✅ |
| Termius | ✅ |
| bash | ✅ |
| zsh | ✅ |
| zsh(macOS) | ✅ |
| Windows Terminal(Windows 11) | ✅ |
| cmd.exe | ⚠️ |
| CLI tty | ❌ |
| PuTTY | ⚠️ |

You may install emoji fonts or install `fonts-noto-color-emoji` package or `noto-fonts-emoji` package on Linux.

在Linux，你可能需要安装emoji字体或者安装`fonts-noto-color-emoji`或者`noto-fonts-emoji`


## 玩法

与原作玩法基本一致。

[简体中文 : 游民星空](https://www.gamersky.com/handbook/202404/1728981.shtml)

## How to play

Basically the same as the original game.

[English : Wikipedia](https://en.wikipedia.org/wiki/Buckshot_Roulette)

## Can I change Game Language?

Editing `gameConfig.py` to change game language or modify game setting according to config file comments.

You can also modify/create a language translation file `language_*LOCALECODE*.py`.

## 切换游戏语言

你可以编辑`gameConfig.py`，根据注释提示切换游戏语言或修改其他设置。

你可以修改/创建语言翻译文件`language_*LOCALECODE*.py`。

## I'am ready to play!

    `python br.py`

or

    `python3 br.py`

## 开始游戏

    `python br.py`

或者

    `python3 br.py`

## 模式

启动器里两个模式：

| 模式 | 说明 |
| --- | --- |
| 教程模式（不吃药） | 原版 Story Mode 三关，使用经典 5 种道具（手锯、放大镜、手铐、香烟、啤酒）。第一关就是教学关：2 血、没有道具，只让你熟悉射击和空包弹；庄家的台词按原作时机出现（见下）。 |
| 普通模式（吃药） | 随机三局（Double or Nothing），包含全部 9 种道具：每局随机血量（2-4）、随机子弹配比、随机道具数量（2-4），三局全胜可选择带走奖金或继续加倍。 |

教程模式的三关配表（数量固定，顺序随机）：

| 关卡 | 开局血量 | 每轮道具 | 子弹配比 |
| --- | --- | --- | --- |
| 第 1 关 | 2 | 0 | 1/2、3/2、3/2、3/3、5/2 |
| 第 2 关 | 4 | 2 | 1/1、2/2、3/2、3/3、5/2 |
| 第 3 关 | 6 | 4 | 1/2、4/4、3/2、4/2、5/3 |

- 前两关死亡会被医生救回，重试本关；第三关死亡即游戏结束。
- 庄家台词照原作本地化文件补全，出现时机也与原作一致：第一关第一次装弹时「我以未知的顺序装入子弹。」，第一关第二轮装弹时「它们按照隐藏的次序进入弹膛。」，第二关开局「我们来让事情更有趣一点……」，第三关发道具之前连续说完「终于，我们来到了最终的决战。」「没有心脏除颤器，也没有输血。」「现在，你我二人，在生与死的边缘起舞。」。重试本关不会重复念。
- 第三关血量降到 2 或以下时，头顶线缆会被剪断：血量锁在 1，之后所有回血道具都无效，再中一枪就死。
- 第二关第二轮抽道具时，会抽到一张签名处写着 GOD 的沾血生死状；打字机打完描述后会逐字退格擦掉，当没发生过。
- 玩家回合支持输入道具编号、`+` 或 `s` 开枪（举枪后必须射击，不可放下）、`?` 查看场上双方道具说明、`q` 返回主菜单。

桌面宽度会在 30~44 列之间自适应，Termux 竖屏也能完整显示；没有右侧边框，避免手机终端里 emoji 宽度不一致导致错位。

## 项目结构

- `br.py`：主菜单入口
- `color.py`：ANSI 终端着色函数（`cText`）
- `lang.py`：统一语言加载（自动加载对应的 `language_<locale>.py`）
- `core.py`：规则、状态、教程三关配表（`STAGES`）、庄家 AI（不打印、不读输入）
- `ui.py`：颜色、打字机、退格擦除、清屏、桌面渲染、输入封装
- `battle.py`：两个模式共用的玩家/庄家回合与播报
- `debug.py`：调试日志（固定英文，不参与多语言）
- `normal.py`：普通模式（随机三局，Double or Nothing）
- `tutorials.py`：教程模式（原版 Story Mode 三关）
- `gameDispalay.py`：兼容层，实际实现已移到 `ui.py`（旧文件名把 Display 拼错了）

`gameConfig.py` 里是语言、打字机速度、debug 和普通模式的随机参数；教程模式的关卡配表在 `core.py` 的 `STAGES` 里，调平衡改那里。打开 `debugMode` 会保留历史输出，并把关键状态（弹夹、道具、庄家决策）打到屏幕上——这类输出固定是英文，不走多语言。

新增语言：复制一个 `language_*.py` 并在 `gameConfig.py` 里把 `LANGUAGE` 改成对应代码即可自动加载。

## Modes

The launcher has two modes:

| Mode | Description |
| --- | --- |
| Tutorial (no pills) | The original Story Mode's three stages with the 5 classic items (Handsaw, Magnifying Glass, Handcuffs, Cigarette, Beer). Stage 1 is the tutorial: 2 health, no items; the Dealer's lines appear at the original moments (see below). |
| Normal (pills) | Three random rounds (Double or Nothing) with all 9 items: random health (2-4), random shell mix and random item count (2-4); win all three to cash out or double your prize. |

Tutorial stage table (fixed counts, random order):

| Stage | Start health | Items per round | Shells |
| --- | --- | --- | --- |
| 1 | 2 | 0 | 1/2, 3/2, 3/2, 3/3, 5/2 |
| 2 | 4 | 2 | 1/1, 2/2, 3/2, 3/3, 5/2 |
| 3 | 6 | 4 | 1/2, 4/4, 3/2, 4/2, 5/3 |

- Dying in stages 1-2 revives you and restarts that stage; dying in stage 3 ends the run.
- The Dealer's lines are taken from the game's own localization files and play at the original moments: "I INSERT THE SHELLS IN AN UNKNOWN ORDER." on stage 1's first load, "THEY ENTER THE CHAMBER IN A HIDDEN SEQUENCE." on stage 1's second load, "LET'S MAKE THIS A LITTLE MORE INTERESTING ..." at the start of stage 2, and the final-showdown lines ("LONG LAST, WE ARRIVE AT THE FINAL SHOWDOWN." / "NO MORE DEFIBRILLATORS. NO MORE BLOOD TRANSFUSIONS." / "NOW, ME AND YOU, WE ARE DANCING ON THE EDGE OF LIFE AND DEATH.") right before stage 3 deals the items. Retrying a stage does not repeat them.
- In stage 3, dropping to 2 health or below cuts the cable: health is locked to 1, all healing items stop working, and the next live shell kills.
- On round 2 of stage 2, a waiver covered in blood and signed GOD appears among the items; after the description is typed out it is erased character by character, as if it never happened.
- During your turn, enter an item index, `+` or `s` to shoot (once aimed, you must fire), `?` to inspect all items on the table, or `q` to return to the main menu.

The table adapts between 30 and 44 columns and has no right border, so emoji width differences on phone terminals do not break the layout.

## Project layout

- `br.py`: main menu
- `color.py`: ANSI coloring helper (`cText`)
- `lang.py`: central language loader (automatically imports `language_<locale>.py`)
- `core.py`: rules, state, tutorial stage tables (`STAGES`), Dealer AI (no I/O)
- `ui.py`: colors, typewriter, erase-by-backspace, screen clearing, table rendering, input helpers
- `battle.py`: turn flow and narration shared by both modes
- `debug.py`: debug logging (always English, never localized)
- `normal.py`: normal mode (three random rounds, Double or Nothing)
- `tutorials.py`: tutorial mode (original Story Mode's three stages)
- `gameDispalay.py`: compatibility shim; the implementation now lives in `ui.py`

`gameConfig.py` holds language, typewriter speed, debug and the random parameters of normal mode; tutorial balance lives in `core.STAGES`. Turning `debugMode` on keeps the scrollback and prints key state (chamber, items, Dealer decisions) to the screen — that output is always English and is not translated.

Adding a new language: copy a `language_*.py` file and set `LANGUAGE` in `gameConfig.py` to its locale code; `lang.py` loads it automatically.
