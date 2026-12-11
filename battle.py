"""两个模式共用的回合流程与播报。

教程模式（三关）和普通模式（自由三局）只在“怎么组织关卡”上不同；
玩家回合、庄家回合、道具/射击的播报完全一样，所以都放这里。
"""

from __future__ import annotations

import random

import debug
import gameConfig
import ui
from core import LIVE, Game
from lang import *

RAP_TEXT = {
    "expiredMedicine": LANG_DEALER_RAP_EXPIREDMEDICINE,
    "handcuffs": LANG_DEALER_RAP_HANDCUFFS,
    "phone": LANG_DEALER_RAP_PHONE,
    "beer": LANG_DEALER_RAP_BEER,
    "cigarette": LANG_DEALER_RAP_CIGARETTE,
    "inverter": LANG_DEALER_RAP_INVERTER,
    "handSaw": LANG_DEALER_RAP_HANDSAW,
    "magnifyingGlass": LANG_DEALER_RAP_MAGNIFYINGGLASS,
}


# ---------------------------------------------------------------------------
# 开局
# ---------------------------------------------------------------------------

def sign_waiver() -> str:
    ui.tyPrint(LANG_ASK_SIGN_WAIVER)
    ui.pause(1.0)
    while True:
        name = ui.ask(LANG_SIGN_WAIVER_EXPLANATION).strip()
        if not 1 <= len(name) <= 6:
            continue
        if not name.encode("utf-8").isalpha():
            continue
        name = name.upper()
        # 你怎么能是上帝和恶魔呢？
        if name in ("GOD", "DEALER", "SATAN"):
            continue
        return name


def say_hello(name: str) -> None:
    # 彩蛋
    if name == "FOLIVO":
        # 树懒都很慢
        ui.set_speed(5)
    elif name == "HURRY":
        ui.set_speed(0.05)

    if name == "OLAF":
        # 开发者可以是恶魔
        ui.tyPrint(
            f"{LANG_SAY_HELLO_ATHEAD}{cText(LANG_DEVIL, 'yellow')} "
            f"{cText(name, 'yellow')}{LANG_SAY_HELLO_ATTAIL}"
        )
        ui.tyPrint(LANG_DEALER_VERY_INTERSTING)
    else:
        ui.tyPrint(f"{LANG_SAY_HELLO_ATHEAD}{cText(name, 'yellow')}{LANG_SAY_HELLO_ATTAIL}")

    # 先欢迎，停两秒，再让玩家坐下
    ui.pause(2.0)
    ui.tyPrint(LANG_TAKE_SEAT)
    ui.pause(1.0)


def show_chamber(game: Game, cheat: bool) -> None:
    """展示弹夹（界面会打乱顺序，除非彩蛋）。"""
    debug.log(
        "chamber=%s live=%s blank=%s", game.chamber, game.remaining_live, game.remaining_blank
    )
    ui.desk(game, show_bullet=True, cheat=cheat)
    ui.tyPrint(
        f"{LANG_BULLET_SHOW_LIVE_ATHEAD}{cText(game.remaining_live, 'red')}"
        f"{LANG_BULLET_SHOW_LIVE_ATTAIL} "
        f"{LANG_BULLET_SHOW_BLANK_ATHEAD}{cText(game.remaining_blank, 'cyan')}"
        f"{LANG_BULLET_SHOW_BLANK_ATTAIL}"
    )
    ui.pause(3.0)
    ui.clear(gameConfig.debugMode)


def _blackout(seconds: float = 2.5) -> None:
    """玩家受伤时的黑屏演出：先清屏、静默几秒，再让玩家看到扣血。

    原版中弹后画面会直接黑掉，再被起搏器电醒；这里用“清屏 + 静默”
    还原那种断片感。这段演出刻意不受 debugMode 影响——即使开着 debug
    也要先黑屏，否则扣血就只是挤在一堆日志里的普通一行。
    """
    ui.clear()
    ui.pause(seconds)


