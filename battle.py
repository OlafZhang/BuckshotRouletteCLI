"""两个模式共用的回合流程与播报。

教程模式（三关）和普通模式（自由三局）只在“怎么组织关卡”上不同；
玩家回合、庄家回合、道具/射击的播报完全一样，所以都放这里。
"""

from __future__ import annotations

import random

import debug
import gameConfig
import ui
from core import ITEM_EMOJI, LIVE, Game
from lang import *


class ReturnToMenu(Exception):
    """玩家在对局中途主动选择返回主菜单时抛出。"""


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


def ask_yes_no(prompt: str = ">>> ") -> bool:
    """统一的是/否确认：1/y 表示是，0/n 表示否。"""
    print(f"1) {LANG_PLAYER_CONTINUE_YES}\n0) {LANG_PLAYER_CONTINUE_NO}")
    while True:
        raw = ui.ask(prompt).strip().lower()
        if raw in ("1", "y", "yes"):
            return True
        if raw in ("0", "n", "no"):
            return False
        ui.tyPrint(LANG_INVALID_CHOICE)


# ---------------------------------------------------------------------------
# 开局
# ---------------------------------------------------------------------------

def sign_waiver() -> str:
    ui.tyPrint(LANG_ASK_SIGN_WAIVER)
    ui.pause(0.8)
    while True:
        name = ui.ask(LANG_SIGN_WAIVER_EXPLANATION).strip()
        if not 1 <= len(name) <= 6:
            ui.tyPrint(LANG_SIGN_WAIVER_INVALID_LEN)
            continue
        if not (name.isascii() and name.isalpha()):
            ui.tyPrint(LANG_SIGN_WAIVER_INVALID_CHAR)
            continue
        name = name.upper()
        # 你怎么能是上帝和恶魔呢？
        if name in ("GOD", "DEALER", "SATAN"):
            ui.tyPrint(LANG_SIGN_WAIVER_FORBIDDEN)
            continue
        return name


def say_hello(name: str) -> None:
    # 每次开局先恢复配置默认速度，防止上一局彩蛋（FOLIVO / HURRY）污染本局
    ui.reset_speed()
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

    ui.pause(1.8)
    ui.tyPrint(LANG_TAKE_SEAT)
    ui.pause(1.0)


def show_chamber(game: Game, cheat: bool) -> None:
    """展示弹夹（界面会打乱顺序，除非彩蛋）；限时展示后直接开始，不等待回车。

    4 发及以下给 3 秒，5 发及以上宽限到 4 秒，保留原作瞬间记弹的压迫感。
    """
    debug.log(
        "chamber=%s live=%s blank=%s", game.chamber, game.remaining_live, game.remaining_blank
    )
    ui.desk(game, show_bullet=True, cheat=cheat)
    ui.tyPrint(
        f"{LANG_BULLET_SHOW_LIVE_ATHEAD}{cText(game.remaining_live, 'red')}"
        f"{LANG_BULLET_SHOW_LIVE_ATTAIL}  "
        f"{LANG_BULLET_SHOW_BLANK_ATHEAD}{cText(game.remaining_blank, 'cyan')}"
        f"{LANG_BULLET_SHOW_BLANK_ATTAIL}"
    )
    ui.pause(4.0 if len(game.chamber) >= 5 else 3.0)
    ui.clear()


def _self_hit_clear() -> None:
    """玩家自己中枪或吃过期药扣血时的即时清屏演出。

    在结果台词出现的一瞬间清屏，制造突发断片冲击；
    仅用于玩家中弹与玩家吃过期药扣血，其他情况不调用。
    开启 debugMode 时不清空历史日志，改为输出分隔线提示。
    """
    if gameConfig.debugMode:
        print("\n--- [SELF HIT / CLEAR] ---\n")
        return
    ui.clear(False)


# ---------------------------------------------------------------------------
# 玩家回合
# ---------------------------------------------------------------------------

