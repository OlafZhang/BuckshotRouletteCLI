"""两个模式共用的回合流程与播报。

教程模式（三关）和普通模式（自由三局）只在“怎么组织关卡”上不同；
玩家回合、庄家回合、道具/射击的播报完全一样，所以都放这里。
"""

from __future__ import annotations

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

    ui.tyPrint(LANG_TAKE_SEAT)


def show_chamber(game: Game, cheat: bool) -> None:
    """展示弹夹（界面会打乱顺序，除非彩蛋）。"""
    ui.desk(game, show_bullet=True, cheat=cheat)
    ui.tyPrint(
        f"{LANG_BULLET_SHOW_LIVE_ATHEAD}{cText(game.remaining_live, 'red')}"
        f"{LANG_BULLET_SHOW_LIVE_ATTAIL} "
        f"{LANG_BULLET_SHOW_BLANK_ATHEAD}{cText(game.remaining_blank, 'cyan')}"
        f"{LANG_BULLET_SHOW_BLANK_ATTAIL}"
    )
    ui.pause(2.0)
    ui.clear(gameConfig.debugMode)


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
    print(f"0){LANG_PLAYER_SELECT_NO}\n1){LANG_PLAYER_SELECT_YES}")
    if ui.ask().strip() != "1":
        return

    result = game.use_item(player, index)
    _narrate_player_use(game, result)

    if result.item == "adrenaline" and result.ok:
        _player_adrenaline(game)


def _player_shoot(game: Game) -> bool:
    """玩家开枪；返回 True 表示打自己空包弹后可以继续行动。"""
    ui.tyPrint(LANG_AGAIN_IF_SHOT_SELF_BLANK)
    ui.tyPrint(LANG_PLAYER_AIM_TARGET)
    print(f"0){LANG_DEALER}\n1){LANG_SELF}")

    while True:
        raw = ui.ask(LANG_PLAYER_AIM_INPUT).strip()
        if raw not in ("0", "1"):
            continue

        target = "dealer" if raw == "0" else "player"
        ui.tyPrint(
            LANG_PLAYER_AIM_TARGET_DEALER if target == "dealer" else LANG_PLAYER_AIM_TARGET_SELF
        )

        bullet, damage, cut = game.shoot("player", target)
        if cut:
            ui.tyPrint(LANG_WIRE_CUT)

        if bullet == LIVE:
            ui.tyPrint(LANG_SOUND_BOOM)
            ui.tyPrint(LANG_PLAYER_SHOOT_LIVE)
            if target == "dealer":
                ui.tyPrint(
                    f"{LANG_DAMAGE_DEALER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_DEALER_ATTAIL}"
                )
            else:
                ui.tyPrint(
                    f"{LANG_DAMAGE_PLAYER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_PLAYER_ATTAIL}"
                )
            return False

        ui.tyPrint(LANG_SOUND_CLINK)
        ui.tyPrint(LANG_PLAYER_SHOOT_BLANK)
        if target == "player":
            ui.pause(1.0)
            return True
        return False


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
        result = game.use_item(game.player, -1)
        _narrate_player_use(game, result)
        return


def _narrate_player_use(game: Game, result) -> None:
    item = result.item
    player = game.player

    if item == "handSaw":
        if not result.ok:
            ui.tyPrint(LANG_PLAYER_HAD_USE_HANDSAW)
            return
        ui.tyPrint(LANG_PLAYER_USE_HANDSAW)
        ui.tyPrint(LANG_PLAYER_USE_HANDSAW_EXPLANATION)

    elif item == "magnifyingGlass":
        ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS)
        if not result.ok:
            ui.tyPrint(LANG_HOW_UNFORTUNATE_RED)
            return
        ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_1)
        ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)

    elif item == "handcuffs":
        if not result.ok:
            ui.tyPrint(LANG_PLAYER_HANDCUFFS_FAIL_SKIPPED)
            return
        ui.tyPrint(LANG_PLAYER_USE_HANDCUFFS)
        ui.tyPrint(LANG_PLAYER_USE_HANDCUFFS_EXPLANATION)

    elif item == "cigarette":
        ui.tyPrint(LANG_PLAYER_USE_CIGARETTE)
        if player.no_heal:
            ui.tyPrint(LANG_NO_HEAL)
        else:
            ui.tyPrint(LANG_PLAYER_USE_CIGARETTE_EXPLANATION)

    elif item == "beer":
        ui.tyPrint(LANG_PLAYER_USE_BEER)
        ui.tyPrint(LANG_PLAYER_USE_BEER_EXPLANATION)
        ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)

    elif item == "phone":
        ui.tyPrint(LANG_PLAYER_USE_PHONE)
        if result.offset < 0:
            ui.tyPrint(LANG_HOW_UNFORTUNATE_RED)
            return
        ui.tyPrint(
            f"{LANG_PLAYER_USE_PHONE_EXPLANATION_ATHEAD}{result.offset + 1}"
            f"{LANG_PLAYER_USE_PHONE_EXPLANATION_ATTAIL}",
            endWithNewLine=False,
        )
        ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)

    elif item == "adrenaline":
        ui.tyPrint(LANG_PLAYER_USE_ADRENALINE)

    elif item == "inverter":
        ui.tyPrint(LANG_PLAYER_USE_INVERTER)
        ui.tyPrint(LANG_PLAYER_USE_INVERTER_EXPLANATION)

    elif item == "expiredMedicine":
        ui.tyPrint(LANG_PLAYER_USE_EXPIREDMEDICINE)
        if result.reason == "noHeal":
            ui.tyPrint(LANG_NO_HEAL)
        elif result.reason == "success":
            ui.tyPrint(
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATHEAD}"
                f"{cText(result.value, 'green')}"
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATTAIL}"
            )
        else:
            ui.tyPrint(
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATHEAD}"
                f"{cText(abs(result.value), 'red')}"
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATTAIL}"
            )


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

    for _ in range(40):  # 防御性上限，避免 AI 逻辑出错时卡死
        if not game.chamber or game.over:
            return

        action = game.brain.next_action(game, dealer, game.player)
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
        _narrate_dealer_use(result)
        return

    if action.kind == "steal":
        if not dealer.has("adrenaline") or not game.player.has(action.item):
            return
        dealer.take(dealer.inventory.index("adrenaline"))
        ui.tyPrint(LANG_DEALER_USE_ADRENALINE)
        game.steal(dealer, game.player, game.player.inventory.index(action.item))
        ui.tyPrint(RAP_TEXT.get(action.item, ""))
        result = game.use_item(dealer, -1)
        _narrate_dealer_use(result)


