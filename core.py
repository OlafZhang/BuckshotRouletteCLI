"""游戏核心规则：状态、物品效果、庄家 AI。

这个模块不打印任何东西，也不读取输入，只做三件事：

* Actor       —— 参战者（生命值、道具、是否被跳过）
* Game        —— 一局游戏的全部状态（弹夹、增伤、上一颗子弹、装填、发道具）
* DealerBrain —— 庄家 AI，只返回“想做什么”，由界面层执行并播报

关卡结构照原版 Story Mode：三关连续，每关有固定的“轮次表”
（子弹数量固定、顺序随机），第一关就是教学关，不分配道具。
配表来自社区还原源码 main.tscn 里的 RoundClass 资源。
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from gameConfig import HEALTH_RANGE, INIT_BULLET_LIST, ITEM_RANGE, TOTAL_ROUND, USE_RANDOM_BULLET

# 道具数量上限（原作是 8 格）
MAX_ITEMS = 8

LIVE = 1
BLANK = 0

# 原版三关配表。
#   health : 每关开局双方血量
#   items  : 每轮开始前各抽几件道具
#   wire   : 第三关“剪线”机制：血量 <= 2 时锁 1 血并永久禁疗
#   rounds : ((实弹, 空包弹), ...) 每轮的固定配比，顺序随机
STAGES = (
    {
        "name": "stage1",
        "health": 2,
        "items": 0,
        "wire": False,
        "rounds": ((1, 2), (3, 2), (3, 2), (3, 3), (5, 2)),
    },
    {
        "name": "stage2",
        "health": 4,
        "items": 2,
        "wire": False,
        "rounds": ((1, 1), (2, 2), (3, 2), (3, 3), (5, 2)),
    },
    {
        "name": "stage3",
        "health": 6,
        "items": 4,
        "wire": True,
        "rounds": ((1, 2), (4, 4), (3, 2), (4, 2), (5, 3)),
    },
)

ITEM_KEYS = (
    "handSaw",
    "magnifyingGlass",
    "handcuffs",
    "cigarette",
    "beer",
    "phone",
    "adrenaline",
    "inverter",
    "expiredMedicine",
)

ITEM_EMOJI = {
    "handSaw": "🔪",
    "magnifyingGlass": "🔍",
    "handcuffs": "⛓️‍💥",
    "cigarette": "🚬",
    "beer": "🍺",
    "phone": "📱",
    "adrenaline": "💉",
    "inverter": "🔄️",
    "expiredMedicine": "💊",
}


class Actor:
    """参战者：玩家和庄家共用。"""

    def __init__(self, key: str, health: int):
        self.key = key
        self.max_health = max(1, health)
        self.health = self.max_health
        self.inventory: list[str] = []
        self.skip = False
        # 第三关剪线后永久禁疗
        self.no_heal = False

    @property
    def alive(self) -> bool:
        return self.health > 0

    def heal(self, amount: int) -> int:
        """回复生命值，返回实际回复量（不会超过上限；剪线后固定为 0）。"""
        if self.no_heal:
            return 0
        before = self.health
        self.health = min(self.max_health, self.health + amount)
        return self.health - before

    def harm(self, amount: int) -> int:
        """扣除生命值，返回实际扣除量（不会低于 0）。"""
        before = self.health
        self.health = max(0, self.health - amount)
        return before - self.health

    def has(self, item: str) -> bool:
        return item in self.inventory

    def count(self, item: str) -> int:
        return self.inventory.count(item)

    def add(self, item: str) -> bool:
        if len(self.inventory) >= MAX_ITEMS:
            return False
        self.inventory.append(item)
        return True

    def take(self, index: int) -> str:
        return self.inventory.pop(index)

    def reset(self, health: int) -> None:
        self.max_health = max(1, health)
        self.health = self.max_health
        self.inventory = []
        self.skip = False
        self.no_heal = False


@dataclass
class UseResult:
    """使用一件道具的结果，界面层据此决定播报哪句话。"""

    item: str
    ok: bool = True
    consumed: bool = True
    value: int = 0
    offset: int = -1
    reason: str = ""

    @property
    def bullet(self) -> int:
        """对放大镜/啤酒/手机/逆转器而言，value 是子弹类型。"""
        return self.value


@dataclass
class Action:
    """庄家 AI 的一个动作：use 用自己的道具，steal 用肾上腺素抢玩家的，shoot 是开枪。"""

    kind: str
    item: str = ""
    target: str = ""


class DealerBrain:
    """庄家的记忆与决策。

    known 的 key 是“距离当前枪膛里这颗子弹还有几发”（0 表示就是这颗）。
    每次开枪/退膛，所有 key 左移一位；这样不需要维护绝对下标，
    也就不会出现旧版里退膛后记忆整体错位的问题。
    """

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.known: dict[int, int] = {}

    def reset(self) -> None:
        self.known = {}

    def remember(self, offset: int, bullet: int) -> None:
        if offset >= 0 and bullet in (LIVE, BLANK):
            self.known[offset] = bullet

    def advance(self) -> None:
        """弹夹前进一发：记忆整体左移。"""
        self.known = {k - 1: v for k, v in self.known.items() if k - 1 >= 0}

    def forget(self, offset: int = 0) -> None:
        self.known.pop(offset, None)

    def knows_current(self) -> bool:
        return 0 in self.known

    def believe(self, game: Game) -> int:
        """当前子弹最可能的类型：记忆优先，否则按剩余数量做概率推断。"""
        if 0 in self.known:
            return self.known[0]
        live, blank = game.remaining_live, game.remaining_blank
        if blank == 0:
            return LIVE
        if live == 0:
            return BLANK
        return LIVE if live >= blank else BLANK

    # ---- 决策 ---------------------------------------------------------

    def next_action(self, game: Game, me: Actor, opponent: Actor) -> Action:
        """返回下一个想做的动作；返回 shoot 时由调用方收尾。"""

        # 1. 回血：有余裕时先吃过期药品，否则香烟；血量低于 2 只抽烟。
        if me.health < me.max_health:
            if me.health >= 2 and me.has("expiredMedicine"):
                return Action("use", "expiredMedicine")
            if me.has("cigarette"):
                return Action("use", "cigarette")

        # 2. 用肾上腺素抢玩家的药来回血。
        if me.health < me.max_health and me.health >= 2 and me.has("adrenaline"):
            if opponent.has("expiredMedicine"):
                return Action("steal", "expiredMedicine")
            if opponent.has("cigarette"):
                return Action("steal", "cigarette")

        # 3. 查验：放大镜 → 手机 → 啤酒（啤酒只在不清楚当前子弹时用）。
        if not self.knows_current():
            if me.has("magnifyingGlass"):
                return Action("use", "magnifyingGlass")
            # 原版 AI 只在剩余超过 2 发时才用手机
            if me.has("phone") and len(game.chamber) > 2:
                return Action("use", "phone")
            if me.has("beer") and len(game.chamber) > 1:
                return Action("use", "beer")

        # 4. 用肾上腺素抢查验道具。
        if not self.knows_current() and me.has("adrenaline"):
            if opponent.has("magnifyingGlass"):
                return Action("steal", "magnifyingGlass")
            if opponent.has("beer") and len(game.chamber) > 1:
                return Action("steal", "beer")

        # 5. 手铐：已知实弹，或已知空弹且接下来能翻成实弹。
        if not opponent.skip and self._should_cuff(game, me, opponent):
            if me.has("handcuffs"):
                return Action("use", "handcuffs")
            if me.has("adrenaline") and opponent.has("handcuffs"):
                return Action("steal", "handcuffs")

        # 6. 子弹转换：已知空弹用逆转器，已知实弹用手锯。
        if self.knows_current():
            if self.known[0] == BLANK and me.has("inverter"):
                return Action("use", "inverter")
            if self.known[0] == LIVE and me.has("handSaw") and not game.damage_up:
                return Action("use", "handSaw")

        # 7. 用肾上腺素抢转换道具。
        if self.knows_current() and me.has("adrenaline"):
            if self.known[0] == BLANK and opponent.has("inverter"):
                return Action("steal", "inverter")
            if self.known[0] == LIVE and opponent.has("handSaw") and not game.damage_up:
                return Action("steal", "handSaw")

        # 8. 射击：有把握就按推断打，否则按概率。
        target = "player" if self.believe(game) == LIVE else "dealer"
        return Action("shoot", target=target)

    def _should_cuff(self, game: Game, me: Actor, opponent: Actor) -> bool:
        if self.knows_current():
            bullet = self.known[0]
            if bullet == LIVE:
                return True
            # 空弹时，只要之后能把这一发翻成实弹，就值得先铐住玩家。
            if me.has("inverter"):
                return True
            if me.has("adrenaline") and opponent.has("inverter"):
                return True
            return False
        # 不知道具体类型时，按概率：倾向实弹就铐。
        return self.believe(game) == LIVE


class Game:
    """整场游戏的状态。

    两种模式共用同一套规则，只是关卡组织方式不同：
    * mode="tutorial"：原版 Story Mode 三关，每关五轮固定配表；
    * mode="free"    ：普通模式，三局随机血量/子弹/道具。
    """

    def __init__(self, rng: random.Random | None = None, mode: str = "tutorial"):
        self.rng = rng or random.Random()
        self.mode = mode
        self.stage_no = 1
        self.round_no = 1
        self.total_round = TOTAL_ROUND
        self.player = Actor("player", STAGES[0]["health"])
        self.dealer = Actor("dealer", STAGES[0]["health"])
        self.chamber: list[int] = []
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        self.wire_cut = {"player": False, "dealer": False}
        self.brain = DealerBrain(self.rng)
        # 零散的剧情/一次性事件标记（例如第二关的 GOD 生死状）
        self.flags: dict[str, bool] = {}

    # ---- 查询 ---------------------------------------------------------

    @property
    def stage(self) -> dict:
        return STAGES[self.stage_no - 1]

    @property
    def total_stages(self) -> int:
        return len(STAGES)

    @property
    def total_rounds(self) -> int:
        return len(self.stage["rounds"])

    @property
    def remaining_live(self) -> int:
        return sum(1 for b in self.chamber if b == LIVE)

    @property
    def remaining_blank(self) -> int:
        return sum(1 for b in self.chamber if b == BLANK)

    @property
    def over(self) -> bool:
        return not self.player.alive or not self.dealer.alive

    def opponent(self, actor: Actor) -> Actor:
        return self.dealer if actor is self.player else self.player

    def actor(self, key: str) -> Actor:
        return self.player if key == "player" else self.dealer

    # ---- 关卡与轮次 ---------------------------------------------------

    def start_stage(self, stage_no: int) -> dict:
        """进入一关：重置双方、清空道具、装填该关第一轮并发放道具。"""
        self.mode = "tutorial"
        self.stage_no = max(1, min(stage_no, len(STAGES)))
        self.round_no = 1
        stage = self.stage

        self.player.reset(stage["health"])
        self.dealer.reset(stage["health"])
        self.wire_cut = {"player": False, "dealer": False}
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        self.brain.reset()

        live, blank = self.load_round()
        count = int(stage["items"])
        player_items = self.give_items(self.player, count)
        dealer_items = self.give_items(self.dealer, count)
        return {
            "health": stage["health"],
            "live": live,
            "blank": blank,
            "item_count": count,
            "player_items": player_items,
            "dealer_items": dealer_items,
            "first_round": self.round_no == 1,
        }

    def next_round(self) -> tuple[int, int]:
        """弹夹打空后进入该关的下一轮（最后一轮之后重复最后一轮）。"""
        self.round_no = min(self.round_no + 1, self.total_rounds)
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        return self.load_round()

    def load_round(self) -> tuple[int, int]:
        """按当前关的轮次表装填并洗牌，返回 (实弹数, 空包弹数)。"""
        live, blank = self.stage["rounds"][self.round_no - 1]
        bullets = [LIVE] * int(live) + [BLANK] * int(blank)
        self.rng.shuffle(bullets)
        self.chamber = bullets
        self.brain.reset()
        return int(live), int(blank)

    # ---- 普通模式：随机三局 -------------------------------------------

    def start_free_round(self, round_no: int = 1) -> dict:
        """普通模式的一局：随机血量、随机子弹、随机道具。"""
        self.mode = "free"
        self.round_no = max(1, round_no)
        self.total_round = TOTAL_ROUND

        health = self.rng.randint(HEALTH_RANGE[0], HEALTH_RANGE[1])
        self.player.reset(health)
        self.dealer.reset(health)
        self.wire_cut = {"player": False, "dealer": False}
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        self.brain.reset()

        live, blank = self.load_free_chamber()
        count = self.rng.randint(ITEM_RANGE[0], ITEM_RANGE[1])
        player_items = self.give_items(self.player, count)
        dealer_items = self.give_items(self.dealer, count)
        return {
            "health": health,
            "live": live,
            "blank": blank,
            "item_count": count,
            "player_items": player_items,
            "dealer_items": dealer_items,
        }

    def reload_free_round(self) -> dict:
        """普通模式子弹打空后重新装填，并重新发道具。"""
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        live, blank = self.load_free_chamber()
        count = self.rng.randint(ITEM_RANGE[0], ITEM_RANGE[1])
        player_items = self.give_items(self.player, count)
        dealer_items = self.give_items(self.dealer, count)
        return {
            "live": live,
            "blank": blank,
            "item_count": count,
            "player_items": player_items,
            "dealer_items": dealer_items,
        }

    def load_free_chamber(self) -> tuple[int, int]:
        if USE_RANDOM_BULLET:
            live = self.rng.randint(1, 5)
            blank = self.rng.randint(1, 5)
        else:
            live, blank = self.rng.choice(INIT_BULLET_LIST)

        bullets = [LIVE] * int(live) + [BLANK] * int(blank)
        self.rng.shuffle(bullets)
        self.chamber = bullets
        self.brain.reset()
        return int(live), int(blank)

    def cut_wire_if_needed(self, actor: Actor) -> bool:
        """第三关：任一方血量 <= 2 时剪线锁 1 血并永久禁疗。"""
        if self.mode != "tutorial":
            return False
        if not self.stage["wire"] or self.wire_cut[actor.key]:
            return False
        if not actor.alive or actor.health > 2:
            return False
        actor.health = 1
        actor.no_heal = True
        self.wire_cut[actor.key] = True
        return True

    # ---- 道具 ---------------------------------------------------------

    def draw_item(self, actor: Actor) -> str | None:
        """随机给一件道具；道具栏满了返回 None。"""
        if len(actor.inventory) >= MAX_ITEMS:
            return None
        item = self.rng.choice(ITEM_KEYS)
        actor.inventory.append(item)
        return item

    def give_items(self, actor: Actor, count: int) -> list[str]:
        got: list[str] = []
        for _ in range(count):
            item = self.draw_item(actor)
            if item is None:
                break
            got.append(item)
        return got

    # ---- 弹夹动作 -----------------------------------------------------

    def peek_phone(self) -> tuple[int, int]:
        """手机：随机预知一颗“未来”的子弹，返回 (偏移, 类型)。

        照原版 BurnerPhone.gd：
        * 永远不看当前这一发（索引从 1 开始）；
        * 范围是第 2 发到最后一发；
        * 文案只到“第 7 发”，索引 7/8 退回到 6；
        * 只剩 1 发时给不出信息，返回 (-1, -1)。
        """
        if len(self.chamber) < 2:
            return -1, -1
        offset = self.rng.randint(1, len(self.chamber) - 1)
        if offset >= 7:
            offset = 6
        return offset, self.chamber[offset]

    def shoot(self, shooter: str, target: str) -> tuple[int | None, int, bool]:
        """开枪，返回 (子弹类型, 造成的伤害, 是否刚剪断线缆)。"""
        if not self.chamber:
            return None, 0, False

        bullet = self.chamber.pop(0)
        target_actor = self.actor(target)
        self.last_bullet[shooter] = bullet
        cut = False

        if bullet == LIVE:
            damage = 2 if self.damage_up else 1
            self.damage_up = False
            target_actor.harm(damage)
            cut = self.cut_wire_if_needed(target_actor)
        else:
            damage = 0

        self._advance()
        return bullet, damage, cut

    def eject(self) -> int | None:
        """啤酒：退掉当前子弹，返回类型。"""
        if not self.chamber:
            return None
        bullet = self.chamber.pop(0)
        self._advance()
        return bullet

    def invert(self) -> int | None:
        """逆转器：翻转当前子弹，返回翻转后的类型。"""
        if not self.chamber:
            return None
        self.chamber[0] = BLANK if self.chamber[0] == LIVE else LIVE
        # 庄家如果记得这颗，也要跟着改
        self.brain.remember(0, self.chamber[0])
        return self.chamber[0]

    def _advance(self) -> None:
        self.brain.advance()

    # ---- 道具使用 -----------------------------------------------------

    def can_steal(self, actor: Actor, target: Actor, item: str) -> bool:
        """肾上腺素能否抢走 target 的 item 并立即使用。"""
        if item not in target.inventory:
            return False
        if item == "adrenaline":
            return False
        if item == "handcuffs" and target.skip:
            return False
        if item == "handSaw" and self.damage_up:
            return False
        return True

    def steal(self, actor: Actor, target: Actor, index: int) -> str:
        """从 target 拿走第 index 件道具放进 actor 的道具栏。"""
        item = target.take(index)
        actor.inventory.append(item)
        return item

    def use_item(self, actor: Actor, index: int) -> UseResult:
        """使用 actor 的第 index 件道具。

        index 支持 -1（肾上腺素刚抢来的道具会追加在末尾）。
        消耗与否由 consumed 表示：失败且不消耗时调用方不该弹道具。
        """
        item = actor.inventory[index]
        opponent = self.opponent(actor)

        if item == "handSaw":
            if self.damage_up:
                return UseResult(item, ok=False, consumed=False, reason="damageUp")
            self.damage_up = True
            actor.take(index)
            return UseResult(item)

        if item == "magnifyingGlass":
            if not self.chamber:
                return UseResult(item, ok=False, consumed=False, reason="emptyChamber")
            actor.take(index)
            return UseResult(item, value=self.chamber[0])

        if item == "handcuffs":
            if opponent.skip:
                return UseResult(item, ok=False, consumed=False, reason="targetSkipped")
            opponent.skip = True
            actor.take(index)
            return UseResult(item, value=1)

        if item == "cigarette":
            actor.take(index)
            return UseResult(item, value=actor.heal(1))

        if item == "beer":
            if not self.chamber:
                return UseResult(item, ok=False, consumed=False, reason="emptyChamber")
            actor.take(index)
            bullet = self.eject()
            return UseResult(item, value=int(bullet))

        if item == "phone":
            offset, bullet = self.peek_phone()
            actor.take(index)
            if offset < 0:
                return UseResult(item, ok=False, consumed=True, reason="notEnoughBullets")
            # 庄家也要把看到的结果记进记忆，否则手机等于白用
            if actor.key == "dealer":
                self.brain.remember(offset, bullet)
            return UseResult(item, value=bullet, offset=offset)

        if item == "adrenaline":
            if not opponent.inventory:
                return UseResult(item, ok=False, consumed=False, reason="noTargetItems")
            actor.take(index)
            return UseResult(item, value=1)

        if item == "inverter":
            if not self.chamber:
                return UseResult(item, ok=False, consumed=False, reason="emptyChamber")
            actor.take(index)
            return UseResult(item, value=int(self.invert()))

        if item == "expiredMedicine":
            actor.take(index)
            if actor.no_heal:
                return UseResult(item, value=0, reason="noHeal")
            if self.rng.randint(0, 1) == 1:
                healed = actor.heal(2)
                return UseResult(item, value=healed, reason="success")
            lost = actor.harm(1)
            self.cut_wire_if_needed(actor)
            return UseResult(item, value=-lost, reason="fail")

        # 理论上不会走到这里
        return UseResult(item, ok=False, consumed=False, reason="unknown")
