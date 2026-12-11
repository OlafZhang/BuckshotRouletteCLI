"""《恶魔轮盘》命令行版 —— 主菜单入口。"""

from __future__ import annotations

import gameConfig
import ui
from lang import *

TITLE_ART_WIDE = r"""
 ____             _        _           _     ____             _      _   _
| __ ) _   _  ___| | _____| |__   ___ | |_  |  _ \ ___  _   _| | ___| |_| |_ ___
|  _ \| | | |/ __| |/ / __| '_ \ / _ \| __| | |_) / _ \| | | | |/ _ \ __| __/ _ \
| |_) | |_| | (__|   <\__ \ | | | (_) | |_  |  _ < (_) | |_| | |  __/ |_| ||  __/
|____/ \__,_|\___|_|\_\___/_| |_|\___/ \__| |_| \_\___/ \__,_|_|\___|\__|\__\___|
"""

TITLE_ART_MEDIUM = r"""
 ____             _        _           _
| __ ) _   _  ___| | _____| |__   ___ | |_
|  _ \| | | |/ __| |/ / __| '_ \ / _ \| __|
| |_) | |_| | (__|   <\__ \ | | | (_) | |_
|____/ \__,_|\___|_|\_\___/_| |_|\___/ \__|
 ____             _      _   _
|  _ \ ___  _   _| | ___| |_| |_ ___
| |_) / _ \| | | | |/ _ \ __| __/ _ \
|  _ < (_) | |_| | |  __/ |_| ||  __/
|_| \_\___/ \__,_|_|\___|\__|\__\___|
"""

TITLE_ART_COMPACT = """
──────────────────────────────
   🔫  BUCKSHOT ROULETTE  💀
──────────────────────────────
"""


def _render_title() -> str:
    cols = ui.term_width()
    if cols >= 82:
        return TITLE_ART_WIDE
    if cols >= 46:
        return TITLE_ART_MEDIUM
    return TITLE_ART_COMPACT


def main() -> None:
    while True:
        ui.reset_speed()
        ui.clear()
        print(_render_title())
        print(f"{LANG_ENTRY_TITLE}")
        print(f"{LANG_ENTRY_SUBTITLE_1}")
        print("")
        if gameConfig.debugMode:
            print(">Debug mode enabled.<")
        print("")
        print(f"1) {LANG_ENTRY_SELECT_1}")
        print(f"2) {LANG_ENTRY_SELECT_2}")
        print(f"3) {LANG_ENTRY_SELECT_3}")

        choice = ui.ask(">>> ").strip()

        if choice == "1":
            ui.clear()
            from tutorials import tutorialMainThread

            tutorialMainThread()
        elif choice == "2":
            ui.clear()
            from normal import normalGameMainThread

            normalGameMainThread()
        elif choice == "3":
            ui.clear()
            break
        elif choice:
            ui.tyPrint(LANG_INVALID_CHOICE)
            ui.pause(0.8)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        ui.clear()
