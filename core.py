"""游戏核心规则：状态、物品效果、庄家 AI。

这个模块不打印任何东西，也不读取输入，只做三件事：

* Actor       —— 参战者（生命值、道具、是否被跳过/手铐免疫、是否剪线禁疗）
* Game        —— 一局游戏的全部状态（弹夹、增伤、上一颗子弹、装填、发道具）
* DealerBrain —— 庄家 AI，只返回“想做什么”，由界面层执行并播报

关卡结构照原版 Story Mode：三关连续，每关有固定的“轮次表”
（子弹数量固定、顺序随机），第一关就是教学关，不分配道具；
教程模式（不吃药）只抽 5 种经典道具，普通模式（吃药）包含全部 9 种道具。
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

# 教程模式（不吃药）：原作 Story Mode 经典 5 件道具
BASIC_ITEM_KEYS = (
    "handSaw",
    "magnifyingGlass",
    "handcuffs",
    "cigarette",
    "beer",
)

# 普通模式（吃药）：全部 9 件道具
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
    "handcuffs": "⛓️",
    "cigarette": "🚬",
    "beer": "🍺",
    "phone": "📱",
    "adrenaline": "💉",
    "inverter": "🔄",
    "expiredMedicine": "💊",
}

_DEFAULT_BULLET_LIST: tuple[tuple[int, int], ...] = (
    (3, 2),
    (1, 1),
    (4, 4),
    (2, 3),
    (1, 3),
    (2, 4),
)


def _normalize_range(raw, min_value: int, default: tuple[int, int]) -> tuple[int, int]:
    """规范化 [low, high] 配置区间，避免用户改错配置后抛异常。"""
    try:
        low, high = int(raw[0]), int(raw[1])
    except (TypeError, ValueError, IndexError):
        return default
    if low > high:
        low, high = high, low
    low = max(min_value, low)
    high = max(low, high)
    return low, high


def _normalize_bullet_list(raw) -> tuple[tuple[int, int], ...]:
    """过滤无效弹夹配置（如 [0, 0] 或负数），保证至少有 1 颗子弹。"""
    valid: list[tuple[int, int]] = []
    if isinstance(raw, (list, tuple)):
        for entry in raw:
            try:
                live, blank = int(entry[0]), int(entry[1])
            except (TypeError, ValueError, IndexError):
                continue
            if live >= 0 and blank >= 0 and (live + blank) > 0:
                valid.append((live, blank))
    return tuple(valid) if valid else _DEFAULT_BULLET_LIST


def _normalize_total_round(raw) -> int:
    try:
        return max(1, int(raw))
    except (TypeError, ValueError):
        return 3


class Actor:
    """参战者：玩家和庄家共用。"""

    def __init__(self, key: str, health: int):
        self.key = key
        self.max_health = max(1, health)
        self.health = self.max_health
        self.inventory: list[str] = []
        self.skip = False
        # 刚被手铐跳过一回合后获得免疫，需等自己真正行动一回合后才解除
        self.cuff_immune = False
        # 第三关剪线后永久禁疗
        self.no_heal = False

    @property
    def alive(self) -> bool:
        return self.health > 0

    @property
    def can_be_cuffed(self) -> bool:
        return not self.skip and not self.cuff_immune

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

    def consume_skip(self) -> bool:
        """回合开始检查是否被跳过；若跳过则消耗标记并进入一回合手铐免疫。"""
        if self.skip:
            self.skip = False
            self.cuff_immune = True
            return True
        return False

    def finish_turn(self) -> None:
        """正常行动结束后解除手铐免疫。"""
        self.cuff_immune = False

    def clear_turn_effects(self) -> None:
        """重新装弹时清空回合控制状态。"""
        self.skip = False
        self.cuff_immune = False

    def reset(self, health: int) -> None:
        self.max_health = max(1, health)
        self.health = self.max_health
        self.inventory = []
        self.skip = False
        self.cuff_immune = False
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
    wire_cut: bool = False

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
    也就不会出现退膛后记忆整体错位的问题。
    """

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.known: dict[int, int] = {}
        # 避免同一发子弹前在没有放大镜时把多部手机一口气全打光
        self.phone_used_this_shot = False
        # 五五开时本发子弹的随机判断：当前这发打完前保持不变，
        # 否则庄家可能先锯枪、下一步又改主意打自己。
        self.fifty_fifty_choice: int | None = None

    def reset(self) -> None:
        self.known = {}
        self.phone_used_this_shot = False
        self.fifty_fifty_choice = None

    def remember(self, offset: int, bullet: int) -> None:
        if offset >= 0 and bullet in (LIVE, BLANK):
            self.known[offset] = bullet
            self.fifty_fifty_choice = None

    def advance(self) -> None:
        """弹夹前进一发：记忆整体左移。"""
        self.known = {k - 1: v for k, v in self.known.items() if k - 1 >= 0}
        self.phone_used_this_shot = False
        self.fifty_fifty_choice = None

    def forget(self, offset: int = 0) -> None:
        self.known.pop(offset, None)
        self.fifty_fifty_choice = None

    def known_current(self, game: Game) -> int | None:
        """返回当前已 100% 确定的子弹类型（对齐原作 DealerIntelligence.FigureOutShell）。

        包含三种确定来源：
        1. 记忆里直接知道第 0 发（放大镜、手机推进到此发、或明牌后被逆转）；
        2. 弹膛剩余全实弹或全空包弹；
        3. 排除法：扣除已知的后续子弹（来自手机）后，剩余未知子弹全为实弹或全为空包弹。
        """
        if 0 in self.known:
            return self.known[0]
        if not game.chamber:
            return None
        live = game.remaining_live
        blank = game.remaining_blank
        if blank == 0:
            return LIVE
        if live == 0:
            return BLANK
        for offset, bullet in self.known.items():
            if 0 < offset < len(game.chamber):
                if bullet == LIVE:
                    live -= 1
                elif bullet == BLANK:
                    blank -= 1
        if blank <= 0:
            return LIVE
        if live <= 0:
            return BLANK
        return None

    def knows_current(self, game: Game | None = None) -> bool:
        if game is not None:
            return self.known_current(game) is not None
        return 0 in self.known

    def believe(self, game: Game) -> int:
        """当前子弹最可能的类型：确定信息优先，否则按剩余数量推断（五五开随机）。"""
        certain = self.known_current(game)
        if certain is not None:
            return certain
        live, blank = game.remaining_live, game.remaining_blank
        if live > blank:
            return LIVE
        if blank > live:
            return BLANK
        # 五五开：本次射击前固定住随机结果，避免中途改主意
        if self.fifty_fifty_choice is None:
            self.fifty_fifty_choice = self.rng.choice((LIVE, BLANK))
        return self.fifty_fifty_choice

    # ---- 决策 ---------------------------------------------------------

    def next_action(self, game: Game, me: Actor, opponent: Actor) -> Action:
        """返回下一个想做的动作；返回 shoot 时由调用方收尾。"""

        # 1. 回血：有余裕且未禁疗时先吃过期药品，否则抽香烟。
        # 注：第三关剪线后庄家仍会照常抽香烟（故意演出“点了烟但什么也没发生”）。
        if me.health < me.max_health:
            if me.health >= 2 and not me.no_heal and me.has("expiredMedicine"):
                return Action("use", "expiredMedicine")
            if me.has("cigarette"):
                return Action("use", "cigarette")

        # 2. 用肾上腺素抢玩家的回血道具（1 血也能抢香烟，但不会抢过期药品自杀）。
        if me.health < me.max_health and me.has("adrenaline"):
            if me.health >= 2 and not me.no_heal and opponent.has("expiredMedicine"):
                return Action("steal", "expiredMedicine")
            if opponent.has("cigarette"):
                return Action("steal", "cigarette")

        current = self.known_current(game)

        # 3. 查验：当前弹型尚未确定时，按 放大镜 → 手机 → 啤酒 顺序查验。
        if current is None:
            if me.has("magnifyingGlass"):
                return Action("use", "magnifyingGlass")
            # 原版 AI 只在剩余超过 2 发时才用手机，且同一发子弹前最多打一次
            if me.has("phone") and len(game.chamber) > 2 and not self.phone_used_this_shot:
                return Action("use", "phone")
            if me.has("beer") and len(game.chamber) > 1:
                return Action("use", "beer")

        # 4. 用肾上腺素抢查验道具。
        if current is None and me.has("adrenaline"):
            if opponent.has("magnifyingGlass"):
                return Action("steal", "magnifyingGlass")
            if opponent.has("beer") and len(game.chamber) > 1:
                return Action("steal", "beer")
            if opponent.has("phone") and len(game.chamber) > 2 and not self.phone_used_this_shot:
                return Action("steal", "phone")

        # 确定本步的弹型判断（确保手铐决策与最终射击目标保持一致）
        guess = current if current is not None else self.believe(game)

        # 5. 手铐：对手可被铐，且已知实弹、或已知空弹且有足够手段翻成实弹、或倾向实弹。
        if opponent.can_be_cuffed:
            if me.has("handcuffs") and self._should_cuff(
                current, guess, me, opponent, need_steal_cuff=False
            ):
                return Action("use", "handcuffs")
            if (
                me.has("adrenaline")
                and opponent.has("handcuffs")
                and self._should_cuff(current, guess, me, opponent, need_steal_cuff=True)
            ):
                return Action("steal", "handcuffs")

        # 6. 子弹转换与增伤：已知空弹用逆转器，已知实弹用手锯；
        #    不确定弹型但统计上倾向实弹（即这一步打算打玩家）时，
        #    照原作 DealerIntelligence 的做法先把枪锯短再开枪。
        if current is not None:
            if current == BLANK and me.has("inverter"):
                return Action("use", "inverter")
            if current == LIVE and me.has("handSaw") and not game.damage_up:
                return Action("use", "handSaw")
        elif guess == LIVE and me.has("handSaw") and not game.damage_up:
            return Action("use", "handSaw")

        # 7. 用肾上腺素抢转换与增伤道具。
        if current is not None and me.has("adrenaline"):
            if current == BLANK and opponent.has("inverter"):
                return Action("steal", "inverter")
            if current == LIVE and opponent.has("handSaw") and not game.damage_up:
                return Action("steal", "handSaw")

        # 8. 射击：确定或倾向实弹打玩家，否则打自己搏继续行动。
        target = "player" if guess == LIVE else "dealer"
        return Action("shoot", target=target)

    def _should_cuff(
        self,
        current: int | None,
        guess: int,
        me: Actor,
        opponent: Actor,
        *,
        need_steal_cuff: bool,
    ) -> bool:
        if current is not None:
            if current == LIVE:
                return True
            # 已知空弹时，只有后续真能把它翻成实弹，才值得先铐住玩家。
            if me.has("inverter"):
                return True
            if opponent.has("inverter"):
                needed_adrenaline = 2 if need_steal_cuff else 1
                return me.count("adrenaline") >= needed_adrenaline
            return False
        return guess == LIVE