def player_turn(game: Game, cheat: bool) -> None:
    player = game.player
    debug.log(
        "turn=player begin chamber=%s p_skip=%s d_skip=%s d_immune=%s",
        game.chamber,
        player.skip,
        game.dealer.skip,
        game.dealer.cuff_immune,
    )

    if player.consume_skip():
        ui.clear()
        ui.desk(game, player_turn=True)
        ui.tyPrint(LANG_PLAYER_BEEN_SKIP)
        ui.pause(1.2)
        return

    while True:
        if not game.chamber or game.over:
            player.finish_turn()
            return

        ui.clear()
        ui.desk(game, player_turn=True)
        choice = ui.ask(LANG_PLAYER_SELECT_ITEM_OR_SHOOT).strip()
        lower = choice.lower()

        if choice.isdigit():
            _player_use_item(game, int(choice))
            continue

        if lower in ("+", "s"):
            if _player_shoot(game):
                continue  # 打自己空包弹，继续行动
            player.finish_turn()
            return

        if lower in ("?", "h", "help"):
            _show_item_help(game)
            continue

        if lower in ("q", "quit"):
            ui.tyPrint(LANG_CONFIRM_QUIT_GAME)
            if ask_yes_no():
                raise ReturnToMenu()
            continue

        if choice:
            ui.tyPrint(LANG_INVALID_CHOICE)
            ui.pause(0.8)


def _show_item_help(game: Game) -> None:
    """查看场上双方当前道具的名称与效果说明。"""
    ui.clear()
    print(cText(LANG_PLAYER_HELP_TITLE, "cyan"))
    print("")
    print(cText(LANG_PLAYER_HELP_DEALER_ITEMS, "yellow"))
    if game.dealer.inventory:
        for i, item in enumerate(game.dealer.inventory):
            emoji = ITEM_EMOJI.get(item, "❓")
            print(f"  {i}) {emoji} {cText(ui.item_name(item), 'yellow')} - {ui.item_explanation(item)}")
    else:
        print(f"  {LANG_PLAYER_HELP_NONE}")

    print("")
    print(cText(LANG_PLAYER_HELP_PLAYER_ITEMS, "green"))
    if game.player.inventory:
        for i, item in enumerate(game.player.inventory):
            emoji = ITEM_EMOJI.get(item, "❓")
            print(f"  {i}) {emoji} {cText(ui.item_name(item), 'yellow')} - {ui.item_explanation(item)}")
    else:
        print(f"  {LANG_PLAYER_HELP_NONE}")

    print("")
    ui.wait_enter()


def _player_use_item(game: Game, index: int) -> None:
    player = game.player
    if not 0 <= index < len(player.inventory):
        ui.tyPrint(LANG_INVALID_CHOICE)
        ui.pause(0.8)
        return

    item = player.inventory[index]
    ui.tyPrint(f"{cText(ui.item_name(item), 'yellow')}：{ui.item_explanation(item)}")
    ui.pause(0.5)
    print(f"1) {LANG_PLAYER_SELECT_YES}\n0) {LANG_PLAYER_SELECT_NO}")
    confirm = ui.ask(">>> ").strip().lower()
    if confirm not in ("1", "y", "yes"):
        return

    # 肾上腺素先校验是否有合法可抢目标；有目标则立刻注射消耗，不可收回
    if item == "adrenaline":
        result = game.use_item(player, index)
        debug.log(
            "player uses adrenaline ok=%s consumed=%s reason=%s",
            result.ok,
            result.consumed,
            result.reason or "-",
        )
        _narrate_player_use(game, result)
        if result.ok:
            _player_adrenaline(game)
        return

    result = game.use_item(player, index)
    debug.log(
        "player uses %s ok=%s consumed=%s value=%s offset=%s reason=%s wire_cut=%s",
        result.item,
        result.ok,
        result.consumed,
        result.value,
        result.offset,
        result.reason or "-",
        result.wire_cut,
    )
    _narrate_player_use(game, result)