def _dealer_shoot(game: Game, target: str) -> bool:
    """庄家开枪；返回 True 表示空包弹打自己后可以继续行动。"""
    ui.tyPrint(LANG_DEALER_RAISE_GUN)
    ui.tyPrint(LANG_DEALER_AIM_YOU if target == "player" else LANG_DEALER_AIM_SELF)

    bullet, damage, cut = game.shoot("dealer", target)
    if cut:
        ui.tyPrint(LANG_WIRE_CUT)

    if bullet == LIVE:
        ui.tyPrint(LANG_SOUND_BOOM)
        ui.tyPrint(LANG_DEALER_SHOOT_LIVE)
        if target == "player":
            ui.tyPrint(
                f"{LANG_DAMAGE_PLAYER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_PLAYER_ATTAIL}"
            )
        else:
            ui.tyPrint(
                f"{LANG_DAMAGE_DEALER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_DEALER_ATTAIL}"
            )
        return False

    ui.tyPrint(LANG_SOUND_CLINK)
    ui.tyPrint(LANG_DEALER_SHOOT_BLANK)
    if target == "dealer":
        ui.pause(1.0)
        return True
    return False


def _narrate_dealer_use(result) -> None:
    item = result.item

    if item == "handSaw":
        ui.tyPrint(LANG_DEALER_USE_HANDSAW)
    elif item == "magnifyingGlass":
        ui.tyPrint(LANG_DEALER_USE_MAGNIFYINGGLASS)
        if result.ok:
            ui.tyPrint(LANG_DEALER_VERY_INTERSTING)
    elif item == "handcuffs":
        ui.tyPrint(LANG_DEALER_USE_HANDCUFFS)
        ui.tyPrint(LANG_DEALER_USE_HANDCUFFS_EXPLANATION)
    elif item == "cigarette":
        ui.tyPrint(LANG_DEALER_USE_CIGARETTE)
        if result.value == 0:
            ui.tyPrint(LANG_NO_HEAL)
    elif item == "beer":
        ui.tyPrint(LANG_DEALER_USE_BEER)
        ui.tyPrint(
            LANG_DEALER_USE_BEER_IS_LIVE if result.value == LIVE else LANG_DEALER_USE_BEER_IS_BLANK
        )
    elif item == "phone":
        ui.tyPrint(LANG_DEALER_USE_PHONE)
    elif item == "inverter":
        ui.tyPrint(LANG_DEALER_USE_INVERTER)
    elif item == "expiredMedicine":
        ui.tyPrint(LANG_DEALER_USE_EXPIREDMEDICINE)
        if result.reason == "noHeal":
            ui.tyPrint(LANG_NO_HEAL)
        elif result.reason == "success":
            ui.tyPrint(
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATHEAD}{cText(result.value, 'green')}"
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATTAIL}"
            )
        else:
            ui.tyPrint(LANG_DEALER_USE_EXPIREDMEDICINE_FAIL)
            ui.tyPrint(
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATHEAD}{cText(abs(result.value), 'red')}"
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATTAIL}"
            )
    elif item == "adrenaline":
        ui.tyPrint(LANG_DEALER_USE_ADRENALINE)