# ---------------------------------------------------------------------------
# 玩家回合
# ---------------------------------------------------------------------------

def player_turn(game: Game, cheat: bool) -> None:
    player = game.player

    ui.clear(gameConfig.debugMode)
    ui.desk(game, player_turn=True)
    if player.skip:
        ui.tyPrint(LANG_PLAYER_BEEN_SKIP)
        ui.pause(1.0)
        player.skip = False
        return

    while True:
        if not game.chamber or game.over:
            return

        ui.clear(gameConfig.debugMode)
        ui.desk(game, player_turn=True)
        choice = ui.ask(LANG_PLAYER_SELECT_ITEM_OR_SHOOT).strip()

        if choice.isdigit():
            _player_use_item(game, int(choice))
            continue

        if choice == "+":
            if _player_shoot(game):
                continue  # 打自己空包弹，继续行动
            return


def _player_use_item(game: Game, index: int) -> None:
    player = game.player
    if not 0 <= index < len(player.inventory):
        return

    item = player.inventory[index]
    ui.tyPrint(f"{cText(ui.item_name(item), 'yellow')}：{ui.item_explanation(item)}")
    ui.pause(1.0)
    print(f"0){LANG_PLAYER_SELECT_NO}\n1){LANG_PLAYER_SELECT_YES}")
    if ui.ask().strip() != "1":
        return

    result = game.use_item(player, index)
    debug.log(
        "player uses %s ok=%s consumed=%s value=%s offset=%s reason=%s",
        result.item,
        result.ok,
        result.consumed,
        result.value,
        result.offset,
        result.reason or "-",
    )
    _narrate_player_use(game, result)

    if result.item == "adrenaline" and result.ok:
        _player_adrenaline(game)


def _player_shoot(game: Game) -> bool:
    """玩家开枪；返回 True 表示打自己空包弹后可以继续行动。"""
    ui.tyPrint(LANG_AGAIN_IF_SHOT_SELF_BLANK)
    ui.tyPrint(LANG_PLAYER_AIM_TARGET)
    ui.pause(0.8)
    print(f"0){LANG_DEALER}\n1){LANG_SELF}")

    while True:
        raw = ui.ask(LANG_PLAYER_AIM_INPUT).strip()
        if raw not in ("0", "1"):
            continue

        target = "dealer" if raw == "0" else "player"
        ui.tyPrint(
            LANG_PLAYER_AIM_TARGET_DEALER if target == "dealer" else LANG_PLAYER_AIM_TARGET_SELF
        )
        # 举枪之后先停一下，别让人刚选完就听到枪响
        ui.pause(random.uniform(2.0, 4.0))

        bullet, damage, cut = game.shoot("player", target)
        debug.log("player shoot target=%s bullet=%s damage=%s cut=%s chamber=%s",
                  target, bullet, damage, cut, game.chamber)

        if bullet == LIVE:
            ui.tyPrint(LANG_SOUND_BOOM)
            ui.pause(1.0)
            ui.tyPrint(LANG_PLAYER_SHOOT_LIVE)
            ui.pause(1.0)
            if target == "dealer":
                if cut:
                    ui.tyPrint(LANG_WIRE_CUT)
                ui.tyPrint(
                    f"{LANG_DAMAGE_DEALER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_DEALER_ATTAIL}"
                )
            else:
                # 玩家自己中弹：清屏黑一下，再显示扣血（庄家不需要这个演出）
                _blackout()
                ui.tyPrint(
                    f"{LANG_DAMAGE_PLAYER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_PLAYER_ATTAIL}"
                )
                if cut:
                    ui.tyPrint(LANG_WIRE_CUT)
            ui.pause(2.5)
            return False

        ui.tyPrint(LANG_SOUND_CLINK)
        ui.pause(1.0)
        ui.tyPrint(LANG_PLAYER_SHOOT_BLANK)
        ui.pause(3.0)
        return target == "player"


