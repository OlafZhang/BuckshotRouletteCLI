"""核心规则、庄家 AI、多语言一致性、界面渲染与即时清屏演出的回归测试。"""

from __future__ import annotations

import io
import random
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import battle
import br
import core
import gameConfig
import language_en
import language_zhcn
import ui
from core import BASIC_ITEM_KEYS, BLANK, ITEM_KEYS, LIVE, Game


class TestCoreRulesAndAI(unittest.TestCase):
    def test_dealer_magnifying_glass_remembers_bullet_and_does_not_waste_items(self):
        game = Game(rng=random.Random(42), mode="free")
        game.chamber = [LIVE, BLANK, BLANK]
        game.dealer.inventory = ["magnifyingGlass", "magnifyingGlass", "beer", "handSaw"]
        game.player.inventory = []

        # 第一步用放大镜
        act1 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act1.kind, act1.item), ("use", "magnifyingGlass"))
        res = game.use_item(game.dealer, 0)
        self.assertEqual(res.bullet, LIVE)
        self.assertTrue(game.brain.knows_current())
        self.assertEqual(game.brain.known[0], LIVE)

        # 记住是实弹后：不再用第二面放大镜或啤酒，直接用手锯增伤
        act2 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act2.kind, act2.item), ("use", "handSaw"))
        game.use_item(game.dealer, game.dealer.inventory.index("handSaw"))

        # 锯完直接朝玩家开枪
        act3 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act3.kind, act3.target), ("shoot", "player"))
        # 剩下的放大镜和啤酒都完好保留
        self.assertIn("magnifyingGlass", game.dealer.inventory)
        self.assertIn("beer", game.dealer.inventory)

    def test_handsaw_resets_after_blank_shot(self):
        game = Game(rng=random.Random(1), mode="free")
        game.chamber = [BLANK, LIVE]
        game.player.inventory = ["handSaw"]

        res = game.use_item(game.player, 0)
        self.assertTrue(res.ok)
        self.assertTrue(game.damage_up)

        bullet, damage, _ = game.shoot("player", "dealer")
        self.assertEqual(bullet, BLANK)
        self.assertEqual(damage, 0)
        # 空包弹射出后必须重置增伤，不可留给下一枪/庄家
        self.assertFalse(game.damage_up)

        # 下一枪庄家射玩家只能造成 1 点伤害
        hp_before = game.player.health
        bullet2, damage2, _ = game.shoot("dealer", "player")
        self.assertEqual(bullet2, LIVE)
        self.assertEqual(damage2, 1)
        self.assertEqual(game.player.health, hp_before - 1)

    def test_wire_cut_dealer_still_smokes_but_skips_expired_medicine(self):
        game = Game(rng=random.Random(2), mode="tutorial")
        game.start_stage(3)
        game.dealer.health = 2
        self.assertTrue(game.cut_wire_if_needed(game.dealer))
        self.assertEqual(game.dealer.health, 1)
        self.assertTrue(game.dealer.no_heal)

        # 剪线后庄家仍会点香烟（戏剧演出：但是什么事情都没有发生）
        game.dealer.inventory = ["expiredMedicine", "cigarette"]
        game.chamber = [LIVE]
        act = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act.kind, act.item), ("use", "cigarette"))

        # 播报应输出“恶魔不紧不慢地点了一根香烟...”随后换行“但是什么事情都没有发生。”
        res = game.use_item(game.dealer, 1)
        self.assertEqual(res.value, 0)
        buf = io.StringIO()
        with patch.object(ui, "pause"), patch.object(ui, "get_speed", return_value=0.0):
            old_speed = ui.get_speed()
            ui.set_speed(0.0)
            try:
                with redirect_stdout(buf):
                    battle._narrate_dealer_use(res)
            finally:
                ui.set_speed(old_speed)
        output = buf.getvalue()
        self.assertIn("不紧不慢地点了一根", output)
        self.assertIn("但是什么事情都没有发生。", output)
        self.assertNotIn("恢复", output)

    def test_dealer_recognizes_certain_chamber_all_live_or_all_blank(self):
        game = Game(rng=random.Random(3), mode="free")
        # 全实弹明牌：不该浪费放大镜或啤酒，直接手锯
        game.chamber = [LIVE, LIVE]
        game.dealer.inventory = ["magnifyingGlass", "beer", "handSaw"]
        act = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act.kind, act.item), ("use", "handSaw"))

        # 全空弹明牌：不用放大镜，直接用逆转器
        game.chamber = [BLANK, BLANK]
        game.dealer.inventory = ["magnifyingGlass", "inverter"]
        act2 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act2.kind, act2.item), ("use", "inverter"))

    def test_dealer_figure_out_shell_by_phone_elimination(self):
        # 对齐原作 DealerIntelligence.FigureOutShell：1 实 2 空，手机已知第 2 发(下标1)是实弹 → 当前必为空包弹
        game = Game(rng=random.Random(31), mode="free")
        game.chamber = [BLANK, LIVE, BLANK]
        game.brain.remember(1, LIVE)
        self.assertEqual(game.brain.known_current(game), BLANK)
        game.dealer.inventory = ["magnifyingGlass", "inverter"]
        act = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act.kind, act.item), ("use", "inverter"))

    def test_dealer_adrenaline_no_double_spend_and_1hp_steals_cigarette(self):
        # 1 支肾上腺素面对对手手铐+逆转器，已知当前空弹：不应先偷手铐导致没法再偷逆转器
        game = Game(rng=random.Random(4), mode="free")
        game.chamber = [BLANK, LIVE]
        game.brain.remember(0, BLANK)
        game.dealer.inventory = ["adrenaline"]
        game.player.inventory = ["handcuffs", "inverter"]

        act = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act.kind, act.item), ("steal", "inverter"))

        # 1 血庄家应能用肾上腺素抢玩家香烟
        game2 = Game(rng=random.Random(5), mode="free")
        game2.dealer.reset(4)
        game2.dealer.health = 1
        game2.dealer.inventory = ["adrenaline"]
        game2.player.inventory = ["cigarette", "expiredMedicine"]
        game2.chamber = [LIVE, BLANK]
        act2 = game2.brain.next_action(game2, game2.dealer, game2.player)
        self.assertEqual((act2.kind, act2.item), ("steal", "cigarette"))

    def test_dealer_phone_not_spammed_same_shot(self):
        game = Game(rng=random.Random(6), mode="free")
        game.chamber = [LIVE, BLANK, LIVE, BLANK]
        game.dealer.inventory = ["phone", "phone"]

        act1 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act1.kind, act1.item), ("use", "phone"))
        game.use_item(game.dealer, 0)

        # 本发子弹前已经打过一次手机，不应立刻把第二部手机也打光
        act2 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual(act2.kind, "shoot")

    def test_believe_50_50_has_randomness(self):
        game = Game(rng=random.Random(123), mode="free")
        game.chamber = [LIVE, BLANK]
        picks = set()
        for _ in range(30):
            game.brain.fifty_fifty_choice = None  # 模拟每一发重新掷一次
            picks.add(game.brain.believe(game))
        self.assertEqual(picks, {LIVE, BLANK})

    def test_fifty_fifty_choice_stable_within_one_shell(self):
        """五五开时同一发子弹内判断必须稳定，否则庄家锯枪后会改打自己。"""
        game = Game(rng=random.Random(7), mode="free")
        game.chamber = [LIVE, BLANK]
        first = game.brain.believe(game)
        for _ in range(20):
            self.assertEqual(game.brain.believe(game), first)
        # 开枪推进后才允许重新掷
        game.brain.advance()
        game.brain.believe(game)
        self.assertIsNotNone(game.brain.fifty_fifty_choice)

    def test_tutorial_uses_only_classic_5_items_and_free_uses_all_9(self):
        t_game = Game(rng=random.Random(7), mode="tutorial")
        t_game.start_stage(2)
        seen_t = set()
        for _ in range(200):
            t_game.player.inventory.clear()
            seen_t.add(t_game.draw_item(t_game.player))
        self.assertTrue(seen_t.issubset(set(BASIC_ITEM_KEYS)))
        self.assertEqual(seen_t, set(BASIC_ITEM_KEYS))

        f_game = Game(rng=random.Random(8), mode="free")
        seen_f = set()
        for _ in range(400):
            f_game.player.inventory.clear()
            seen_f.add(f_game.draw_item(f_game.player))
        self.assertEqual(seen_f, set(ITEM_KEYS))

    def test_handcuffs_cannot_be_chained_infinitely(self):
        game = Game(rng=random.Random(9), mode="free")
        game.player.inventory = ["handcuffs", "handcuffs"]
        game.chamber = [LIVE, BLANK, LIVE]

        # 第一次铐成功
        r1 = game.use_item(game.player, 0)
        self.assertTrue(r1.ok)
        self.assertTrue(game.dealer.skip)

        # 庄家回合消耗跳过，进入免疫期
        self.assertTrue(game.dealer.consume_skip())
        self.assertFalse(game.dealer.skip)
        self.assertTrue(game.dealer.cuff_immune)

        # 玩家立刻再铐应被拒绝且不消耗手铐
        r2 = game.use_item(game.player, 0)
        self.assertFalse(r2.ok)
        self.assertFalse(r2.consumed)
        self.assertEqual(r2.reason, "targetImmune")
        self.assertEqual(len(game.player.inventory), 1)

        # 等庄家正常完成一次行动后免疫解除，才可再次铐
        game.dealer.finish_turn()
        r3 = game.use_item(game.player, 0)
        self.assertTrue(r3.ok)

    def test_adrenaline_checks_stealable_items_before_consuming(self):
        game = Game(rng=random.Random(10), mode="free")
        game.player.inventory = ["adrenaline"]
        game.dealer.inventory = ["adrenaline", "handSaw"]
        game.damage_up = True  # 手锯不可偷，肾上腺素不可偷 -> 没有任何可偷道具

        check = game.check_adrenaline(game.player)
        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "noStealableItems")

        res = game.use_item(game.player, 0)
        self.assertFalse(res.ok)
        self.assertFalse(res.consumed)
        self.assertEqual(game.player.inventory, ["adrenaline"])

    def test_inverter_does_not_leak_bullet_to_unknowing_dealer(self):
        game = Game(rng=random.Random(11), mode="free")
        game.chamber = [LIVE, BLANK]
        self.assertFalse(game.brain.knows_current(game))
        game.invert()
        # 翻转前庄家不知道第 0 发是什么，翻转后也不应突然学会
        self.assertFalse(game.brain.knows_current())

        # 若庄家原本就知道第 0 发，翻转后应同步更新记忆
        game.chamber = [LIVE, BLANK]
        game.brain.remember(0, LIVE)
        game.invert()
        self.assertEqual(game.brain.known[0], BLANK)

    def test_phone_can_peek_shell_8_in_8_shell_chamber(self):
        game = Game(rng=random.Random(12), mode="free")
        game.chamber = [BLANK] * 7 + [LIVE]
        offsets = {game.peek_phone()[0] for _ in range(200)}
        self.assertIn(7, offsets)

    def test_expired_medicine_fail_reports_wire_cut(self):
        # 找一个随机种子使 randint(0, 1) == 0（吃药失败）
        for seed in range(50):
            rng = random.Random(seed)
            if rng.randint(0, 1) == 0:
                break
        game = Game(rng=random.Random(seed), mode="tutorial")
        game.start_stage(3)
        game.player.health = 3
        game.player.inventory = ["expiredMedicine"]
        # 消耗与 start_stage 无关的新 rng 保证下一次 randint(0, 1) == 0
        game.rng = random.Random(seed)
        res = game.use_item(game.player, 0)
        self.assertEqual(res.reason, "fail")
        self.assertTrue(res.wire_cut)
        self.assertEqual(game.player.health, 1)
        self.assertTrue(game.player.no_heal)

    def test_config_normalization_handles_invalid_values(self):
        self.assertEqual(core._normalize_range([5, 2], 1, (2, 4)), (2, 5))
        self.assertEqual(core._normalize_range([-3, 0], 1, (2, 4)), (1, 1))
        self.assertEqual(core._normalize_bullet_list([[0, 0], [-1, 2]]), core._DEFAULT_BULLET_LIST)
        self.assertEqual(core._normalize_total_round(0), 1)