def _player_shoot(game: Game) -> bool:
    """玩家开枪（举枪即落子无悔，不可取消）；返回 True 表示空包弹打自己后可继续行动。"""
    # 不吃药模式（教程）保留规则提示；吃药模式直接选目标
    if game.mode == "tutorial":
        ui.tyPrint(LANG_AGAIN_IF_SHOT_SELF_BLANK)

    ui.tyPrint(LANG_PLAYER_AIM_TARGET)
    ui.pause(0.5)
    print(f"0) {LANG_DEALER}\n1) {LANG_SELF}")

    while True:
        raw = ui.ask(LANG_PLAYER_AIM_INPUT).strip()
        if raw not in ("0", "1"):
            if raw:
                ui.tyPrint(LANG_INVALID_CHOICE)
            continue

        target = "dealer" if raw == "0" else "player"
        ui.tyPrint(
            LANG_PLAYER_AIM_TARGET_DEALER if target == "dealer" else LANG_PLAYER_AIM_TARGET_SELF
        )
        # 举枪之后先停一下，制造扳机前的紧张停顿
        ui.pause(random.uniform(2.0, 4.0))

        bullet, damage, cut = game.shoot("player", target)
        debug.log(
            "player shoot target=%s bullet=%s damage=%s cut=%s chamber=%s",
            target,
            bullet,
            damage,
            cut,
            game.chamber,
        )

        if bullet == LIVE:
            if target == "player":
                # 玩家自己中枪：在结果台词出现的一瞬间清屏！
                _self_hit_clear()
                ui.tyPrint(LANG_SOUND_BOOM)
                ui.pause(0.8)
                ui.tyPrint(LANG_PLAYER_SHOOT_LIVE)
                ui.pause(1.0)
                ui.tyPrint(
                    f"{LANG_DAMAGE_PLAYER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_PLAYER_ATTAIL}"
                )
                if cut:
                    ui.tyPrint(LANG_WIRE_CUT)
                ui.pause(2.5)
                return False

            ui.tyPrint(LANG_SOUND_BOOM)
            ui.pause(0.8)
            ui.tyPrint(LANG_PLAYER_SHOOT_LIVE)
            ui.pause(0.8)
            if cut:
                ui.tyPrint(LANG_WIRE_CUT)
            ui.tyPrint(
                f"{LANG_DAMAGE_DEALER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_DEALER_ATTAIL}"
            )
            ui.pause(2.0)
            return False

        ui.tyPrint(LANG_SOUND_CLINK)
        ui.pause(0.8)
        ui.tyPrint(LANG_PLAYER_SHOOT_BLANK)
        ui.pause(2.0)
        return target == "player"


def _player_adrenaline(game: Game) -> None:
    dealer = game.dealer
    player = game.player

    print("")
    print(cText(LANG_PLAYER_HELP_DEALER_ITEMS, "yellow"))
    for i, it in enumerate(dealer.inventory):
        emoji = ITEM_EMOJI.get(it, "❓")
        print(f"  {i}) {emoji} {cText(ui.item_name(it), 'yellow')}")

    while True:
        raw = ui.ask(LANG_PLAYER_ADRENALINE_SELECT_ITEM).strip()
        if raw == "":
            return  # 放弃使用，已注射的肾上腺素不退还
        if not raw.isdigit():
            ui.tyPrint(LANG_INVALID_CHOICE)
            continue

        index = int(raw)
        if not 0 <= index < len(dealer.inventory):
            ui.tyPrint(LANG_INVALID_CHOICE)
            continue

        item = dealer.inventory[index]
        if item == "adrenaline":
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_ADRENALINE)
            continue
        if item == "handcuffs" and not dealer.can_be_cuffed:
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDCUFFS_REASON, endWithNewLine=False)
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDCUFFS)
            continue
        if item == "handSaw" and game.damage_up:
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDSAW_REASON, endWithNewLine=False)
            ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_HANDSAW)
            continue

        game.steal(player, dealer, index)
        debug.log("player adrenaline steals %s", item)
        ui.tyPrint(
            f"{LANG_PLAYER_RAP_ATHEAD}{cText(ui.item_name(item), 'yellow')}{LANG_PLAYER_RAP_ATTAIL}"
        )
        ui.pause(1.5)
        result = game.use_item(player, -1)
        _narrate_player_use(game, result)
        return


