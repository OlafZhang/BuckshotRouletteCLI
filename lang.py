"""统一的多语言加载入口。

语言文件（language_<locale>.py）只负责放文本与道具译名，不参与游戏逻辑。
本模块根据 gameConfig.LANGUAGE 动态加载对应的语言包（允许新增任意合法的
language_<locale>.py，无需手动改白名单），并将公开符号与 cText 统一导出。
"""

from __future__ import annotations

import importlib
import re

from color import cText
from gameConfig import LANGUAGE

_LOCALE_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _load_locale(locale: str):
    cleaned = str(locale).strip()
    if _LOCALE_RE.match(cleaned):
        try:
            return cleaned, importlib.import_module(f"language_{cleaned}")
        except ModuleNotFoundError:
            pass
    print(f"Unsupported language '{locale}', falling back to 'en'.")
    return "en", importlib.import_module("language_en")


_locale, _module = _load_locale(LANGUAGE)

__all__ = ["cText"]
for _name, _value in list(vars(_module).items()):
    if _name.startswith("_"):
        continue
    globals()[_name] = _value
    if _name not in __all__:
        __all__.append(_name)
