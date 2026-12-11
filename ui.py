"""终端界面层：颜色、打字机、退格擦除、清屏、桌面渲染、输入封装。

设计目标是“手机 Termux 也能玩”：桌面的总宽度会跟随终端宽度，
最窄按 30 列布局，最宽不超过 44 列，避免在竖屏手机上折断。

`gameDispalay.py` 保留为兼容层，内部转到这里（旧文件名拼写错误，
新代码请用 `ui`）。
"""

from __future__ import annotations

import os
import random
import re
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

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")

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

_console = Console(emoji=True, highlight=False, legacy_windows=False)

# 打字机速度：小于 1 表示更快；0.5 为默认基准。彩蛋可临时改它，每局开局会重置。
_speed = max(0.0, float(getattr(gameConfig, "TYPRINT_SPEED_UP", 0.5)))
_fast = _speed <= 0.1


def set_speed(value: float) -> None:
    global _speed, _fast
    _speed = max(0.0, float(value))
    _fast = _speed <= 0.1


def reset_speed() -> None:
    """将打字机与停顿速度恢复为 gameConfig.TYPRINT_SPEED_UP。"""
    set_speed(float(getattr(gameConfig, "TYPRINT_SPEED_UP", 0.5)))


def get_speed() -> float:
    return _speed


def is_fast() -> bool:
    return _fast


def _pause_scale() -> float:
    """将 _speed 平滑映射到 pause 缩放倍率（基准 0.5 → 1.0；上限 2.0）。"""
    if _speed <= 0.0:
        return 0.0
    return min(2.0, _speed / 0.5)


# ---------------------------------------------------------------------------
# 基础输出与输入
# ---------------------------------------------------------------------------

def term_width() -> int:
    try:
        return shutil.get_terminal_size((80, 24)).columns
    except OSError:
        return 80


def clear(debugMode: bool | None = None) -> None:
    """清屏；未传参时默认遵循 gameConfig.debugMode（开启 debug 时保留日志）。"""
    if debugMode is None:
        debugMode = bool(getattr(gameConfig, "debugMode", False))
    if debugMode:
        return
    if sys.stdout.isatty():
        _console.clear()
    else:
        # 非交互输出环境下不调用外部 shell，直接输出空行分隔
        sys.stdout.write("\n")
        sys.stdout.flush()


def _visible_chars(text: str) -> list[tuple[str, int]]:
    """把带 ANSI 颜色的文本拆成 [(可见字符, 显示宽度)]，跳过转义序列。"""
    chars: list[tuple[str, int]] = []
    i = 0
    length = len(text)
    while i < length:
        if text[i] == "\x1b":
            match = _ANSI_RE.match(text, i)
            if match:
                i = match.end()
                continue
        char = text[i]
        width = 0 if unicodedata.combining(char) else cell_len(char)
        chars.append((char, width))
        i += 1
    return chars


def tyPrint(text: str, sleepTime: float | None = None, endWithNewLine: bool = True) -> None:
    """逐字输出；ANSI 控制序列不占用打字时间。"""
    if sleepTime is None:
        sleepTime = _speed * 0.1
    sleepTime = max(0.0, float(sleepTime))

    i = 0
    length = len(text)
    while i < length:
        if text[i] == "\x1b":
            match = _ANSI_RE.match(text, i)
            if match:
                sys.stdout.write(match.group(0))
                sys.stdout.flush()
                i = match.end()
                continue
        sys.stdout.write(text[i])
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
    """打字机打印文本，停留片刻后逐字退格擦掉（支持窄屏自动折行场景）。"""
    tyPrint(text, sleepTime=sleepTime, endWithNewLine=False)
    if hold:
        pause(hold)

    if eraseDelay is None:
        eraseDelay = (sleepTime if sleepTime is not None else _speed * 0.1) * 0.6
    eraseDelay = max(0.0, float(eraseDelay)) * _pause_scale()

    cols = max(1, term_width())
    # 预先模拟终端软换行，记录每个可见字符所在的 (行偏移, 列起点, 宽度)
    positions: list[tuple[int, int, int]] = []
    row = 0
    col = 0
    for _char, width in _visible_chars(text):
        if width <= 0:
            continue
        if col + width > cols and col > 0:
            row += 1
            col = 0
        positions.append((row, col, width))
        col += width

    cur_row = row
    for char_row, char_col, width in reversed(positions):
        if char_row < cur_row:
            # 退回上一行对应列
            sys.stdout.write(f"\x1b[{cur_row - char_row}A")
            cur_row = char_row
        # 精确定位到该字符起始列，覆写空格再回到起点
        sys.stdout.write(f"\r\x1b[{char_col}C" if char_col > 0 else "\r")
        sys.stdout.write(" " * width)
        sys.stdout.write(f"\r\x1b[{char_col}C" if char_col > 0 else "\r")
        sys.stdout.flush()
        if eraseDelay:
            time.sleep(eraseDelay)

    if cur_row > 0:
        sys.stdout.write(f"\x1b[{cur_row}A")
    sys.stdout.write("\r")
    sys.stdout.flush()

    if endWithNewLine:
        print()