def _player_adrenaline(game: Game) -> None:
    dealer = game.dealer
    if not dealer.inventory:
        ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_NOT_ITEM)
        return

    while True:
        raw = ui.ask(LANG_PLAYER_ADRENALINE_SELECT_ITEM).strip()
        if raw == "":
            return  # 放弃使用
        if not raw.isdigit():
            continue

        index = int(raw)
        if not 0 <= index < len(dealer.inventory):
            continue

        item = dealer.inventory[index]
        if item == "adrenaline":
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_ADRENALINE)
            continue
        if item == "handcuffs" and dealer.skip:
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDCUFFS_REASON, endWithNewLine=False)
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDCUFFS)
            continue
        if item == "handSaw" and game.damage_up:
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDSAW_REASON, endWithNewLine=False)
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDSAW)
            continue

        game.steal(game.player, dealer, index)
        debug.log("player adrenaline steals %s", item)
        ui.tyPrint(
            f"{LANG_PLAYER_RAP_ATHEAD}{cText(ui.item_name(item), 'yellow')}{LANG_PLAYER_RAP_ATTAIL}"
        )
        ui.pause(2.0)
        result = game.use_item(game.player, -1)
        _narrate_player_use(game, result)
        return


def _narrate_player_use(game: Game, result) -> None:
    item = result.item
    player = game.player

    if item == "handSaw":
        if not result.ok:
            ui.tyPrint(LANG_PLAYER_HAD_USE_HANDSAW)
            ui.pause(2.0)
        else:
            ui.tyPrint(LANG_PLAYER_USE_HANDSAW)
            ui.pause(1.0)
            ui.tyPrint(LANG_PLAYER_USE_HANDSAW_EXPLANATION)
            ui.pause(3.0)

    elif item == "magnifyingGlass":
        ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS)
        if not result.ok:
            ui.tyPrint(LANG_HOW_UNFORTUNATE_RED)
            ui.pause(2.0)
        else:
            ui.pause(2.0)
            ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_1)
            ui.pause(1.0)
            ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_2)
            ui.pause(random.uniform(2.0, 4.0))
            ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)
            ui.pause(3.0)

    elif item == "handcuffs":
        if not result.ok:
            ui.tyPrint(LANG_PLAYER_HANDCUFFS_FAIL_SKIPPED)
            ui.pause(2.0)
        else:
            ui.tyPrint(LANG_PLAYER_USE_HANDCUFFS)
            ui.pause(1.0)
            ui.tyPrint(LANG_PLAYER_USE_HANDCUFFS_EXPLANATION)
            ui.pause(3.0)

    elif item == "cigarette":
        ui.tyPrint(LANG_PLAYER_USE_CIGARETTE)
        ui.pause(1.0)
        if player.no_heal:
            ui.tyPrint(LANG_NO_HEAL)
        else:
            ui.tyPrint(LANG_PLAYER_USE_CIGARETTE_EXPLANATION)
        ui.pause(3.0)

    elif item == "beer":
        ui.tyPrint(LANG_PLAYER_USE_BEER)
        ui.pause(2.0)
        ui.tyPrint(LANG_PLAYER_USE_BEER_EXPLANATION)
        ui.pause(random.uniform(2.0, 4.0))
        ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)
        ui.pause(2.5)

    elif item == "phone":
        ui.tyPrint(LANG_PLAYER_USE_PHONE)
        ui.pause(2.0)
        if result.offset < 0:
            ui.tyPrint(LANG_HOW_UNFORTUNATE_RED)
            ui.pause(2.0)
        else:
            ui.tyPrint(
                f"{LANG_PLAYER_USE_PHONE_EXPLANATION_ATHEAD}{result.offset + 1}"
                f"{LANG_PLAYER_USE_PHONE_EXPLANATION_ATTAIL}",
                endWithNewLine=False,
            )
            ui.pause(random.uniform(2.0, 4.0))
            ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)
            ui.pause(3.0)

    elif item == "adrenaline":
        ui.tyPrint(LANG_PLAYER_USE_ADRENALINE)
        ui.pause(2.0)

    elif item == "inverter":
        ui.tyPrint(LANG_PLAYER_USE_INVERTER)
        ui.pause(2.0)
        ui.tyPrint(LANG_PLAYER_USE_INVERTER_EXPLANATION)
        ui.pause(2.5)

    elif item == "expiredMedicine":
        ui.tyPrint(LANG_PLAYER_USE_EXPIREDMEDICINE)
        ui.pause(2.0)
        if result.reason == "noHeal":
            ui.tyPrint(LANG_NO_HEAL)
            ui.pause(2.0)
        elif result.reason == "success":
            ui.tyPrint(
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATHEAD}"
                f"{cText(result.value, 'green')}"
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATTAIL}"
            )
            ui.pause(3.0)
        else:
            # 吃过期药品扣血：和中弹一样先黑屏，再让玩家看到扣了多少
            _blackout()
            ui.tyPrint(
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATHEAD}"
                f"{cText(abs(result.value), 'red')}"
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATTAIL}"
            )
            ui.pause(3.0)