def _narrate_player_use(game: Game, result) -> None:
    item = result.item
    player = game.player

    if item == "handSaw":
        if not result.ok:
            ui.tyPrint(LANG_PLAYER_HAD_USE_HANDSAW)
            ui.pause(1.8)
        else:
            ui.tyPrint(LANG_PLAYER_USE_HANDSAW)
            ui.pause(0.8)
            ui.tyPrint(LANG_PLAYER_USE_HANDSAW_EXPLANATION)
            ui.pause(2.0)

    elif item == "magnifyingGlass":
        ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS)
        if not result.ok:
            ui.tyPrint(LANG_HOW_UNFORTUNATE_RED)
            ui.pause(1.8)
        else:
            ui.pause(1.5)
            ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_1)
            ui.pause(0.8)
            ui.tyPrint(LANG_PLAYER_USE_MAGNIFYINGGLASS_EXPLANATION_2)
            ui.pause(random.uniform(1.5, 3.0))
            ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)
            ui.pause(2.5)

    elif item == "handcuffs":
        if not result.ok:
            if result.reason == "targetImmune":
                ui.tyPrint(LANG_PLAYER_HANDCUFFS_FAIL_IMMUNE)
            else:
                ui.tyPrint(LANG_PLAYER_HANDCUFFS_FAIL_SKIPPED)
            ui.pause(1.8)
        else:
            ui.tyPrint(LANG_PLAYER_USE_HANDCUFFS)
            ui.pause(0.8)
            ui.tyPrint(LANG_PLAYER_USE_HANDCUFFS_EXPLANATION)
            ui.pause(2.0)

    elif item == "cigarette":
        ui.tyPrint(LANG_PLAYER_USE_CIGARETTE)
        ui.pause(1.0)
        if player.no_heal:
            ui.tyPrint(LANG_NO_HEAL)
        elif result.value == 0:
            ui.tyPrint(LANG_PLAYER_USE_CIGARETTE_FULL)
        else:
            ui.tyPrint(LANG_PLAYER_USE_CIGARETTE_EXPLANATION)
        ui.pause(2.0)

    elif item == "beer":
        ui.tyPrint(LANG_PLAYER_USE_BEER)
        ui.pause(1.5)
        ui.tyPrint(LANG_PLAYER_USE_BEER_EXPLANATION)
        ui.pause(random.uniform(1.5, 3.0))
        ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)
        ui.pause(2.0)

    elif item == "phone":
        ui.tyPrint(LANG_PLAYER_USE_PHONE)
        ui.pause(1.5)
        if result.offset < 0:
            ui.tyPrint(LANG_HOW_UNFORTUNATE_RED)
            ui.pause(1.8)
        else:
            ui.tyPrint(
                f"{LANG_PLAYER_USE_PHONE_EXPLANATION_ATHEAD}{result.offset + 1}"
                f"{LANG_PLAYER_USE_PHONE_EXPLANATION_ATTAIL}",
                endWithNewLine=False,
            )
            ui.pause(random.uniform(1.5, 3.0))
            ui.tyPrint(LANG_BULLET_LIVE if result.value == LIVE else LANG_BULLET_BLANK)
            ui.pause(2.5)

    elif item == "adrenaline":
        if not result.ok:
            if result.reason == "noStealableItems":
                ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_NO_STEALABLE)
            else:
                ui.tyPrint(LANG_PLAYER_ADRENALINE_FAIL_NOT_ITEM)
            ui.pause(2.0)
        else:
            ui.tyPrint(LANG_PLAYER_USE_ADRENALINE)
            ui.pause(1.5)

    elif item == "inverter":
        ui.tyPrint(LANG_PLAYER_USE_INVERTER)
        ui.pause(1.5)
        ui.tyPrint(LANG_PLAYER_USE_INVERTER_EXPLANATION)
        ui.pause(2.0)

    elif item == "expiredMedicine":
        ui.tyPrint(LANG_PLAYER_USE_EXPIREDMEDICINE)
        ui.pause(1.8)
        if result.reason == "noHeal":
            ui.tyPrint(LANG_NO_HEAL)
            ui.pause(2.0)
        elif result.reason == "success":
            ui.tyPrint(
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATHEAD}"
                f"{cText(result.value, 'green')}"
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_SUCCESS_ATTAIL}"
            )
            ui.pause(2.5)
        else:
            # 玩家吃过期药品扣血：在结果台词出现的一瞬间清屏！
            _self_hit_clear()
            ui.tyPrint(
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATHEAD}"
                f"{cText(abs(result.value), 'red')}"
                f"{LANG_PLAYER_USE_EXPIREDMEDICINE_EXPLANATION_FAIL_ATTAIL}"
            )
            if result.wire_cut:
                ui.tyPrint(LANG_WIRE_CUT)
            ui.pause(2.5)


