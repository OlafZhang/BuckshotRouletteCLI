"""终端界面层：颜色、打字机、退格擦除、清屏、桌面渲染、输入封装。

设计目标是“手机 Termux 也能玩”：桌面的总宽度会跟随终端宽度，
最窄按 32 列布局，最宽不超过 46 列，避免在竖屏手机上折断。

`gameDispalay.py` 保留为兼容层，内部转到这里（旧文件名拼写错误，
新代码请用 `ui`）。
"""

from __future__ import annotations

import os
import random
import shutil
import sys
import time
import unicodedata

from rich.cells import cell_len
from rich.console import Console, Group
from rich.text import Text

import gameConfig
from core import BLANK, ITEM_EMOJI, LIVE, Game
from lang import *

# ---------------------------------------------------------------------------
# 终端准备
# ---------------------------------------------------------------------------

def _prepare_streams() -> None:
    """尽量把终端切到 UTF-8，避免默认 GBK 控制台直接崩在 emoji 上。"""
    if os.name == "nt":
        try:
            os.system("chcp 65001 >nul 2>&1")
        except OSError:
            pass
    for stream in (sys.stdout, sys.stderr):
        encoding = getattr(stream, "encoding", None)
        if not encoding or encoding.lower().replace("-", "") == "utf8":
            continue
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


_prepare_streams()

# 打字机速度：小于 1 表示更快。彩蛋可以临时改它。
_speed = float(getattr(gameConfig, "TYPRINT_SPEED_UP", 0.5))
# HURRY 彩蛋会把速度压到 0.05；此时固定等待也跟着缩，才算真的“关掉特效”
_fast = _speed <= 0.1


def set_speed(value: float) -> None:
    global _speed, _fast
    _speed = max(0.0, float(value))
    _fast = _speed <= 0.1


def get_speed() -> float:
    return _speed


def is_fast() -> bool:
    return _fast


# ---------------------------------------------------------------------------
# 基础输出
# ---------------------------------------------------------------------------

def clear(debugMode: bool = False) -> None:
    if debugMode:
        return
    os.system("cls") if os.name == "nt" else os.system("clear")


def _visible_chars(text: str) -> list[tuple[str, int]]:
    """把带 ANSI 颜色的文本拆成 [(可见字符, 显示宽度)]，跳过转义序列。"""
    chars: list[tuple[str, int]] = []
    i = 0
    while i < len(text):
        char = text[i]
        if char == "\x1b":
            end = text.find("m", i)
            i = (end + 1) if end != -1 else len(text)
            continue
        width = 0 if unicodedata.combining(char) else cell_len(char)
        chars.append((char, width))
        i += 1
    return chars


def tyPrint(text: str, sleepTime: float | None = None, endWithNewLine: bool = True) -> None:
    """逐字输出；ANSI 颜色控制符不占用打字时间。"""
    if sleepTime is None:
        sleepTime = _speed * 0.1
    sleepTime = max(0.0, float(sleepTime))

    i = 0
    length = len(text)
    while i < length:
        char = text[i]
        if char == "\x1b":
            # 跳过整个 ESC[..m 片段，避免把颜色码逐字打出来
            end = text.find("m", i)
            if end == -1:
                end = length - 1
            sys.stdout.write(text[i : end + 1])
            sys.stdout.flush()
            i = end + 1
            continue
        sys.stdout.write(char)
        sys.stdout.flush()
        i += 1
        if sleepTime:
            time.sleep(sleepTime)

    if endWithNewLine:
        print()


def tyPrintErase(
    text: str,
    sleepTime: float | None = None,
    eraseDelay: float | None = None,
    hold: float = 0.9,
    endWithNewLine: bool = True,
) -> None:
    """打字机打印一行，停留片刻后逐字退格擦掉（光标会回到行首）。

    退格宽度按字符的显示宽度算，中文/emoji 不会只退一半。
    只刷单行文本；多行请分行调用。
    """
    tyPrint(text, sleepTime=sleepTime, endWithNewLine=False)
    if hold:
        time.sleep(hold * 0.2 if _fast else hold)

    if eraseDelay is None:
        eraseDelay = (sleepTime if sleepTime is not None else _speed * 0.1) * 0.6
    if _fast:
        eraseDelay *= 0.2

    for _char, width in reversed(_visible_chars(text)):
        if width <= 0:
            continue
        sys.stdout.write("\b" * width + " " * width + "\b" * width)
        sys.stdout.flush()
        if eraseDelay:
            time.sleep(eraseDelay)

    if endWithNewLine:
        print()


def erase_line() -> None:
    """清除当前行（光标停在行首）。"""
    width = max(1, shutil.get_terminal_size((80, 24)).columns - 1)
    sys.stdout.write("\r" + " " * width + "\r")
    sys.stdout.flush()


