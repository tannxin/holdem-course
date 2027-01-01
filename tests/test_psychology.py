"""复算第 16、17 章。读取正文的公共牌和底池，单独核算双方投入与决策收益。"""

from fractions import Fraction as F
from pathlib import Path
import re
import unittest

from tools import verify as v


CHAPTERS = Path(__file__).resolve().parents[1] / "chapters"


def hand_log(chapter, number=1):
    """按章内顺序读取街道表。每行只取明牌和行动后的底池。"""
    text = (CHAPTERS / f"{chapter}.md").read_text(encoding="utf-8")
    tables = re.split(r"(?m)^\|\s*街\s*\|[^\n]*\n[^\n]*\n", text)
    rows = [line.strip("|").split("|") for line in tables[number].splitlines()[:4]]
    board = "".join(row[0].strip() for row in rows[1:])
    pots = [F(re.match(r"\s*([\d.]+)", row[-1])[1]) for row in rows]
    return board, pots


def bluff_ev(pot, bet, folds):
    return folds * pot - (1 - folds) * bet


def posterior(bluffs, values, a, b):
    """给定诈唬、价值两类的线索发生率，求观察到线索后的诈唬份额。"""
    return bluffs * a / (bluffs * a + values * b)


class Reads(unittest.TestCase):
    def test_16_frequency_denominators(self):
        self.assertEqual([bluff_ev(12, 4, F(n, 10)) for n in (7, 2, 3)],
                         [F("7.2"), F("-0.8"), F("0.8")])
        self.assertEqual(bluff_ev(12, 4, F(1, 4)), 0)
        # 八次下注中一手已知诈唬，一手已知价值，另六手未亮。
        self.assertEqual((F(1, 8), F(1 + 6, 8)), (F("0.125"), F("0.875")))

    def test_16_showdown_and_prior_range(self):
        board, pots = hand_log(16)
        self.assertEqual(v.parse(board), v.parse("Jd8c5c2d2h"))
        hero = "ThTc"
        # 两人桌，无死钱。河牌行停在老许全下、林舟尚未跟注。
        self.assertEqual(pots, [2 * 4, 2 * (4 + 8), 2 * (4 + 8 + 28), 80 + 80])
        call = 120 - (4 + 8 + 28)
        final = pots[-1] + call
        self.assertEqual((call, final, call / final), (80, 240, F(1, 3)))
        sets = [hand for pair in ("JJ", "88", "55") for hand in v.combos(pair, hero + board)]
        missed = ["AcQc", "KcQc", "9c7c"]
        suited_aj = list(v.combos("AJs", hero + board))
        for hands, expected in [(sets, (0, 0, 9)), (missed, (3, 0, 0)),
                                (suited_aj, (0, 0, 3))]:
            self.assertEqual(v.combined(v.showdown(hero, h, board) for h in hands), expected)
        self.assertEqual(final * F(len(missed), len(sets + missed)) - call, -20)
        self.assertEqual(v.rank(hero + board), (2, 10, 2, 11))
        self.assertEqual(v.rank("AcJc" + board), (2, 11, 2, 14))
        self.assertEqual(final * v.showdown(hero, "AcJc", board).equity - 120, -120)

    def test_16_long_pause(self):
        a, b = F(18, 18 + 12), F(27, 27 + 63)
        q = posterior(3, 9, a, b)
        self.assertEqual((a / b, q, 240 * q - 80), (2, F("0.40"), 16))
        self.assertEqual(posterior(3, 9, F(3, 2) * b, b), F(1, 3))
        # 数两遍筹码的条件频率相同，不能把长考的似然比再乘一次。
        self.assertEqual(posterior(18, 27, F(12, 18), F(18, 27)), q)
        self.assertEqual(posterior(3, 9, 1 - a, 1 - b), F("0.16"))
        self.assertEqual(posterior(3, 12, a, b), F(1, 3))
        aj_slow = 3 * a / (3 * a + 9 * b + 3 * a)
        self.assertEqual((aj_slow, 240 * aj_slow - 80), (F(2, 7), F(-80, 7)))

    def test_16_alternate_priors_and_brier(self):
        q = posterior(3, 9, F("0.4"), F("0.3"))
        self.assertEqual((q, q * 240 - 80), (F(4, 13), F(-80, 13)))
        self.assertEqual(posterior(1, 5, F(12, 20), F(6, 20)), F(2, 7))
        predictions = (F("0.2"), F("0.5"), F("0.8"))
        score = sum((p - y) ** 2 for p, y in zip(predictions, (0, 1, 0))) / 3
        self.assertEqual(score, F("0.31"))
        self.assertGreater(score, F(1, 4))