# ---------------------------------------------------------------------------
# 庄家回合
# ---------------------------------------------------------------------------

def dealer_turn(game: Game) -> None:
    dealer = game.dealer
    debug.log(
        "turn=dealer begin chamber=%s d_skip=%s d_immune=%s p_skip=%s",
        game.chamber,
        dealer.skip,
        dealer.cuff_immune,
        game.player.skip,
    )
    if dealer.consume_skip():
        ui.clear()
        ui.desk(game, player_turn=False)
        ui.tyPrint(LANG_DEALER_BEEN_SKIP)
        ui.pause(1.2)
        return

    for step in range(40):  # 防御性上限，避免 AI 逻辑出错时卡死
        if not game.chamber or game.over:
            dealer.finish_turn()
            return

        # 每步刷新桌面，让玩家实时看到庄家用道具/连动后的血量、双倍伤害与背包变化
        ui.clear()
        ui.desk(game, player_turn=False)
        ui.pause(1.2 if step == 0 else 0.6)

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
            dealer.finish_turn()
            return

        _dealer_act(game, action)

    dealer.finish_turn()


def _dealer_act(game: Game, action) -> None:
    dealer = game.dealer

    if action.kind == "use":
        if not dealer.has(action.item):
            return
        index = dealer.inventory.index(action.item)
        result = game.use_item(dealer, index)
        debug.log(
            "dealer uses %s ok=%s consumed=%s value=%s offset=%s reason=%s wire_cut=%s",
            result.item,
            result.ok,
            result.consumed,
            result.value,
            result.offset,
            result.reason or "-",
            result.wire_cut,
        )
        _narrate_dealer_use(result)
        return

    if action.kind == "steal":
        if not dealer.has("adrenaline") or not game.player.has(action.item):
            return
        debug.log("dealer adrenaline steals %s", action.item)
        dealer.take(dealer.inventory.index("adrenaline"))
        ui.tyPrint(LANG_DEALER_USE_ADRENALINE)
        ui.pause(1.5)
        game.steal(dealer, game.player, game.player.inventory.index(action.item))
        ui.tyPrint(RAP_TEXT.get(action.item, ""))
        ui.pause(1.5)
        result = game.use_item(dealer, -1)
        _narrate_dealer_use(result)