class TestSelfHitClearTimingAndUX(unittest.TestCase):
    def setUp(self):
        self._old_speed = ui.get_speed()
        self._old_debug = gameConfig.debugMode
        ui.set_speed(0.0)
        gameConfig.debugMode = False

    def tearDown(self):
        ui.set_speed(self._old_speed)
        gameConfig.debugMode = self._old_debug

    def test_dealer_shoots_player_live_clears_right_before_boom(self):
        game = Game(rng=random.Random(1), mode="free")
        game.chamber = [LIVE]
        events: list[str] = []

        def fake_clear(debugMode=None):
            events.append("CLEAR")

        def fake_typrint(text, *args, **kwargs):
            events.append(f"PRINT:{text}")

        with (
            patch.object(ui, "clear", side_effect=fake_clear),
            patch.object(ui, "tyPrint", side_effect=fake_typrint),
            patch.object(ui, "pause", side_effect=lambda *a, **kw: events.append("PAUSE")),
        ):
            battle._dealer_shoot(game, "player")

        # 验证顺序：瞄准 -> 停顿 -> 立刻清屏 -> 嘣！ -> 扣血
        clear_idx = events.index("CLEAR")
        boom_idx = next(i for i, e in enumerate(events) if "嘣！" in e or "BOOM!" in e)
        self.assertEqual(clear_idx + 1, boom_idx)
        self.assertEqual(events[clear_idx - 1], "PAUSE")

    def test_player_shoots_self_live_clears_right_before_boom(self):
        game = Game(rng=random.Random(1), mode="free")
        game.chamber = [LIVE]
        events: list[str] = []

        with (
            patch.object(ui, "ask", return_value="1"),
            patch.object(ui, "clear", side_effect=lambda *a, **kw: events.append("CLEAR")),
            patch.object(ui, "tyPrint", side_effect=lambda t, *a, **kw: events.append(f"PRINT:{t}")),
            patch.object(ui, "pause", side_effect=lambda *a, **kw: events.append("PAUSE")),
            redirect_stdout(io.StringIO()),
        ):
            battle._player_shoot(game)

        clear_idx = events.index("CLEAR")
        boom_idx = next(i for i, e in enumerate(events) if "嘣！" in e or "BOOM!" in e)
        self.assertEqual(clear_idx + 1, boom_idx)

    def test_player_shoots_dealer_live_does_not_clear(self):
        game = Game(rng=random.Random(1), mode="free")
        game.chamber = [LIVE]
        events: list[str] = []

        with (
            patch.object(ui, "ask", return_value="0"),
            patch.object(ui, "clear", side_effect=lambda *a, **kw: events.append("CLEAR")),
            patch.object(ui, "tyPrint", side_effect=lambda t, *a, **kw: events.append(f"PRINT:{t}")),
            patch.object(ui, "pause"),
            redirect_stdout(io.StringIO()),
        ):
            battle._player_shoot(game)

        self.assertNotIn("CLEAR", events)

    def test_player_expired_medicine_fail_clears_before_damage_and_success_does_not(self):
        game = Game(rng=random.Random(1), mode="free")
        events_fail: list[str] = []
        fail_res = core.UseResult("expiredMedicine", ok=True, value=-1, reason="fail")
        with (
            patch.object(ui, "clear", side_effect=lambda *a, **kw: events_fail.append("CLEAR")),
            patch.object(ui, "tyPrint", side_effect=lambda t, *a, **kw: events_fail.append(f"PRINT:{t}")),
            patch.object(ui, "pause"),
        ):
            battle._narrate_player_use(game, fail_res)
        self.assertIn("CLEAR", events_fail)
        clear_idx = events_fail.index("CLEAR")
        self.assertTrue("扣除" in events_fail[clear_idx + 1] or "lose" in events_fail[clear_idx + 1])

        events_ok: list[str] = []
        ok_res = core.UseResult("expiredMedicine", ok=True, value=2, reason="success")
        with (
            patch.object(ui, "clear", side_effect=lambda *a, **kw: events_ok.append("CLEAR")),
            patch.object(ui, "tyPrint", side_effect=lambda t, *a, **kw: events_ok.append(f"PRINT:{t}")),
            patch.object(ui, "pause"),
        ):
            battle._narrate_player_use(game, ok_res)
        self.assertNotIn("CLEAR", events_ok)

    def test_easter_egg_speed_resets_for_next_player(self):
        with patch.object(ui, "tyPrint"), patch.object(ui, "pause"):
            battle.say_hello("FOLIVO")
            self.assertEqual(ui.get_speed(), 5.0)
            battle.say_hello("ALICE")
            self.assertEqual(ui.get_speed(), float(gameConfig.TYPRINT_SPEED_UP))

    def test_handcuff_only_skips_one_dealer_turn(self):
        """假真假真：打自己空包弹→戴手铐→打庄家（庄家跳过）→再打庄家，庄家必须接管回合。"""
        game = Game(rng=random.Random(0), mode="free")
        game.player.reset(4)
        game.dealer.reset(4)
        game.chamber = [BLANK, LIVE, BLANK, LIVE]
        game.player.inventory = ["handcuffs"]
        game.dealer.inventory = []

        script = iter(["s", "1", "0", "1", "s", "0", "s", "0"])
        shots = []

        real_shoot = game.shoot

        def shoot(shooter, target):
            res = real_shoot(shooter, target)
            shots.append((shooter, target, res[0]))
            return res

        game.shoot = shoot

        with (
            patch.object(ui, "ask", side_effect=lambda prompt="": next(script, "")),
            patch.object(ui, "clear"),
            patch.object(ui, "desk"),
            patch.object(ui, "tyPrint"),
            patch.object(ui, "pause"),
            redirect_stdout(io.StringIO()),
        ):
            # 第 1 发打自己（空包弹）→ 戴手铐 → 第 2 发打庄家（实弹）
            battle.player_turn(game, False)
            self.assertTrue(game.dealer.skip)
            self.assertEqual(len(shots), 2)

            # 庄家回合被手铐跳过
            battle.dealer_turn(game)
            self.assertFalse(game.dealer.skip)

            # 第 3 发打庄家（空包弹）→ 回合结束
            battle.player_turn(game, False)
            self.assertEqual(len(game.chamber), 1)

            # 庄家必须真正行动（开枪打掉最后一发），不能被再次跳过
            battle.dealer_turn(game)

        self.assertEqual(len(game.chamber), 0)
        self.assertEqual(shots[-1][0], "dealer")
        self.assertEqual(len(shots), 4)

    def test_dealer_uses_handsaw_when_aiming_player_without_certainty(self):
        """庄家不确定弹型但倾向实弹（打算打玩家）时，必须先用手锯再开枪。"""
        game = Game(rng=random.Random(0), mode="tutorial")
        game.start_stage(2)
        game.dealer.inventory = ["handSaw"]
        game.dealer.health = game.dealer.max_health
        # 2 实 1 空：既不是全实也不是全空 -> current 不确定，believe 倾向实弹
        game.chamber = [LIVE, LIVE, BLANK]
        self.assertIsNone(game.brain.known_current(game))
        self.assertEqual(game.brain.believe(game), LIVE)

        act = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act.kind, act.item), ("use", "handSaw"))

        # 锯完枪后，下一步应朝玩家开枪，而不是打自己
        game.use_item(game.dealer, game.dealer.inventory.index("handSaw"))
        self.assertTrue(game.damage_up)
        act2 = game.brain.next_action(game, game.dealer, game.player)
        self.assertEqual((act2.kind, act2.target), ("shoot", "player"))

        # 若统计上倾向空包弹，则不打玩家，也就不该浪费手锯
        game2 = Game(rng=random.Random(0), mode="tutorial")
        game2.start_stage(2)
        game2.dealer.inventory = ["handSaw"]
        game2.dealer.health = game2.dealer.max_health
        game2.chamber = [BLANK, BLANK, LIVE]
        self.assertEqual(game2.brain.believe(game2), BLANK)
        act3 = game2.brain.next_action(game2, game2.dealer, game2.player)
        self.assertEqual((act3.kind, act3.target), ("shoot", "dealer"))
        self.assertFalse(game2.damage_up)

    def test_item_draw_downweights_items_already_on_table(self):
        """台面同种道具越多，越不容易再抽到同种（避免连抽 8 根香烟）。"""
        cigarette_hits = 0
        for seed in range(200):
            game = Game(rng=random.Random(seed), mode="free")
            game.player.reset(4)
            game.dealer.reset(4)
            game.player.inventory = []
            game.dealer.inventory = ["cigarette"] * 4
            if game.draw_item(game.player) == "cigarette":
                cigarette_hits += 1
        # 9 种道具均分时约 22 次；台面已有 4 根香烟后应显著低于均分
        self.assertLess(cigarette_hits, 10)

    def test_item_draw_does_not_stack_one_item(self):
        """连续抽 8 件道具时，同种不应堆积到离谱的数量。"""
        worst = 0
        for seed in range(60):
            game = Game(rng=random.Random(seed), mode="free")
            game.player.reset(4)
            game.dealer.reset(4)
            game.player.inventory = []
            game.dealer.inventory = []
            for _ in range(8):
                game.draw_item(game.player)
            counts: dict[str, int] = {}
            for item in game.player.inventory:
                counts[item] = counts.get(item, 0) + 1
            worst = max(worst, max(counts.values()))
        self.assertLessEqual(worst, 4)

    def test_item_draw_weights_recover_after_use(self):
        """道具被用掉离开背包后，该道具应重新变得容易被抽到。"""
        game = Game(rng=random.Random(3), mode="free")
        game.player.reset(4)
        game.dealer.reset(4)
        game.player.inventory = ["cigarette"] * 6
        game.dealer.inventory = []
        picks = [game.draw_item(game.player) for _ in range(2)]
        self.assertNotIn("cigarette", picks)

        # 每次抽之前清空背包，模拟"抽到就用掉"，香烟应回到接近 1/9 的概率
        game.player.inventory.clear()
        hits = 0
        for _ in range(300):
            game.player.inventory.clear()
            if game.draw_item(game.player) == "cigarette":
                hits += 1
        self.assertGreater(hits, 20)

    def test_title_art_has_no_double_backslashes_and_adapts_width(self):
        self.assertNotIn("\\\\", br.TITLE_ART_WIDE)
        self.assertNotIn("\\\\", br.TITLE_ART_MEDIUM)
        with patch.object(ui, "term_width", return_value=36):
            self.assertEqual(br._render_title(), br.TITLE_ART_COMPACT)
        with patch.object(ui, "term_width", return_value=60):
            self.assertEqual(br._render_title(), br.TITLE_ART_MEDIUM)
        with patch.object(ui, "term_width", return_value=100):
            self.assertEqual(br._render_title(), br.TITLE_ART_WIDE)

    def test_narrow_terminal_typrint_erase_and_desk_rendering(self):
        game = Game(rng=random.Random(1), mode="tutorial")
        game.start_stage(3)
        game.round_no = 6  # 超出第 5 轮
        game.damage_up = True
        buf = io.StringIO()
        with patch.object(ui, "term_width", return_value=34):
            with redirect_stdout(buf):
                ui.tyPrintErase("你获得了一张生死状，沾满了血迹，落款：... ...GOD", sleepTime=0, eraseDelay=0, hold=0)
                ui.desk(game, player_turn=True)
        # 应触发向上移光标来擦除换行后的文本，且桌面包含上限与第6轮
        self.assertIn("\x1b[1A", buf.getvalue())

    def test_language_packs_parity_and_no_unused_keys(self):
        zk = {k for k in vars(language_zhcn) if not k.startswith("_") and k != "cText"}
        ek = {k for k in vars(language_en) if not k.startswith("_") and k != "cText"}
        self.assertEqual(zk, ek)

        from pathlib import Path
        files = ["br.py", "core.py", "ui.py", "battle.py", "normal.py", "tutorials.py"]
        src = "\n".join(Path(f).read_text(encoding="utf-8") for f in files)
        unused = sorted(k for k in zk if k not in src)
        self.assertEqual(unused, [])

    def test_show_chamber_timed_auto_advance(self):
        # <=4 发给 3 秒，>=5 发给 4 秒，直接清屏开始，绝不等待回车
        for count, expected_pause in ((3, 3.0), (4, 3.0), (5, 4.0), (8, 4.0)):
            game = Game(rng=random.Random(1), mode="free")
            game.chamber = [LIVE] + [BLANK] * (count - 1)
            pauses: list[float] = []
            cleared = []
            with (
                patch.object(ui, "desk"),
                patch.object(ui, "tyPrint"),
                patch.object(ui, "wait_enter", side_effect=AssertionError("must not wait for enter")),
                patch.object(ui, "ask", side_effect=AssertionError("must not ask")),
                patch.object(ui, "pause", side_effect=lambda s=1.0: pauses.append(s)),
                patch.object(ui, "clear", side_effect=lambda *a, **kw: cleared.append(True)),
            ):
                battle.show_chamber(game, cheat=False)
            self.assertEqual(pauses, [expected_pause])
            self.assertEqual(len(cleared), 1)

    def test_self_blank_tip_only_in_tutorial_mode(self):
        # 不吃药模式（tutorial）保留规则提示；吃药模式（free）不提示，直接选目标
        for mode, expect_tip in (("tutorial", True), ("free", False)):
            game = Game(rng=random.Random(1), mode=mode)
            game.chamber = [BLANK]
            printed: list[str] = []
            with (
                patch.object(ui, "ask", return_value="0"),
                patch.object(ui, "tyPrint", side_effect=lambda t, *a, **kw: printed.append(t)),
                patch.object(ui, "pause"),
                redirect_stdout(io.StringIO()),
            ):
                battle._player_shoot(game)
            has_tip = any(battle.LANG_AGAIN_IF_SHOT_SELF_BLANK in line for line in printed)
            self.assertEqual(has_tip, expect_tip)

    def test_player_shoot_cannot_be_cancelled(self):
        game = Game(rng=random.Random(1), mode="free")
        game.chamber = [BLANK]
        # 举枪后输入 q、空回车、非法字符均不可取消，直到选 0 或 1 才开枪
        with (
            patch.object(ui, "ask", side_effect=["q", "", "x", "0"]),
            patch.object(ui, "tyPrint"),
            patch.object(ui, "pause"),
            redirect_stdout(io.StringIO()),
        ):
            cont = battle._player_shoot(game)
        self.assertFalse(cont)
        self.assertEqual(game.chamber, [])

    def test_eof_exits_main_menu_cleanly(self):
        with patch.object(ui, "ask", side_effect=EOFError), patch.object(ui, "clear"), redirect_stdout(io.StringIO()):
            with self.assertRaises(EOFError):
                br.main()


if __name__ == "__main__":
    unittest.main()
