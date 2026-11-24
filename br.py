"""《恶魔轮盘》命令行版 —— 主菜单入口。"""

import gameConfig
import ui
from lang import *

TITLE_ART = r"""
  ____                  _             _     ____             _       _      
 | __ ) _   _  ___  ___| |__   ___ | |_  |  _ \ ___  _   _| |_   | | ___ 
 |  _ \| | | |/ __|/ __| '_ \ / _ \| __| | |_) / _ \| | | | __|  | |/ _ \
 | |_) | |_| | (__| (__| | | | (_) | |_  |  _ < (_) | |_| | |_   | |  __/
 |____/ \__,_|\___|\___|_| |_|\___/ \__| |_| \_\___/ \__,_|\__|  |_|\___|
"""


def main() -> None:
    while True:
        ui.clear()
        print(TITLE_ART)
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


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        ui.clear()