def erase_line() -> None:
    """清除当前行（光标停在行首）。"""
    width = max(1, term_width() - 1)
    sys.stdout.write("\r" + " " * width + "\r")
    sys.stdout.flush()


def pause(seconds: float = 1.0) -> None:
    """停顿指定秒数，按当前速度倍率平滑缩放。"""
    if seconds <= 0:
        return
    scaled = seconds * _pause_scale()
    if scaled > 0:
        time.sleep(scaled)


def _flush_stdin() -> None:
    """清空演出的 sleep 期间残留在终端缓冲区的误触按键（仅交互 TTY 生效）。"""
    try:
        if not sys.stdin or not sys.stdin.isatty():
            return
    except (AttributeError, OSError):
        return

    if os.name == "nt":
        try:
            import msvcrt

            while msvcrt.kbhit():
                msvcrt.getwch()
        except Exception:
            pass
    else:
        try:
            import termios

            termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
        except Exception:
            pass


def ask(prompt: str = "") -> str:
    """读取一行用户输入；遇到 EOFError 直接向上传播，由主入口优雅退出。"""
    _flush_stdin()
    return input(prompt)


def wait_enter(text: str | None = None) -> None:
    if text:
        tyPrint(text)
    ask(LANG_PRESS_ENTER)


def item_name(item: str) -> str:
    return ALL_ITEM_LIST_STRING_TRANS.get(item, item)


def item_explanation(item: str) -> str:
    return ALL_ITEM_LIST_EXPLANATION_TRANS.get(item, "")


# ---------------------------------------------------------------------------
# 桌面
# ---------------------------------------------------------------------------

def _item_cells(inventory, per_line: int = 4) -> list[str]:
    cells = [f"{i}{ITEM_EMOJI.get(item, '❓')}" for i, item in enumerate(inventory)]
    if not cells:
        return [""]
    return [" ".join(cells[i : i + per_line]) for i in range(0, len(cells), per_line)]


def _fit_text(text: str, max_width: int, style: str = "") -> Text:
    """用 Rich Text 安全按显示宽度裁剪，避免劈断复合字符/Emoji。"""
    t = Text(text, style=style)
    if t.cell_len > max_width:
        t.truncate(max_width)
    return t


def _health_text(actor) -> str:
    if actor.no_heal:
        bars = "⚡" * actor.health + " 💀"
    else:
        lost = max(0, actor.max_health - actor.health)
        bars = "⚡" * actor.health + "·" * lost
    text = f"{bars} ({actor.health}/{actor.max_health})"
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

    parts = [f"🔫 [{LANG_DESK_CHAMBER_LEFT.format(count=len(game.chamber))}]"]
    if game.damage_up:
        parts.append(f"[{LANG_DESK_DAMAGE_UP}]")

    dealer_last = game.last_bullet["dealer"]
    player_last = game.last_bullet["player"]
    last_marks: list[str] = []
    if dealer_last in (LIVE, BLANK):
        last_marks.append("☠️" + ("🔴" if dealer_last == LIVE else "🔵"))
    if player_last in (LIVE, BLANK):
        last_marks.append("👤" + ("🔴" if player_last == LIVE else "🔵"))
    if last_marks:
        parts.append(f"{LANG_DESK_LAST_SHOT}:" + " ".join(last_marks))

    return "  ".join(parts)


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
    width = max(30, min(44, term_width() - 1))
    dealer = game.dealer
    player = game.player
    divider = "─" * width

    if game.mode == "tutorial":
        if game.round_no <= game.total_rounds:
            round_part = LANG_ROUND_TITLE.format(round=game.round_no, total=game.total_rounds)
        else:
            round_part = LANG_ROUND_OVERFLOW_TITLE.format(round=game.round_no)
        meta = (
            f"{LANG_STAGE_TITLE.format(stage=game.stage_no, total=game.total_stages)}"
            f" · {round_part}"
        )
    else:
        meta = LANG_FREE_ROUND_TITLE.format(round=game.round_no, total=game.total_round)

    lines: list[Text] = [Text(divider, style="dim")]

    lines.append(Text(f" ☠️ {LANG_DEALER}  {_health_text(dealer)}", style="yellow"))
    for cells in _item_cells(dealer.inventory):
        lines.append(Text("    " + cells))

    lines.append(Text(divider, style="dim"))
    gun_style = "bold red" if (game.damage_up and not show_bullet) else ""
    lines.append(_fit_text(" " + _gun_text(game, show_bullet, cheat), width, style=gun_style))
    lines.append(Text(divider, style="dim"))

    lines.append(Text(f" 👤 {LANG_PLAYER}  {_health_text(player)}", style="green"))
    for cells in _item_cells(player.inventory):
        lines.append(Text("    " + cells))

    lines.append(Text(divider, style="dim"))

    face = LANG_DESK_YOUR_TURN if player_turn else LANG_DESK_DEALER_TURN
    face_line = f" {face}  ·  {meta}"
    if cell_len(face_line) <= width:
        lines.append(Text(face_line, style="cyan"))
    else:
        # 极窄终端放不下一行，就拆成两行，别把“第几轮”截掉
        lines.append(Text(f" {face}", style="cyan"))
        lines.append(Text(f" {meta}", style="cyan"))

    _console.width = width
    _console.print(Group(*lines))