class FourHands(unittest.TestCase):
    def test_17_street_pots_and_net_winnings(self):
        # 每行给出有效筹码、已弃玩家贡献、双方逐街匹配投入、河牌匹配额、
        # 最终可分底池与本手净收益。第二手无人跟的 14 退回，不计匹配额。
        cases = [
            (100, 1.5, (4.5, 6, 14), 30, 110.5, 56),
            (100, 0.5, (2.5, 2, 6), 0, 21.5, 11),
            (100, 0.5, (2.5, 1.5, 0), 3.5, 15.5, 8),
            (80, 0, (7, 4, 9), 60, 160, 80),
        ]
        for i, (stack, dead, bets, river, expected_pot, net) in enumerate(cases, 1):
            with self.subTest(hand=i):
                _, pots = hand_log(17, i)
                contributed = 0
                for j, bet in enumerate(bets):
                    contributed += bet
                    self.assertEqual(pots[j], dead + 2 * contributed)
                self.assertEqual(pots[-1], pots[-2])
                self.assertLessEqual(contributed + (14 if i == 2 else river), stack)
                pot = pots[-1] + 2 * river
                self.assertEqual(pot, expected_pot)
                self.assertEqual(pot - contributed - river, net)

    def test_17_first_hand_value_bet(self):
        board, pots = hand_log(17, 1)
        self.assertEqual(v.parse(board), v.parse("Qd8s3c6s2h"))
        self.assertEqual(v.showdown("AsQs", "QcJd", board), (1, 0, 0))
        self.assertEqual(v.rank("5c4c" + board), (4, 6))
        small = F((14 - 4) * 15, 20)
        big = [F((n - 4) * 30, 20) for n in (10, 9, 8)]
        self.assertEqual(small, F("7.5"))
        self.assertEqual(big, [9, small, 6])
        final = pots[-1] + 2 * 75
        self.assertEqual(final, F("200.5"))
        self.assertEqual(f"{float((75 - 30) / final):.2%}", "22.44%")

    def test_17_second_hand_no_showdown(self):
        board, pots = hand_log(17, 2)
        self.assertEqual(v.parse(board), v.parse("Qs8d3sKh2c"))
        # 老何弃牌，未亮底牌。只检查已知的七张牌及转牌时的顺子补牌。
        self.assertEqual(v.rank("JdTd" + board), (0, 13, 12, 11, 10, 8))
        known = v.parse("JdTd" + board)[:-1]
        outs = {c for c in v.DECK if c not in known and v.rank_cards(known + (c,))[0] == 4}
        self.assertEqual(outs, {(rank, suit) for rank in (9, 14) for suit in v.SUITS})
        pot = pots[-1]
        self.assertEqual(14 / (pot + 14), F(28, 71))
        self.assertEqual(bluff_ev(pot, 14, F(4 + 6, 20)), F("3.75"))
        self.assertEqual(bluff_ev(pot, 14, F(1 + 6, 20)), F("-1.575"))
        bet, check = bluff_ev(pot, 14, F(8, 20)), pot * F(2, 20)
        self.assertEqual((bet, check), (F("0.20"), F("2.15")))

    def test_17_third_hand_lead_or_check(self):
        board, pots = hand_log(17, 3)
        self.assertEqual(v.parse(board), v.parse("9d6s2hQh4c"))
        self.assertEqual(v.showdown("9c8c", "Ac6c", board), (1, 0, 0))
        lead = (7 - 4) * F("3.5") / 20
        fold = -pots[-1] / 20
        calls = [F((bluffs - 3) * 6, 20) for bluffs in (1, 4, 5, 6)]
        self.assertEqual((lead, calls[0], fold), (F("0.525"), F("-0.6"), F("-0.425")))
        self.assertEqual(calls[-1], F("0.9"))
        self.assertLess(calls[1], lead)
        self.assertGreater(calls[2], lead)

    def test_17_fourth_hand_draw_and_nuts(self):
        board, pots = hand_log(17, 4)
        self.assertEqual(v.parse(board), v.parse("Kh9c4h2s8h"))
        known = v.parse("Ah5h" + board)[:-1]
        unseen = set(v.DECK) - set(known)
        outs = {c for c in unseen if v.rank_cards(known + (c,))[0] in (4, 5, 8)}
        self.assertEqual((len(outs), len(unseen)), (12, 46))
        self.assertEqual(9 / pots[2], F("0.225"))
        self.assertEqual(v.rank("Ah5h" + board), (5, 14, 13, 8, 5, 4))
        self.assertEqual(v.rank("QhJh" + board), (5, 13, 12, 11, 8, 4))
        self.assertEqual(v.showdown("Ah5h", "QhJh", board), (1, 0, 0))

    def test_17_fourth_hand_check_raise(self):
        lead, jam = F(30 * (4 + 6), 20), F(60 * (4 + 2), 20)
        call = F(30 * (4 + 1 + 6), 20)

        def raise_gain(bluffs, callers):
            return F(30 * (4 + 1 + bluffs + callers), 20)

        self.assertEqual((lead, jam, call, raise_gain(6, 4)), (15, 18, F("16.5"), F("22.5")))
        self.assertEqual(raise_gain(2, 4), F("16.5"))
        self.assertEqual(raise_gain(6, 2), F("19.5"))
        self.assertEqual(raise_gain(6, 1), jam)

    def test_17_slow_play(self):
        self.assertEqual(v.showdown("8c8d", "AhKh", "8h7h6s3h"), (10, 0, 34))
        self.assertEqual(v.showdown("8c8d", "7c7d", "8h7h6s3h"), (43, 0, 1))
        self.assertEqual(v.showdown("8c8d", "7c7d", "8h7h6s3h7s"), (0, 0, 1))

    def test_17_table_image(self):
        def extra(p):
            small = 30 * (p * F("0.6") + (1 - p) * F("0.4"))
            big = 60 * (p * F("0.38") + (1 - p) * F("0.12"))
            return small, big

        self.assertEqual(extra(F(1, 2)), (15, 15))
        small, big = extra(F("0.6"))
        self.assertEqual((small, big, big - small), (F("15.60"), F("16.56"), F("0.96")))