class Game:
    """整场游戏的状态。

    两种模式共用同一套规则，只是关卡组织方式不同：
    * mode="tutorial"：原版 Story Mode 三关，每关五轮固定配表，经典 5 道具；
    * mode="free"    ：普通模式，三局随机血量/子弹/道具，全部 9 道具。
    """

    def __init__(self, rng: random.Random | None = None, mode: str = "tutorial"):
        self.rng = rng or random.Random()
        self.mode = mode
        self.stage_no = 1
        self.round_no = 1
        self.total_round = _normalize_total_round(TOTAL_ROUND)
        self.player = Actor("player", STAGES[0]["health"])
        self.dealer = Actor("dealer", STAGES[0]["health"])
        self.chamber: list[int] = []
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        self.wire_cut = {"player": False, "dealer": False}
        self.brain = DealerBrain(self.rng)
        # 零散的剧情/一次性事件标记（例如第二关的 GOD 生死状、首次开枪提示）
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
    def item_pool(self) -> tuple[str, ...]:
        """教程模式（不吃药）只抽 5 种经典道具；普通模式（吃药）抽全部 9 种。"""
        return BASIC_ITEM_KEYS if self.mode == "tutorial" else ITEM_KEYS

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
        """弹夹打空后进入该关的下一轮（超出轮次表后继续计数并沿用最后一轮配比）。"""
        self.round_no += 1
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        self.player.clear_turn_effects()
        self.dealer.clear_turn_effects()
        return self.load_round()

    def load_round(self) -> tuple[int, int]:
        """按当前关的轮次表装填并洗牌，返回 (实弹数, 空包弹数)。"""
        table_index = min(self.round_no, self.total_rounds) - 1
        live, blank = self.stage["rounds"][table_index]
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
        self.total_round = _normalize_total_round(TOTAL_ROUND)

        low_hp, high_hp = _normalize_range(HEALTH_RANGE, 1, (2, 4))
        low_item, high_item = _normalize_range(ITEM_RANGE, 0, (2, 4))

        health = self.rng.randint(low_hp, high_hp)
        self.player.reset(health)
        self.dealer.reset(health)
        self.wire_cut = {"player": False, "dealer": False}
        self.damage_up = False
        self.last_bullet = {"player": -1, "dealer": -1}
        self.brain.reset()

        live, blank = self.load_free_chamber()
        count = self.rng.randint(low_item, high_item)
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
        self.player.clear_turn_effects()
        self.dealer.clear_turn_effects()
        live, blank = self.load_free_chamber()
        low_item, high_item = _normalize_range(ITEM_RANGE, 0, (2, 4))
        count = self.rng.randint(low_item, high_item)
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
            live, blank = self.rng.choice(_normalize_bullet_list(INIT_BULLET_LIST))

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
        """随机给一件道具；道具栏满了返回 None。

        对齐原作 ItemManager.GrabItem 的配额思路：同一种道具在台面（双方背包）
        上堆得越多，被再次抽到的权重越低，避免出现连抽 8 根香烟这种情况。
        使用掉的道具会离开背包，权重随之恢复。
        """
        if len(actor.inventory) >= MAX_ITEMS:
            return None
        pool = self.item_pool
        if not pool:
            return None
        weights = []
        for item in pool:
            on_table = self.player.inventory.count(item) + self.dealer.inventory.count(item)
            weights.append(1.0 / (1.0 + 2.0 * on_table))
        item = self.rng.choices(pool, weights=weights, k=1)[0]
        actor.inventory.append(item)
        return item

    def give_items(self, actor: Actor, count: int) -> list[str]:
        got: list[str] = []
        for _ in range(max(0, count)):
            item = self.draw_item(actor)
            if item is None:
                break
            got.append(item)
        return got

    # ---- 弹夹动作 -----------------------------------------------------

    def peek_phone(self) -> tuple[int, int]:
        """手机：随机预知一颗“未来”的子弹，返回 (偏移, 类型)。

        永远不看当前这一发（索引从 1 开始）；只剩 1 发时返回 (-1, -1)。
        """
        if len(self.chamber) < 2:
            return -1, -1
        offset = self.rng.randint(1, len(self.chamber) - 1)
        return offset, self.chamber[offset]

    def shoot(self, shooter: str, target: str) -> tuple[int | None, int, bool]:
        """开枪，返回 (子弹类型, 造成的伤害, 是否刚剪断线缆)。"""
        if not self.chamber:
            return None, 0, False

        bullet = self.chamber.pop(0)
        target_actor = self.actor(target)
        self.last_bullet[shooter] = bullet
        cut = False

        # 手锯只对下一次射击生效：无论实弹还是空包弹，开枪后都必须恢复
        boosted = self.damage_up
        self.damage_up = False

        if bullet == LIVE:
            damage = 2 if boosted else 1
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
        dealer_knew = self.brain.known_current(self) is not None
        self.chamber[0] = BLANK if self.chamber[0] == LIVE else LIVE
        # 只有庄家原本就确定这颗子弹类型时，才跟着更新它的记忆
        if dealer_knew:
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
        if item == "handcuffs" and not target.can_be_cuffed:
            return False
        if item == "handSaw" and self.damage_up:
            return False
        return True

    def has_stealable_item(self, actor: Actor, target: Actor) -> bool:
        """target 背包中是否存在至少一件能被肾上腺素合法抢夺并使用的道具。"""
        return any(self.can_steal(actor, target, item) for item in target.inventory)

    def check_adrenaline(self, actor: Actor) -> UseResult:
        """校验肾上腺素能否使用（不消耗道具），供交互层前置检查。"""
        opponent = self.opponent(actor)
        if not opponent.inventory:
            return UseResult("adrenaline", ok=False, consumed=False, reason="noTargetItems")
        if not self.has_stealable_item(actor, opponent):
            return UseResult("adrenaline", ok=False, consumed=False, reason="noStealableItems")
        return UseResult("adrenaline", ok=True, consumed=False, value=1)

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
            bullet = self.chamber[0]
            if actor.key == "dealer":
                self.brain.remember(0, bullet)
            return UseResult(item, value=bullet)

        if item == "handcuffs":
            if opponent.skip:
                return UseResult(item, ok=False, consumed=False, reason="targetSkipped")
            if opponent.cuff_immune:
                return UseResult(item, ok=False, consumed=False, reason="targetImmune")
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
            if actor.key == "dealer":
                self.brain.phone_used_this_shot = True
            if offset < 0:
                return UseResult(item, ok=False, consumed=True, reason="notEnoughBullets")
            if actor.key == "dealer":
                self.brain.remember(offset, bullet)
            return UseResult(item, value=bullet, offset=offset)

        if item == "adrenaline":
            check = self.check_adrenaline(actor)
            if not check.ok:
                return check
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
            cut = self.cut_wire_if_needed(actor)
            return UseResult(item, value=-lost, reason="fail", wire_cut=cut)

        # 理论上不会走到这里
        return UseResult(item, ok=False, consumed=False, reason="unknown")
