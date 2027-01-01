"""用独立的五张牌比较器和教材逐项手算值核对复算工具。"""

from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from math import comb
from random import Random
import unittest

from tools import verify as v


def five(cards):
    """固定五张牌，按重复次数排列点数。与正文工具的直接七张判定分开实现。"""
    counts = Counter(rank for rank, _ in cards)
    groups = sorted(((n, rank) for rank, n in counts.items()), reverse=True)
    shape = tuple(n for n, _ in groups)
    order = tuple(rank for _, rank in groups)
    if len(order) < 5:
        categories = {(2, 1, 1, 1): 1, (2, 2, 1): 2, (3, 1, 1): 3,
                      (3, 2): 6, (4, 1): 7}
        return (categories[shape], *order)
    flush = len({suit for _, suit in cards}) == 1
    wheel = order == (14, 5, 4, 3, 2)
    if wheel or order[0] - order[-1] == 4:
        return 8 if flush else 4, 5 if wheel else order[0]
    return (5 if flush else 0, *order)


class HandTests(unittest.TestCase):
    def test_all_nine_categories(self):
        hands = [
            "AsKcQhJs9d", "AsAcQhJs9d", "AsAcQhQs9d",
            "AsAcAhQs9d", "AsKcQhJsTd", "AsKsQsJs9s",
            "AsAcAhQsQd", "AsAcAhAdQd", "AsKsQsJsTs",
        ]
        self.assertEqual([v.rank(h)[0] for h in hands], list(range(9)))

    def test_best_five_of_seven_independent(self):
        rng = Random(2027)
        for _ in range(1500):
            cards = rng.sample(v.DECK, 7)
            best = max(five(group) for group in combinations(cards, 5))
            self.assertEqual(v.rank_cards(cards), best, msg=str(cards))

    def test_special_kickers_and_low_ace(self):
        self.assertEqual(v.rank("AsAcAhQsQcQd2s"), (6, 14, 12))
        self.assertEqual(v.rank("KsKh9s9h4s4hAc"), (2, 13, 9, 14))
        self.assertEqual(v.rank("Ac2d3h4s5c9h9s"), (4, 5))
        self.assertEqual(v.rank("Ac2c3c4c5c6c6s"), (8, 6))
        self.assertEqual(v.rank("AcKcQcJc9c8c2c"), (5, 14, 13, 12, 11, 9))
        self.assertEqual(v.rank("AsAcAhAdJsJdQh"), (7, 14, 12))

    def test_board_plays_and_ties(self):
        self.assertEqual(v.showdown("As3d", "Ac4d", "5s6h7c8s9d"), (0, 1, 0))
        self.assertEqual(v.showdown("A♣ K♦", "A♥K♣", "A♦ 9♠ 8♥ 6♣ 2♦").equity, F(1, 2))

    def test_reject_impossible_deals(self):
        for h, d, b in [("AsAs", "QcJd", v.TURN), ("AsQs", "QcAs", v.TURN),
                        ("AsQs", "Qc8s", v.TURN), ("AzQs", "QcJd", v.TURN),
                        ("AsQ", "QcJd", v.TURN), ("As", "QcJd", v.TURN),
                        ("AsQs", "QcJd", "Qd8s")]:
            with self.subTest(hero=h, villain=d, board=b), self.assertRaises(ValueError):
                v.showdown(h, d, b)

    def test_combinations(self):
        for pattern, count in (("AA", 6), ("AK", 16), ("AKs", 4), ("AKo", 12)):
            self.assertEqual(len(set(v.combos(pattern, ""))), count)
        self.assertEqual(len(list(v.combos("QJ", "AsQs" + v.RIVER))), 8)


