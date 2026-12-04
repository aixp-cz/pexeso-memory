"""Kalibrace odhadu paměti ze stránky docs/index.html (věrný přepis logiky z JS).

Přepsáno z JS: log, lastIdx, depth, humanTurnStart (příležitost typu 2: pend2),
onCard (typ 1: pend1, zápis {d, ok}), estimate(list, 64), memSet, botTurn (bez taktiky).
Implementační zkratka (matematicky shodná): log je držen jako seznam `order` pozic
seřazený podle posledního otočení; depth(p, excl) = počet pozic s lastIdx větším než p
(mimo p a excl) = počet různých pozic ukázaných po posledním otočení p.
memSet(k) = posledních k prvků `order`, bez odebraných (odebrané ale zabírají místo, jako v JS).
"""
import math
import os
import random
import sys

RESULTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
from multiprocessing import Pool

MAXK = 64
LN = math.log


class Game:
    def __init__(self, N, rng):
        self.N = N
        self.rng = rng
        pairs = N // 2
        deck = []
        for i in range(pairs):
            deck += [i, i]
        rng.shuffle(deck)
        self.deck = deck
        self.partner_of = [0] * N
        pos = {}
        for i, v in enumerate(deck):
            if v in pos:
                self.partner_of[i] = pos[v]
                self.partner_of[pos[v]] = i
            else:
                pos[v] = i
        self.state = [0] * N
        self.order = []          # pozice podle posledního otočení (nejstarší první)
        self.lastIdx = [-1] * N  # index posledního otočení v deníku
        self.loglen = 0
        self.pairsLeft = pairs

    def flip(self, p):
        self.state[p] = 1
        if self.lastIdx[p] >= 0:
            self.order.remove(p)
        self.order.append(p)
        self.lastIdx[p] = self.loglen
        self.loglen += 1

    def depthAll(self, p):
        return len(self.order) - 1 - self.order.index(p)

    def depth(self, p, excl):
        # počet různých pozic ukázaných po posledním otočení p, mimo p a excl
        o = self.order
        i = o.index(p)
        d = len(o) - 1 - i
        for q in excl:
            if self.lastIdx[q] > self.lastIdx[p]:
                d -= 1
        return d


class Player:
    """kind: 'fifo' (param k) nebo 'decay' (param h)."""

    def __init__(self, kind, param, rng):
        self.kind = kind
        self.param = param
        self.rng = rng
        self.M = set()

    def seen(self, g, p):  # voláno při každém otočení (oběma hráči)
        if self.kind == 'decay':
            pf = 1.0 / self.param
            r = self.rng.random
            self.M = {q for q in self.M if r() >= pf}
            self.M.add(p)

    def mem(self, g):
        if self.kind == 'fifo':
            s = g.order[-self.param:]
            return {p for p in s if g.state[p] != 2}
        return {p for p in self.M if g.state[p] != 2}


def play(N, human, bot, rng, opps):
    g = Game(N, rng)
    players = [human, bot]
    turn = 0 if rng.random() < 0.5 else 1

    def do_flip(p):
        g.flip(p)
        for pl in players:
            pl.seen(g, p)

    while g.pairsLeft > 0:
        P = players[turn]
        ishuman = (turn == 0)
        while True:
            pend2 = None
            pend2b = None
            Ddown = sum(1 for x in g.state if x == 0)
            luck = min(0.9, max(0.02, 1.0 / (Ddown - 1))) if Ddown > 1 else 0.9
            if ishuman:  # humanTurnStart
                best = None
                best2 = None
                for p in range(N):
                    if g.state[p] != 0 or g.lastIdx[p] < 0:
                        continue
                    q = g.partner_of[p]
                    if q < p or g.state[q] != 0 or g.lastIdx[q] < 0:
                        continue
                    d = max(g.depth(p, [q]), g.depth(q, [p]))
                    if best is None or d < best:
                        best = d
                    d2 = max(g.depthAll(p), g.depthAll(q))
                    if best2 is None or d2 < best2:
                        best2 = d2
                if best is not None:
                    pend2 = best
                    pend2b = best2
            mem = P.mem(g)
            a = b = -1
            byVal = {}
            for p in mem:
                byVal.setdefault(g.deck[p], []).append(p)
            known = [v for v in byVal if len(byVal[v]) == 2]
            if known:
                pr = byVal[rng.choice(sorted(known))]
                a, b = pr[0], pr[1]
            else:
                down = [p for p in range(N) if g.state[p] == 0]
                unk = [p for p in down if p not in mem]
                a = rng.choice(unk if unk else down)
            pend1 = None
            if ishuman and pend2 is None:  # onCard, první karta
                q = g.partner_of[a]
                if g.lastIdx[q] >= 0 and g.state[q] == 0 and g.lastIdx[a] < 0:
                    pend1 = (g.depth(q, [a]), q)
                    pend1_luck = luck
            do_flip(a)
            if b < 0:
                pa = g.partner_of[a]
                if pa in mem and g.state[pa] == 0:
                    b = pa
                else:
                    cand = [p for p in range(N) if g.state[p] == 0 and p != a and p not in mem]
                    if not cand:
                        cand = [p for p in range(N) if g.state[p] == 0 and p != a]
                    b = rng.choice(cand)
            do_flip(b)
            match = g.deck[a] == g.deck[b]
            if ishuman:  # onCard, druhá karta
                if pend2 is not None:
                    opps.append((pend2, match, pend2b, luck))
                elif pend1 is not None:
                    opps.append((pend1[0], b == pend1[1], pend1[0], pend1_luck))
            if match:
                g.state[a] = 2
                g.state[b] = 2
                g.pairsLeft -= 1
                if g.pairsLeft == 0:
                    return
                continue
            g.state[a] = 0
            g.state[b] = 0
            break
        turn = 1 - turn


