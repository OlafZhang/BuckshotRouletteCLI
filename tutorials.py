"""教程模式：原版 Story Mode 三关。

第一关就是教学关（2 血、无道具），前两关死亡会被医生救回并重试本关，
第三关剪线后真死。关卡配表在 core.STAGES。
"""

from __future__ import annotations

import random

import battle
import gameConfig
import ui
from core import Game
from lang import *


def tutorialMainThread() -> None:
    ui.clear()
    name = battle.sign_waiver()
    battle.say_hello(name)
    cheat = name == "JESUS"

    game = Game(rng=random.Random(), mode="tutorial")

    for stage_no in range(1, game.total_stages + 1):
        while True:
            info = game.start_stage(stage_no)
            _announce_stage(game, info, cheat)

            if _battle(game, cheat):
                _stage_clear(name)
                break

            # 玩家死亡
            if stage_no < game.total_stages:
                _doctor_revive()
                continue  # 重试本关

            _true_death()
            return

    _all_clear()


# ---------------------------------------------------------------------------
# 关卡流程
# ---------------------------------------------------------------------------

def _announce_stage(game: Game, info: dict, cheat: bool) -> None:
    ui.clear(gameConfig.debugMode)
    ui.tyPrint(LANG_STAGE_TITLE.format(stage=game.stage_no, total=game.total_stages))
    ui.pause(4.0)
    ui.tyPrint("⚡" * info["health"])
    ui.tyPrint(f"{LANG_HEALTH_ATHEAD}{cText(info['health'], 'yellow')}{LANG_HEALTH_ATTAIL}")
    ui.pause(1.0)

    if info["item_count"]:
        ui.tyPrint(f"{LANG_ITEM_ATHEAD}{cText(info['item_count'], 'yellow')}{LANG_ITEM_ATTAIL}")
        for item in info["player_items"]:
            ui.tyPrint(
                f"{LANG_ITEM_PLAYER_GET_ATHEAD}{cText(ui.item_name(item), 'yellow')}"
                f"{LANG_ITEM_PLAYER_GET_ATTAIL}"
            )
            ui.pause(1.0)
        if len(info["player_items"]) < info["item_count"]:
            ui.tyPrint(LANG_ITEM_OUT_OF_SPACE)
    else:
        ui.tyPrint(LANG_NO_ITEMS_THIS_STAGE)
        ui.pause(1.0)

    battle.show_chamber(game, cheat)


def _battle(game: Game, cheat: bool) -> bool:
    """打到一方倒下；返回 True 表示玩家活下来。"""
    while not game.over:
        battle.player_turn(game, cheat)
        if game.over:
            break
        if not game.chamber:
            _advance_round(game, cheat)
            continue

        battle.dealer_turn(game)
        if game.over:
            break
        if not game.chamber:
            _advance_round(game, cheat)

    return game.player.alive


def _advance_round(game: Game, cheat: bool) -> None:
    """弹夹打空：进入本关下一轮，双方按关卡配置重新抽道具。"""
    ui.clear(gameConfig.debugMode)
    ui.tyPrint(LANG_BULLET_RELOADING)
    ui.pause(2.0)

    game.player.skip = False
    game.dealer.skip = False
    game.next_round()

    count = int(game.stage["items"])
    got = game.give_items(game.player, count)
    game.give_items(game.dealer, count)

    if game.stage_no == 2 and game.round_no == 2 and not game.flags.get("seen_god"):
        _god_waiver(game)

    if count:
        ui.tyPrint(f"{LANG_ITEM_ATHEAD}{cText(count, 'yellow')}{LANG_ITEM_ATTAIL}")
        for item in got:
            ui.tyPrint(
                f"{LANG_ITEM_PLAYER_GET_ATHEAD}{cText(ui.item_name(item), 'yellow')}"
                f"{LANG_ITEM_PLAYER_GET_ATTAIL}"
            )
            ui.pause(1.0)
        if len(got) < count:
            ui.tyPrint(LANG_ITEM_OUT_OF_SPACE)
        ui.pause(1.0)

    battle.show_chamber(game, cheat)


def _god_waiver(game: Game) -> None:
    """第二关第二轮抽道具时的彩蛋：一张 GOD 签名的生死状。

    按“取出道具”的口吻念完，然后逐字退格擦掉，当没发生过。
    """
    game.flags["seen_god"] = True
    text = LANG_GOD_WAIVER
    # tyPrintErase 内部会先按打字机打印，再逐字退格；不用额外再打一遍
    ui.tyPrintErase(text, sleepTime=0.02, eraseDelay=0.012, hold=2.2)
    ui.pause(1.0)


# ---------------------------------------------------------------------------
# 关间与死亡
# ---------------------------------------------------------------------------

def _doctor_revive() -> None:
    ui.clear()
    ui.tyPrint(LANG_DOCTOR_REVIVE)
    ui.pause(3.0)
    ui.tyPrint(LANG_DOCTOR_RETRY)
    ui.pause(2.0)


def _true_death() -> None:
    ui.clear()
    ui.tyPrint(LANG_TRUE_DEATH)
    ui.pause(3.0)
    ui.clear()


def _stage_clear(name: str) -> None:
    ui.clear()
    print(f"{name}{LANG_YOU_WIN}")
    ui.pause(2.5)


def _all_clear() -> None:
    ui.clear()
    ui.tyPrint(LANG_ALL_CLEAR)
    ui.wait_enter()