def _dealer_shoot(game: Game, target: str) -> bool:
    """庄家开枪；返回 True 表示空包弹打自己后可以继续行动。"""
    ui.tyPrint(LANG_DEALER_RAISE_GUN)
    ui.tyPrint(LANG_DEALER_AIM_YOU if target == "player" else LANG_DEALER_AIM_SELF)
    # 庄家举枪后留出心跳停顿
    ui.pause(random.uniform(2.0, 4.0))

    bullet, damage, cut = game.shoot("dealer", target)
    debug.log(
        "dealer shoot target=%s bullet=%s damage=%s cut=%s chamber=%s",
        target,
        bullet,
        damage,
        cut,
        game.chamber,
    )

    if bullet == LIVE:
        if target == "player":
            # 玩家自己中枪：停顿后清屏，紧接着就是枪响与扣血结果！
            _self_hit_clear()
            ui.tyPrint(LANG_SOUND_BOOM)
            ui.pause(0.8)
            ui.tyPrint(LANG_DEALER_SHOOT_LIVE)
            ui.pause(1.0)
            ui.tyPrint(
                f"{LANG_DAMAGE_PLAYER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_PLAYER_ATTAIL}"
            )
            if cut:
                ui.tyPrint(LANG_WIRE_CUT)
            ui.pause(2.5)
            return False

        ui.tyPrint(LANG_SOUND_BOOM)
        ui.pause(0.8)
        ui.tyPrint(LANG_DEALER_SHOOT_LIVE)
        ui.pause(0.8)
        if cut:
            ui.tyPrint(LANG_WIRE_CUT)
        ui.tyPrint(
            f"{LANG_DAMAGE_DEALER_ATHEAD}{cText(damage, 'red')}{LANG_DAMAGE_DEALER_ATTAIL}"
        )
        ui.pause(2.0)
        return False

    ui.tyPrint(LANG_SOUND_CLINK)
    ui.pause(0.8)
    ui.tyPrint(LANG_DEALER_SHOOT_BLANK)
    ui.pause(2.0)
    return target == "dealer"


def _narrate_dealer_use(result) -> None:
    item = result.item

    if item == "handSaw":
        ui.tyPrint(LANG_DEALER_USE_HANDSAW)
        ui.pause(1.8)
    elif item == "magnifyingGlass":
        ui.tyPrint(LANG_DEALER_USE_MAGNIFYINGGLASS)
        ui.pause(1.8)
        if result.ok:
            ui.tyPrint(LANG_DEALER_VERY_INTERSTING)
            ui.pause(1.8)
    elif item == "handcuffs":
        ui.tyPrint(LANG_DEALER_USE_HANDCUFFS)
        ui.pause(1.5)
        ui.tyPrint(LANG_DEALER_USE_HANDCUFFS_EXPLANATION)
        ui.pause(1.8)
    elif item == "cigarette":
        ui.tyPrint(LANG_DEALER_USE_CIGARETTE)
        ui.pause(1.5)
        if result.value > 0:
            ui.tyPrint(LANG_DEALER_USE_CIGARETTE_HEAL)
        else:
            ui.tyPrint(LANG_DEALER_USE_CIGARETTE_NOTHING)
        ui.pause(2.0)
    elif item == "beer":
        ui.tyPrint(LANG_DEALER_USE_BEER)
        ui.pause(1.5)
        ui.tyPrint(
            LANG_DEALER_USE_BEER_IS_LIVE if result.value == LIVE else LANG_DEALER_USE_BEER_IS_BLANK
        )
        ui.pause(1.8)
    elif item == "phone":
        ui.tyPrint(LANG_DEALER_USE_PHONE)
        ui.pause(1.8)
    elif item == "inverter":
        ui.tyPrint(LANG_DEALER_USE_INVERTER)
        ui.pause(1.8)
    elif item == "expiredMedicine":
        ui.tyPrint(LANG_DEALER_USE_EXPIREDMEDICINE)
        ui.pause(1.8)
        if result.reason == "noHeal":
            ui.tyPrint(LANG_NO_HEAL)
            ui.pause(1.8)
        elif result.reason == "success":
            ui.tyPrint(
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATHEAD}{cText(result.value, 'green')}"
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_SUCCESS_ATTAIL}"
            )
            ui.pause(1.8)
        else:
            ui.tyPrint(LANG_DEALER_USE_EXPIREDMEDICINE_FAIL)
            ui.pause(1.0)
            ui.tyPrint(
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATHEAD}{cText(abs(result.value), 'red')}"
                f"{LANG_DEALER_USE_EXPIREDMEDICINE_FAIL_ATTAIL}"
            )
            if result.wire_cut:
                ui.tyPrint(LANG_WIRE_CUT)
            ui.pause(1.8)
    elif item == "adrenaline":
        ui.tyPrint(LANG_DEALER_USE_ADRENALINE)
        ui.pause(1.5)
