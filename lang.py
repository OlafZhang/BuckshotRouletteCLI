"""统一的多语言加载入口。

语言文件（language_zhcn.py / language_en.py）只负责放文本、emoji 与
道具译名，不参与游戏逻辑。本模块根据 gameConfig.LANGUAGE 选出其中一个，
并把它的所有公开名字导出，其它模块统一 `from lang import *` 即可。

这样做的目的：原来 br.py / gameDispalay.py / normal.py 各自写了一遍
if LANGUAGE == ... 的三段式，新增语言或改名时容易漏改。现在只有这一处。
"""

import importlib

from gameConfig import LANGUAGE

_SUPPORTED = ("zhcn", "en")
_locale = LANGUAGE if LANGUAGE in _SUPPORTED else "en"

_module = importlib.import_module(f"language_{_locale}")

__all__ = []
for _name, _value in list(vars(_module).items()):
    if _name.startswith("_"):
        continue
    globals()[_name] = _value
    __all__.append(_name)

# 语言代码写错时不静默：退回英文并提示一次。
if _locale != LANGUAGE:
    print(f"Unsupported language '{LANGUAGE}', falling back to 'en'.")
