"""教材牌例复算。只用标准库，默认打印教材数据，--showdown 可换牌。"""

import argparse
from fractions import Fraction as F
from itertools import combinations, product
from math import comb
from typing import NamedTuple


RANKS = "23456789TJQKA"
SUITS = "SHDC"
SYMBOLS = str.maketrans("♠♥♦♣", SUITS)
DECK = tuple(product(range(2, 15), SUITS))
NAMES = ("高牌", "一对", "两对", "三条", "顺子", "同花", "葫芦", "四条", "同花顺")


def parse(text):
    """'As Q♠' → ((14, 'S'), (12, 'S'))。10 用 T。"""
    text = "".join(text.split()).upper().translate(SYMBOLS)
    if len(text) % 2:
        raise ValueError("每张牌用两个字符，例如 As 或 A♠，10 写作 T")
    cards = []
    for rank, suit in zip(text[::2], text[1::2]):
        if rank not in RANKS or suit not in SUITS:
            raise ValueError("无法识别的牌 " + rank + suit)
        card = (RANKS.index(rank) + 2, suit)
        if card in cards:
            raise ValueError("同一张牌重复出现 " + rank + suit)
        cards.append(card)
    return tuple(cards)


def straight_high(ranks):
    """返回顺子的最高点数，A 在 A2345 中作 1。"""
    if 14 in ranks:
        ranks = ranks | {1}
    for high in sorted(ranks, reverse=True):
        if high >= 5 and {high - 1, high - 2, high - 3, high - 4} <= ranks:
            return high
    return 0


def rank_cards(cards):
    """已验证互异的 5 至 7 张牌。元组先比牌型，再依次比较点数。"""
    if not 5 <= len(cards) <= 7:
        raise ValueError("比较牌型需要五至七张牌")
    counts = {}
    suited = {}
    for rank, suit in cards:
        counts[rank] = counts.get(rank, 0) + 1
        suited.setdefault(suit, []).append(rank)
    high = sorted(counts, reverse=True)
    flush = next((values for values in suited.values() if len(values) >= 5), None)
    if flush:
        top = straight_high(set(flush))
        if top:
            return 8, top
    for rank in high:
        if counts[rank] == 4:
            return 7, rank, max(r for r in high if r != rank)
    trips = [r for r in high if counts[r] == 3]
    pairs = [r for r in high if counts[r] >= 2]
    if trips and len(pairs) >= 2:
        return 6, trips[0], max(r for r in pairs if r != trips[0])
    if flush:
        return (5, *sorted(flush, reverse=True)[:5])
    top = straight_high(set(high))
    if top:
        return 4, top
    if trips:
        return (3, trips[0], *[r for r in high if r != trips[0]][:2])
    if len(pairs) >= 2:
        return 2, pairs[0], pairs[1], max(r for r in high if r not in pairs[:2])
    if pairs:
        return (1, pairs[0], *[r for r in high if r != pairs[0]][:3])
    return (0, *high[:5])


def rank(text):
    return rank_cards(parse(text))


class Result(NamedTuple):
    wins: int
    ties: int
    losses: int

    @property
    def equity(self):
        return F(2 * self.wins + self.ties, 2 * sum(self))


def showdown(hero, villain, board):
    """两手明牌，枚举全部未发公共牌。统计从第一手牌的角度出发。"""
    h, v, b = map(parse, (hero, villain, board))
    if len(h) != 2 or len(v) != 2 or not 3 <= len(b) <= 5:
        raise ValueError("双方各两张底牌，公共牌为三、四或五张")
    known = set(h + v + b)
    if len(known) != len(h + v + b):
        raise ValueError("底牌与公共牌之间有重复牌")
    remaining = [card for card in DECK if card not in known]
    wins = ties = losses = 0
    for extra in combinations(remaining, 5 - len(b)):
        a = rank_cards(h + b + extra)
        d = rank_cards(v + b + extra)
        if a > d:
            wins += 1
        elif a == d:
            ties += 1
        else:
            losses += 1
    return Result(wins, ties, losses)


def combined(results):
    return Result(*(sum(x) for x in zip(*results)))


def combos(pattern, dead):
    """从两点数记号生成所有合法组合。s 限同花，o 限非同花。"""
    blocked = set(parse(dead))
    first, second = pattern[:2]
    for a, b in product(SUITS, repeat=2):
        if first == second and a >= b:
            continue
        if pattern.endswith("s") and a != b or pattern.endswith("o") and a == b:
            continue
        hand = first + a + second + b
        if not blocked.intersection(parse(hand)):
            yield hand


TURN = "Qd8s3c6s"
RIVER = TURN + "2h"
DRAW = "7s6sKd2c"