# ---------------------------------------------------------------------------
# 庄家回合
# ---------------------------------------------------------------------------

def dealer_turn(game: Game) -> None:
    dealer = game.dealer
    if dealer.skip:
        ui.tyPrint(LANG_DEALER_BEEN_SKIP)
        ui.pause(1.0)
        dealer.skip = False
        return

    ui.clear(gameConfig.debugMode)
    ui.desk(game, player_turn=False)
    # 让对方回合的桌面停一下，别刚画完就开枪
    ui.pause(1.5)

    for _ in range(40):  # 防御性上限，避免 AI 逻辑出错时卡死
        if not game.chamber or game.over:
            return

        action = game.brain.next_action(game, dealer, game.player)
        debug.log(
            "dealer action kind=%s item=%s target=%s memory=%s",
            action.kind,
            action.item or "-",
            action.target or "-",
            game.brain.known,
        )
        if action.kind == "shoot":
            if _dealer_shoot(game, action.target):
                continue  # 空包弹打自己，继续行动
            return

        _dealer_act(game, action)


def _dealer_act(game: Game, action) -> None:
    dealer = game.dealer

    if action.kind == "use":
        if not dealer.has(action.item):
            return
        index = dealer.inventory.index(action.item)
        result = game.use_item(dealer, index)
        debug.log(
            "dealer uses %s ok=%s consumed=%s value=%s offset=%s reason=%s",
            result.item,
            result.ok,
            result.consumed,
            result.value,
            result.offset,
            result.reason or "-",
        )
        _narrate_dealer_use(result)
        return

    if action.kind == "steal":
        if not dealer.has("adrenaline") or not game.player.has(action.item):
            return
        debug.log("dealer adrenaline steals %s", action.item)
        dealer.take(dealer.inventory.index("adrenaline"))
        ui.tyPrint(LANG_DEALER_USE_ADRENALINE)
        # 抢到手 → 停一下 → 再播报使用，别让两句台词糊在一起
        ui.pause(2.0)
        game.steal(dealer, game.player, game.player.inventory.index(action.item))
        ui.tyPrint(RAP_TEXT.get(action.item, ""))
        ui.pause(2.0)
        result = game.use_item(dealer, -1)
        _narrate_dealer_use(result)