class ChapterTests(unittest.TestCase):
    def test_05_set_and_dirty_outs(self):
        self.assertEqual(v.pocket_sevens(), {3: 2112, 6: 144, 7: 48})
        self.assertEqual(comb(50, 3) - comb(48, 3), 2304)
        self.assertEqual(v.showdown("AsQs", "8c8d", v.TURN), (8, 0, 36))
        self.assertEqual(v.showdown("AsQs", "QcJd", v.TURN), (42, 0, 2))
        self.assertEqual(v.showdown("AsQs", "8c8d", v.TURN + "3s"), (0, 0, 1))

    def test_05_draws(self):
        hand, flop = v.parse("9s8s"), v.parse("7s6sKd")
        unseen = set(v.DECK) - set(hand + flop)
        made = {4, 5, 8}
        ways = sum(v.rank_cards(hand + flop + extra)[0] in made
                   for extra in combinations(unseen, 2))
        self.assertEqual(ways, comb(47, 2) - comb(32, 2))

    def test_06_weights_and_ties(self):
        self.assertEqual(v.river_call(), (0, -6, F(30, 19)))
        draws = v.combined(v.showdown("9s8s", hand, v.DRAW) for hand in ("AhKc", "AsKs"))
        self.assertEqual(draws.equity, F(23, 88))

    def test_07_shove_vs_check(self):
        self.assertEqual(v.semi_bluff(), ([15, 15, 13, 8], F(50, 11), F(255, 22)))

    def test_08_future_payments(self):
        for villain in ("AhKh", "AdKc"):
            e = v.showdown("As4s", villain, "Ks8d3sJh").equity
            self.assertEqual(e, F(9, 44))
            self.assertEqual(10 / e - 40, F(80, 9))
        self.assertEqual(v.reverse_implied(), -F(56, 44))

    def test_11_full_matrix(self):
        rows = v.flop_matrix()
        wins = [[55, 867, 779, 808, 972, 963], [19, 834, 763, 772, 971, 971],
                [19, 810, 763, 772, 963, 971], [91, 87, 772, 764, 971, 967]]
        self.assertEqual([[r.wins for r in row] for row in rows], wins)
        for i, row in enumerate(rows):
            for j, r in enumerate(row):
                self.assertEqual(sum(r), 990)
                self.assertEqual(r.ties, (12, 36, 60, 0)[i] if j == 1 else 0)
        result = v.combined(r for row in rows for r in row)
        self.assertEqual(result.equity, F(16724 + 54, 23760))

    def test_11_check_raise_frequency(self):
        rows = v.check_raise()
        self.assertEqual(rows["88"], (156, 0, 2814))
        self.assertEqual(rows["33"], (165, 0, 2805))
        self.assertEqual(rows["JTs"], (3140, 0, 820))
        self.assertEqual(v.combined(rows.values()).equity, F(3461, 9900))
        twice = [rows["88"], rows["33"]] * 2
        self.assertEqual(v.combined(twice + [rows["JTs"]]).equity, F(1891, 7920))

    def test_13_river_bets_and_blockers(self):
        self.assertEqual(v.river_sizes(), {0: F(602, 41), 12: F(734, 41), 20: F(502, 41)})
        self.assertEqual(v.blockers("KcQh"), (4, 0, 7))
        self.assertEqual(v.blockers("KcQs"), (2, 0, 7))

    def test_19_range_and_frequency(self):
        rows = v.bubble_range()
        self.assertEqual([sum(row) for row in rows.values()], [132, 132, 88, 264])
        self.assertEqual([row.wins for row in rows.values()], [39, 42, 82, 252])
        self.assertEqual(v.combined(rows.values()), (415, 0, 201))
        half_kings = list(rows.values()) + [rows["QJ", True], rows["QJ", False]]
        self.assertEqual(v.combined(half_kings).equity, F(749, 968))

    def test_19_icm_outcomes(self):
        fold, win, loss = v.icm((4, 26, 10)), v.icm((4, 13, 23)), v.icm((4, 36, 0))
        split = v.icm((4, F(49, 2), F(23, 2)))
        for payouts in (fold, win, loss, split):
            self.assertEqual(sum(payouts), 100)
        self.assertEqual(fold[2], F(2185, 63))
        self.assertEqual(win[2], F(2599, 54))
        self.assertEqual(loss, (42, 58, 0))
        self.assertEqual(split[2], F(40963, 1116))
        self.assertEqual(round(float(F(415, 616) * win[2] - fold[2]), 2), -2.26)
        btn_gain = (415 * win[0] + 201 * loss[0]) / 616 - fold[0]
        self.assertEqual(round(float(btn_gain), 2), 7.93)

    def test_19_icm_thresholds(self):
        self.assertEqual(v.bubble_threshold((100, 0, 0)), F(10, 23))
        self.assertEqual(v.bubble_threshold((80, 20, 0)), F(2820, 4991))
        self.assertEqual(v.bubble_threshold((60, 40, 0)), F(570, 791))
        self.assertEqual(v.bubble_threshold((50, 50, 0)), F(5610, 6923))


if __name__ == "__main__":
    unittest.main()