def pause(seconds: float = 1.0) -> None:
    if seconds <= 0:
        return
    # HURRY 模式下连等待也压缩，不然只快打字机、还是要干等
    time.sleep(seconds * 0.2 if _fast else seconds)


def ask(prompt: str = "") -> str:
    try:
        return input(prompt)
    except EOFError:
        return ""


def wait_enter(text: str | None = None) -> None:
    if text:
        tyPrint(text)
    ask()


def item_name(item: str) -> str:
    return ALL_ITEM_LIST_STRING_TRANS.get(item, item)


def item_explanation(item: str) -> str:
    return ALL_ITEM_LIST_EXPLANATION_TRANS.get(item, "")


# ---------------------------------------------------------------------------
# 桌面
# ---------------------------------------------------------------------------

def _term_width() -> int:
    try:
        return shutil.get_terminal_size((80, 24)).columns
    except OSError:
        return 80


def _item_cells(inventory, per_line: int = 4) -> list[str]:
    cells = [f"{i}{ITEM_EMOJI.get(item, '❓')}" for i, item in enumerate(inventory)]
    if not cells:
        return [""]
    return [" ".join(cells[i : i + per_line]) for i in range(0, len(cells), per_line)]


def _fit(text: str, max_width: int) -> str:
    """把字符串按显示宽度裁到 max_width 列（不切断宽字符）。"""
    if cell_len(text) <= max_width:
        return text
    out = []
    used = 0
    for char in text:
        width = cell_len(char)
        if used + width > max_width:
            break
        out.append(char)
        used += width
    return "".join(out)


def _health_text(actor) -> str:
    text = "⚡" * actor.health
    if actor.no_heal:
        text += " 💀"
    if actor.skip:
        text += " ⛓️"
    return text


def _gun_text(game: Game, show_bullet: bool, cheat: bool) -> str:
    if show_bullet:
        bullets = list(game.chamber)
        if not cheat:
            # 用独立于游戏逻辑的随机源打乱，避免推进 game.rng 影响牌局
            random.shuffle(bullets)
        return "🔫 " + "".join("🔴" if b == LIVE else "🔵" for b in bullets)

    dealer_last = game.last_bullet["dealer"]
    player_last = game.last_bullet["player"]
    left = "🔴 " if dealer_last == LIVE else ("🔵 " if dealer_last == BLANK else "")
    right = " 🔴" if player_last == LIVE else (" 🔵" if player_last == BLANK else "")
    return f"{left}🔫{right}"


def desk(
    game: Game,
    *,
    show_bullet: bool = False,
    cheat: bool = False,
    player_turn: bool = True,
) -> None:
    """渲染赌桌。

    故意不用右侧边框：emoji 在不同终端的实际宽度不一致，右对齐的
    边框会在手机上错位。这里用横线分区，宽度 30~44 列自适应。
    show_bullet=True 时展示弹夹：默认打乱后显示（不泄露真实顺序），
    cheat=True（彩蛋 JESUS）时按真实顺序显示。
    """
    width = max(30, min(44, _term_width() - 1))
    dealer = game.dealer
    player = game.player
    divider = "─" * width
    if game.mode == "tutorial":
        meta = (
            f"{LANG_STAGE_TITLE.format(stage=game.stage_no, total=game.total_stages)}"
            f" · {LANG_ROUND_TITLE.format(round=game.round_no, total=game.total_rounds)}"
        )
    else:
        meta = LANG_FREE_ROUND_TITLE.format(round=game.round_no, total=game.total_round)

    lines: list = [Text("─" * width, style="dim")]

    dealer_line = f" ☠️ {LANG_DEALER}  {_health_text(dealer)}"
    if game.damage_up:
        dealer_line += f"  [{LANG_DESK_DAMAGE_UP}]"
    lines.append(Text(dealer_line, style="yellow"))
    for cells in _item_cells(dealer.inventory):
        lines.append(Text("    " + cells))

    lines.append(Text(divider, style="dim"))
    lines.append(Text(_fit(" " + _gun_text(game, show_bullet, cheat), width)))
    lines.append(Text(divider, style="dim"))

    lines.append(Text(f" 👤 {LANG_PLAYER}  {_health_text(player)}", style="green"))
    for cells in _item_cells(player.inventory):
        lines.append(Text("    " + cells))

    lines.append(Text("─" * width, style="dim"))

    face = LANG_DESK_YOUR_TURN if player_turn else LANG_DESK_DEALER_TURN
    face_line = f" {face}  ·  {meta}"
    if cell_len(face_line) <= width:
        lines.append(Text(face_line, style="cyan"))
    else:
        # 极窄终端放不下一行，就拆成两行，别把“第几轮”截掉
        lines.append(Text(f" {face}", style="cyan"))
        lines.append(Text(f" {meta}", style="cyan"))

    console = Console(emoji=True, highlight=False, legacy_windows=False, width=width)
    console.print(Group(*lines))