LP = {(True, True): LN(.9), (True, False): LN(.1), (False, True): LN(.05), (False, False): LN(.95)}


def estimate(lst, maxK=MAXK, v=1):
    best = -math.inf
    ll = [0.0] * (maxK + 1)
    for k in range(1, maxK + 1):
        s = 0.0
        if v == 1:
            for o in lst:
                s += LP[(o[0] < k, o[1])]
        else:
            for o in lst:
                if o[2] < k:
                    s += LN(.9) if o[1] else LN(.1)
                else:
                    s += LN(o[3]) if o[1] else LN(1 - o[3])
        ll[k] = s
        if s > best:
            best = s
    khat = 1
    for k in range(1, maxK + 1):
        if ll[k] >= best - 1e-9:
            khat = k
            break
    lo, hi = maxK, 1
    th = best - LN(8)
    for k in range(1, maxK + 1):
        if ll[k] >= th:
            lo = min(lo, k)
            hi = max(hi, k)
    return khat, lo, hi


def pct(v, q):
    v = sorted(v)
    if not v:
        return float('nan')
    x = q * (len(v) - 1)
    i = int(math.floor(x))
    j = min(i + 1, len(v) - 1)
    return v[i] + (v[j] - v[i]) * (x - i)


def cell(args):
    N, kind, param, oppk, reps, seed = args
    rng = random.Random(seed)
    out = {1: [], 3: [], 21: [], 23: []}  # (khat, lo, hi, n); 2x = v2
    for _ in range(reps):
        allop = []
        for gi in range(3):
            human = Player(kind, param, rng)
            bot = Player('fifo', oppk, rng)
            ops = []
            play(N, human, bot, rng, ops)
            allop += ops
            if gi == 0:
                out[1].append(estimate(ops) + (len(ops),))
                out[21].append(estimate(ops, v=2) + (len(ops),))
        out[3].append(estimate(allop) + (len(allop),))
        out[23].append(estimate(allop, v=2) + (len(allop),))
    return args, out


def summarize(res, ktrue):
    n = len(res)
    vis = [r for r in res if r[3] >= 6]  # stránka ukáže odhad od 6 příležitostí
    k = [r[0] for r in vis]
    cov_all = sum(1 for r in res if r[1] <= ktrue <= r[2]) / n if ktrue is not None else float('nan')
    cov_vis = (sum(1 for r in vis if r[1] <= ktrue <= r[2]) / len(vis)) if (vis and ktrue is not None) else float('nan')
    return dict(
        med=pct(k, .5), p10=pct(k, .1), p90=pct(k, .9),
        cov_vis=cov_vis, cov_all=cov_all,
        meanopp=sum(r[3] for r in res) / n,
        zero=sum(1 for r in res if r[3] == 0) / n,
        lt6=sum(1 for r in res if r[3] < 6) / n,
        medall=pct([r[0] for r in res], .5),
        width_med=pct([r[2] - r[1] + 1 for r in vis], .5) if vis else float('nan'),
    )


