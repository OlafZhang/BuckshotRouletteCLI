"""ANSI 终端着色辅助函数（供各语言包与界面模块共用）。"""

from __future__ import annotations

COLORS: dict[str, str] = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
    "white": "\033[97m",
    "black": "\033[30m",
    "reset": "\033[0m",
}


def cText(text: object, color: str) -> str:
    """用指定 ANSI 颜色包裹文本；未知颜色名时原样返回。"""
    prefix = COLORS.get(color)
    if not prefix:
        return str(text)
    return f"{prefix}{text}{COLORS['reset']}"
