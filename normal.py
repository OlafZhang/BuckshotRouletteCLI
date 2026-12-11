"""普通模式（吃药）：随机三局（Double or Nothing）。

和教程模式共用 battle 的回合逻辑，区别只在关卡组织：
每局血量、子弹配比、道具数量都随机，包含全部 9 种道具；
三局全胜后获得/翻倍奖金，并询问“加倍还是放弃”。
"""

from __future__ import annotations

import random

import battle
import debug
import ui
from core import Game
from lang import *

BASE_PRIZE = 70_000


def normalGameMainThread() -> None:
    ui.clear()
    name = battle.sign_waiver()
    battle.say_hello(name)
    cheat = name == "JESUS"
    prize = 0

    try:
        while True:
            game = Game(rng=random.Random(), mode="free")
            died = False

            for round_no in range(1, game.total_round + 1):
                info = game.start_free_round(round_no)
                _announce_round(game, info, cheat)

                if not _battle(game, cheat):
                    ui.tyPrint(LANG_YOU_DIED)
                    if prize > 0:
                        ui.tyPrint(LANG_PRIZE_LOST)
                        prize = 0
                    ui.pause(1.5)
                    died = True
                    break

                ui.clear()
                print(f"{name}{LANG_YOU_WIN}")
                ui.pause(1.5)

            if died:
                if not _ask_retry(dead=True):
                    return
                continue

            # 三局全胜：基础 $70,000，选择加倍则下一轮连胜奖金翻倍
            prize = BASE_PRIZE if prize == 0 else prize * 2
            ui.clear()
            ui.tyPrint(cText(LANG_PRIZE_CURRENT.format(prize=prize), "yellow"))
            if not _ask_retry(dead=False):
                ui.tyPrint(LANG_PRIZE_CASHOUT.format(prize=prize))
                ui.wait_enter()
                return
    except battle.ReturnToMenu:
        return


# ---------------------------------------------------------------------------
# 一局
# ---------------------------------------------------------------------------

def _announce_round(game: Game, info: dict, cheat: bool) -> None:
    debug.log(
        "free round=%s/%s health=%s chamber=%s player_items=%s",
        game.round_no,
        game.total_round,
        info["health"],
        game.chamber,
        info["player_items"],
    )
    ui.clear()
    ui.tyPrint(
        f"{LANG_ROUND_THIS_ATHEAD}{game.round_no}{LANG_ROUND_THIS_ATTAIL}"
        f"{LANG_ROUND_TOTAL_ATHEAD}{game.total_round}{LANG_ROUND_TOTAL_ATTAIL}"
    )
    ui.pause(2.5)
    ui.tyPrint("⚡" * info["health"])
    ui.tyPrint(f"{LANG_HEALTH_ATHEAD}{cText(info['health'], 'yellow')}{LANG_HEALTH_ATTAIL}")
    ui.pause(1.0)
    ui.tyPrint(f"{LANG_ITEM_ATHEAD}{cText(info['item_count'], 'yellow')}{LANG_ITEM_ATTAIL}")

    for item in info["player_items"]:
        ui.tyPrint(
            f"{LANG_ITEM_PLAYER_GET_ATHEAD}{cText(ui.item_name(item), 'yellow')}"
            f"{LANG_ITEM_PLAYER_GET_ATTAIL}"
        )
        ui.pause(0.8)
    if len(info["player_items"]) < info["item_count"]:
        ui.tyPrint(LANG_ITEM_OUT_OF_SPACE)
    ui.pause(0.8)

    battle.show_chamber(game, cheat)


def _reload(game: Game, cheat: bool) -> None:
    ui.clear()
    ui.tyPrint(LANG_BULLET_RELOADING)
    ui.pause(1.8)

    info = game.reload_free_round()
    debug.log(
        "free reload round=%s chamber=%s player_items=%s",
        game.round_no,
        game.chamber,
        info["player_items"],
    )

    ui.tyPrint(f"{LANG_ITEM_ATHEAD}{cText(info['item_count'], 'yellow')}{LANG_ITEM_ATTAIL}")
    for item in info["player_items"]:
        ui.tyPrint(
            f"{LANG_ITEM_PLAYER_GET_ATHEAD}{cText(ui.item_name(item), 'yellow')}"
            f"{LANG_ITEM_PLAYER_GET_ATTAIL}"
        )
        ui.pause(0.8)
    if len(info["player_items"]) < info["item_count"]:
        ui.tyPrint(LANG_ITEM_OUT_OF_SPACE)
    ui.pause(0.8)

    battle.show_chamber(game, cheat)


def _battle(game: Game, cheat: bool) -> bool:
    while not game.over:
        battle.player_turn(game, cheat)
        if game.over:
            break
        if not game.chamber:
            _reload(game, cheat)
            continue

        battle.dealer_turn(game)
        if game.over:
            break
        if not game.chamber:
            _reload(game, cheat)

    return game.player.alive


def _ask_retry(dead: bool) -> bool:
    ui.tyPrint(LANG_PLAYER_CONTINUE_DEATH if dead else LANG_PLAYER_CONTINUE_ALIVE)
    return battle.ask_yes_no(">>> ")