class FinalHands(unittest.TestCase):
    def test_21_different_opponents(self):
        hero, board = "KcJd", "Kh9s3s4d2c"
        value = [h for pair in ("99", "33", "44") for h in v.combos(pair, hero+board)]
        value.append("As5s")
        air = ["QsJs", "QsTs", "JsTs", "AsQs", "AsJs", "AsTs"]
        self.assertEqual(v.combined(v.showdown(hero, h, board) for h in value), (0,0,10))
        self.assertEqual(v.combined(v.showdown(hero, h, board) for h in air), (6,0,0))
        pot = 2 * (F("2.25") + F("2.5") + 5 + 15) + F("0.5")
        self.assertEqual(pot, 50)
        self.assertEqual([pot * F(n,10+n) - 15 for n in (2,6,4)],
                         [F(-20,3),F(15,4),F(-5,7)])

    def test_21_induce_raise(self):
        from itertools import combinations
        board, hero = v.parse("Kd7c2s9c3h"), v.parse("KsKh")
        target = v.rank_cards(board + hero)
        unseen = set(v.DECK) - set(board + hero)
        self.assertTrue(all(v.rank_cards(board+h)<target for h in combinations(unseen,2)))
        self.assertEqual(2*(F("2.25")+F("1.5")+6)+F("0.5"),20)
        self.assertEqual([F(10*8+n*32,20) for n in (3,2,1)],
                         [F("8.8"),F(8*18,20),F("5.6")])


if __name__ == "__main__":
    unittest.main()