def _dealer_shoot(game: Game, target: str) -> bool:
    """庄家开枪；返回 True 表示空包弹打自己后可以继续行动。"""
    ui.tyPrint(LANG_DEALER_RAISE_GUN)
    ui.tyPrint(LANG_DEALER_AIM_YOU if target == "player" else LANG_DEALER_AIM_SELF)
    # 庄家举枪后也留出心跳的时间
    ui.pause(random.uniform(2.0, 4.0))

    bullet, damage, cut = game.shoot("dealer", target)
    debug.log("dealer shoot target=%s bullet=%s damage=%s cut=%s chamber=%s",
              target, bullet, damage, cut, game.chamber)

    if bullet == LIVE:
        ui.tyPrint(LANG_SOUND_BOOM)
        ui.pause(1.0)
        ui.tyPrint(LANG_DEALER_SHOOT_LIVE)
        ui.pause(1.0)
        if target == "player":
            # 玩家中弹：清屏黑一下，再显示扣血
            _blackout()
            ui.tyPrint(
                f"{LANG_DAMAGE_PLAYER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_PLAYER_ATTAIL}"
            )
            if cut:
                ui.tyPrint(LANG_WIRE_CUT)
        else:
            if cut:
                ui.tyPrint(LANG_WIRE_CUT)
            ui.tyPrint(
                f"{LANG_DAMAGE_DEALER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_DEALER_ATTAIL}"
            )
        ui.pause(2.5)
        return False

    ui.tyPrint(LANG_SOUND_CLINK)
    ui.pause(1.0)
    ui.tyPrint(LANG_DEALER_SHOOT_BLANK)
    ui.pause(3.0)
    return target == "dealer"


def _narrate_dealer_use(result) -> None:
    item = result.item

    if item == "handSaw":
        ui.tyPrint(LANG_DEALER_USE_HANDSAW)
        ui.pause(2.0)
    elif item == "magnifyingGlass":
        ui.tyPrint(LANG_DEALER_USE_MAGNIFYINGGLASS)
        ui.pause(2.0)
        if result.ok:
            ui.tyPrint(LANG_DEALER_VERY_INTERSTING)
            ui.pause(2.0)
    elif item == "handcuffs":
        ui.tyPrint(LANG_DEALER_USE_HANDCUFFS)
        ui.pause(2.0)
        ui.tyPrint(LANG_DEALER_USE_HANDCUFFS_EXPLANATION)
        ui.pause(2.0)
    elif item == "cigarette":
        ui.tyPrint(LANG_DEALER_USE_CIGARETTE)
        ui.pause(2.0)
        if result.value == 0:
            ui.tyPrint(LANG_NO_HEAL)
            ui.pause(2.0)
    elif item == "beer":
        ui.tyPrint(LANG_DEALER_USE_BEER)
        ui.pause(2.0)
        ui.tyPrint(
            LANG_DEALER_USE_BEER_IS_LIVE if result.value == LIVE else LANG_DEALER_USE_BEER_IS_BLANK
        )
        ui.pause(2.0)
    elif item == "phone":
        ui.tyPrint(LANG_DEALER_USE_PHONE)
        ui.pause(2.0)
    elif item == "inverter":
        ui.tyPrint(LANG_DEALER_USE_INVERTER)
        ui.pause(2.0)
    elif item == "expiredMedicine":
        ui.tyPrint(LANG_DEALER_USE_EXPIREDMEDICINE)
        ui.pause(2.0)
        if result.reason == "noHeal":
            ui.tyPrint(LANG_NO_HEAL)
            ui.pause(2.0)
        elif result.reason == "success":
            ui.tyPrint(
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATHEAD}{cText(result.value, 'green')}"
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATTAIL}"
            )
            ui.pause(2.0)
        else:
            ui.tyPrint(LANG_DEALER_USE_EXPIREDMEDICINE_FAIL)
            ui.pause(1.0)
            ui.tyPrint(
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATHEAD}{cText(abs(result.value), 'red')}"
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATTAIL}"
            )
            ui.pause(2.0)
    elif item == "adrenaline":
        ui.tyPrint(LANG_DEALER_USE_ADRENALINE)
        ui.pause(2.0)