def pocket_sevens():
    """第 5 章。恰好暗三、葫芦、四条，只计翻牌至少含一张 7 的情形。"""
    hole = parse("7c7d")
    counts = {3: 0, 6: 0, 7: 0}
    for flop in combinations([c for c in DECK if c not in hole], 3):
        if any(r == 7 for r, _ in flop):
            counts[rank_cards(hole + flop)[0]] += 1
    return counts


def river_call():
    """第 6 章。三种下注范围对应的跟注 EV。"""
    hero = "AsQs"
    values = list(combos("88", hero + RIVER)) + list(combos("66", hero + RIVER))
    base = values + ["KsJs", "JsTs"]
    split = base + ["AhQc", "AcQh"]

    def ev(hands, discount):
        weights = [F(1, 2) if discount and v == "JsTs" else 1 for v in hands]
        total = sum(showdown(hero, v, RIVER).equity * w for v, w in zip(hands, weights))
        return 120 * total / sum(weights) - 30

    return ev(base, False), ev(base, True), ev(split, True)


def semi_bluff():
    """第 7 章。四手等权对手牌，只有第一手面对全下弃牌。"""
    hands = ["KcQh", "AhKc", "KcKh", "AsKs"]
    rows = [showdown("9s8s", v, DRAW) for v in hands]
    called = combined(rows[1:]).equity * 120 - 40
    shove = F(40, 4) + F(3, 4) * called
    check = combined(rows).equity * 40
    return [r.wins for r in rows], shove, check


def reverse_implied():
    """第 8 章。来 4 或 9 时再跟 15，其他河牌弃牌。"""
    value = F(0)
    for hand, weight in [("KsQc", F(4, 5)), ("JhTc", F(1, 5))]:
        total = -36 * 10
        for r, suit in product("49", SUITS):
            e = showdown("6c5c", hand, "7d8sQh2c" + r + suit).equity
            total += 70 * e - 25
        value += weight * total / 44
    return value


def flop_matrix():
    """第 11 章第 2 节。每格 990 局，顺序与教材一致。"""
    btn = ["AsKs", "AsQh", "AsJd", "KcKd"]
    bb = ["2c2d", "Ah9h", "8c7c", "7s6s", "KhQs", "QdJs"]
    return [[showdown(h, v, "Ac7d2s") for v in bb] for h in btn]


def check_raise():
    """第 11 章第 6 节。枚举 88、33 和 JTs。"""
    h, b = "AsQs", "Qd8s3c"
    return {p: combined(showdown(h, v, b) for v in combos(p, h + b))
            for p in ("88", "33", "JTs")}


def river_sizes():
    """第 13 章。分别计算过牌、下 12 和下 20 的净收益。"""
    hero, pot = "AsQs", F(43, 2)
    table = []
    for group in ("KQ", "QJ", "QT", "88", "66", "33", "54s"):
        # QJ、QT 只愿意跟到 12，其余愿意跟到 20。
        limit = 12 if group in ("QJ", "QT") else 20
        table.extend((v, limit) for v in combos(group, hero + RIVER))
    table.extend((v, 0) for v in ("JsTs", "Js9s", "Ts9s", "9s7s"))
    equities = [(showdown(hero, hand, RIVER).equity, limit) for hand, limit in table]
    return {bet: sum(e * (pot + 2 * bet) - bet if bet <= limit else pot
                     for e, limit in equities) / len(table) for bet in (0, 12, 20)}


def blockers(hero):
    """第 13 章。Q 的花色改变可用的诈唬组合数。"""
    b = "Kd9s4s2h2c"
    hands = [v for p in ("99", "44", "K9s") for v in combos(p, hero + b)]
    for v in ("QsJs", "QsTs", "JsTs", "As5s"):
        if not set(parse(v)).intersection(parse(hero + b)):
            hands.append(v)
    return combined(showdown(hero, v, b) for v in hands)


def bubble_range():
    """第 19 章。先按底牌分组，再按关键黑桃是否仍可发出分组。"""
    hero = "AsQs"
    groups = {}
    for pattern, blocker in (("KK", "KS"), ("QJ", "JS")):
        hands = list(combos(pattern, hero + TURN))
        for blocked in (True, False):
            rows = [showdown(hero, v, TURN) for v in hands if (blocker in v) == blocked]
            groups[pattern, blocked] = combined(rows)
    return groups


def icm(stacks, prizes=(60, 40, 0)):
    """三人 ICM，按按钮、小盲、大盲的顺序返回期望奖金。"""
    if len(stacks) != 3 or len(prizes) != 3 or min(stacks) < 0 or sum(x > 0 for x in stacks) < 2:
        raise ValueError("本例需要三位选手，至少两人仍有筹码")
    total = sum(stacks)
    first, second, third = prizes
    payouts = []
    for i, chips in enumerate(stacks):
        p1 = F(chips, total)
        # 枚举对手先夺冠的两条路，按余下筹码占比算自己的第二名概率。
        p2 = sum(F(other, total) * F(chips, total - other)
                 for j, other in enumerate(stacks) if i != j)
        payouts.append(first * p1 + second * p2 + third * (1 - p1 - p2))
    return tuple(payouts)