def main2():
    REPS = 2000
    Ns = [36, 64]
    KS = [2, 3, 4, 5, 6, 8, 10, 12, 16]
    tasks = []
    for N in Ns:
        for k in KS:
            tasks.append((N, 'fifo', k, 4, REPS, 1000003 * N + 1009 * k + 4))
    for h in (4, 8, 16):
        tasks.append((36, 'decay', h, 4, REPS, 777 + h))
    with Pool(14) as pool:
        results = {a[:4]: o for a, o in pool.imap_unordered(cell, tasks)}
    L = []
    w = L.append
    w("KALIBRACE v1 vs v2 (soupeř k=4, 2000 opakování, stejné partie pro v1 i v2; k^ z případů s >=6 příležitostmi)")
    w("v2: depthAll bez vyloučení druhé karty páru; P(úspěch | d>=k) = luck = clip(1/(D-1), 0.02, 0.9)")
    w("med (p10-p90) pokr = podíl, kdy k_true leží v <lo,hi>")
    w("")
    for N in Ns:
        for g in (1, 3):
            w("=== FIFO, N=%d, %d partie/í ===" % (N, g))
            w("k_true |        v1: med (p10-p90)  pokr |        v2: med (p10-p90)  pokr")
            for k in KS:
                o = results[(N, 'fifo', k, 4)]
                a = summarize(o[g], k)
                b = summarize(o[20 + g], k)
                w("%5d | %8.1f (%4.1f-%4.1f) %4.0f%% | %8.1f (%4.1f-%4.1f) %4.0f%%" % (
                    k, a['med'], a['p10'], a['p90'], 100 * a['cov_vis'], b['med'], b['p10'], b['p90'], 100 * b['cov_vis']))
            w("")
    for g in (1, 3):
        w("=== DECAY, N=36, %d partie/í ===" % g)
        w("   h |        v1: med (p10-p90) |        v2: med (p10-p90)")
        for h in (4, 8, 16):
            o = results[(36, 'decay', h, 4)]
            a = summarize(o[g], None)
            b = summarize(o[20 + g], None)
            w("%4d | %8.1f (%4.1f-%4.1f) | %8.1f (%4.1f-%4.1f)" % (h, a['med'], a['p10'], a['p90'], b['med'], b['p10'], b['p90']))
        w("")
    txt = chr(10).join(L)
    with open(os.path.join(RESULTS, "calibration_v2.txt"), "w", encoding="utf-8") as f:
        f.write(txt + chr(10))
    print(txt)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'v2':
        return main2()
    REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    REPS8 = int(sys.argv[2]) if len(sys.argv) > 2 else REPS
    Ns = [36, 64]
    KS = [2, 3, 4, 5, 6, 8, 10, 12, 16]
    HS = [4, 8, 16]
    tasks = []
    for N in Ns:
        for oppk in (4, 8):
            for k in KS:
                tasks.append((N, 'fifo', k, oppk, REPS if oppk == 4 else REPS8, 1000003 * N + 1009 * k + oppk))
    for h in HS:
        tasks.append((36, 'decay', h, 4, REPS, 777 + h))
        tasks.append((36, 'decay', h, 8, REPS8, 888 + h))
    with Pool(14) as pool:
        results = dict()
        for args, out in pool.imap_unordered(cell, tasks):
            results[args[:4]] = (args, out)
            print("hotovo", args[:4], file=sys.stderr, flush=True)

    L = []
    w = L.append
    w("KALIBRACE ODHADU PAMĚTI (věrný přepis logiky docs/index.html, estimate maxK=64, prahy 0,9/0,05, rozmezí 1/8)")
    w("Opakování na buňku: %d (soupeř 4), %d (soupeř 8); seed pevný; každé opakování = 3 nezávislé partie." % (REPS, REPS8))
    w("1 partie = příležitosti z první partie opakování; 3 partie = součet příležitostí ze tří partií.")
    w("Statistiky k^ jsou jen z případů s >= 6 příležitostmi (od tolika stránka odhad zobrazí).")
    w("Sloupce: med/p10/p90 = medián, 10. a 90. percentil k^; pokr = podíl případů, kdy k_true leží v <lo,hi> (z případů >=6 příl.);")
    w("pokr* = totéž ze všech případů (bez příležitostí lo=1,hi=64 -> pokryto vždy); prum = průměr příležitostí; 0 = podíl bez příležitosti; <6 = podíl s <6 příležitostmi; šířka = medián hi-lo+1.")
    w("")
    for oppk in (4, 8):
        for N in Ns:
            for games in (1, 3):
                w("=== FIFO člověk, N=%d, soupeř k=%d, odhad z %d partie/í ===" % (N, oppk, games))
                w("k_true |  med  p10  p90 | pokr  pokr* | prum  |   0    <6  | šířka")
                for k in KS:
                    args, out = results[(N, 'fifo', k, oppk)]
                    s = summarize(out[games], k)
                    w("%5d | %4.1f %4.1f %4.1f | %4.0f%% %4.0f%% | %5.1f | %4.1f%% %4.1f%% | %4.0f" % (
                        k, s['med'], s['p10'], s['p90'], 100 * s['cov_vis'], 100 * s['cov_all'], s['meanopp'],
                        100 * s['zero'], 100 * s['lt6'], s['width_med']))
                w("")
    for oppk in (4, 8):
        for games in (1, 3):
            w("=== DECAY člověk (zapomene s pravd. 1/h při každém otočení), N=36, soupeř k=%d, %d partie/í ===" % (oppk, games))
            w("   h |  med  p10  p90 | prum  |   0    <6")
            for h in HS:
                args, out = results[(36, 'decay', h, oppk)]
                s = summarize(out[games], None)
                w("%4d | %4.1f %4.1f %4.1f | %5.1f | %4.1f%% %4.1f%%" % (
                    h, s['med'], s['p10'], s['p90'], s['meanopp'], 100 * s['zero'], 100 * s['lt6']))
            w("")
    txt = "\n".join(L)
    with open(r"D:\servers\weby\aixp\_arena\claude\results\calibration.txt", "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