def bubble_threshold(prizes):
    """无平局时，跟注与弃牌奖金期望相等所需的胜率。"""
    fold = icm((4, 26, 10), prizes)[2]
    win = icm((4, 13, 23), prizes)[2]
    loss = icm((4, 36, 0), prizes)[2]
    if win == loss:
        raise ValueError("胜负对应的奖金相同，无法求唯一门槛")
    return (fold - loss) / (win - loss)


def percent(value):
    return f"{float(value):.2%}"


def net(value):
    return f"{float(value):+.2f} bb"


def report():
    counts = pocket_sevens()
    print("第 5 章　翻牌出现 7 的分类", {NAMES[k]: n for k, n in counts.items()})
    print("　至少出现一张 7", percent(F(sum(counts.values()), comb(50, 3))))
    for v in ("8c8d", "QcJd"):
        result = showdown("AsQs", v, TURN)
        print(f"　AsQs 对 {v}，胜 {result.wins}/{sum(result)}，权益 {percent(result.equity)}")
    print("第 6 章　三次跟注 EV", *map(net, river_call()))
    wins, shove, check = semi_bluff()
    print(f"第 7 章　获胜的河牌张数 {wins}，全下 {net(shove)}，过牌 {net(check)}")
    e = showdown("As4s", "AhKh", "Ks8d3sJh").equity
    print("第 8 章　同花命中后还需平均多收", net(10 / e - 40))
    print("　低端顺子例从转牌算的跟注 EV", net(reverse_implied()))
    matrix = flop_matrix()
    print("第 11 章　按钮胜局/平局，每格 990 局")
    print("　      22      A9      87      76      KQ      QJ")
    for title, row in zip(["AK", "AQ", "AJ", "KK"], matrix):
        print("　" + title, *(f"{r.wins}/{r.ties}".rjust(7) for r in row))
    all_flops = combined(r for row in matrix for r in row)
    print(f"　共 {sum(all_flops)} 局，胜 {all_flops.wins}，平 {all_flops.ties}，权益 {percent(all_flops.equity)}")
    rows = check_raise()
    for p, r in rows.items():
        print(f"　面对 {p}，胜 {r.wins}/{sum(r)}，平 {r.ties}，权益 {percent(r.equity)}")
    sets = combined([rows["88"], rows["33"]])
    print("　JTs 总加注", percent(combined(rows.values()).equity),
          "只在半数时候加注", percent(combined([sets, sets, rows["JTs"]]).equity))
    print("第 13 章　过牌、下 12、下 20", *map(net, river_sizes().values()))
    for hero in ("KcQh", "KcQs"):
        r = blockers(hero)
        print(f"　{hero} 胜 {r.wins}/{sum(r)}，跟注 EV {net(180 * r.equity - 60)}")

    groups = bubble_range()
    result = combined(groups.values())
    print("第 19 章　KK 含/不含 K♠、QJ 含/不含 J♠ 各组获胜局数", *(r.wins for r in groups.values()))
    print(f"　胜 {result.wins}/{sum(result)}，平 {result.ties}，胜率 {percent(result.equity)}")
    print(f"　筹码门槛 {percent(F(10, 23))}，跟注相对弃牌 {net(23 * result.equity - 10)}")
    for prizes in [(100, 0, 0), (80, 20, 0), (60, 40, 0), (50, 50, 0)]:
        threshold = bubble_threshold(prizes)
        action = "跟" if result.equity > threshold else "弃"
        print(f"　奖金 {prizes}，ICM 门槛 {percent(threshold)}，{action}")
    fold = icm((4, 26, 10))
    win, loss = icm((4, 13, 23)), icm((4, 36, 0))
    call = [result.equity * w + (1 - result.equity) * l for w, l in zip(win, loss)]
    print("　奖金 (60, 40, 0)，跟注使三人奖金期望分别改变（BTN、SB、BB）",
          *(f"{float(c - f):+.2f}" for c, f in zip(call, fold)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--showdown", nargs=3, metavar=("自己", "对手", "公共牌"),
                        help="枚举单挑，例如 --showdown AsQs QcJd Qd8s3c6s")
    args = parser.parse_args()
    if not args.showdown:
        report()
        return
    try:
        r = showdown(*args.showdown)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"共 {sum(r)} 局，胜 {r.wins}，平 {r.ties}，负 {r.losses}，第一手牌权益 {percent(r.equity)}")


if __name__ == "__main__":
    main()
