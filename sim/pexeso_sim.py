"""Simulator pexesa pro dva hráče s omezenou pamětí (FIFO / DECAY, honest / lazy, slip).

Použití:
  python sim/pexeso_sim.py --test
  python sim/pexeso_sim.py [--matrix-games 4000] [--other-games 10000] [--seed 20260101]
"""
import argparse
import json
import math
import os
import random
import sys
import time
from collections import OrderedDict
from datetime import datetime
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# spec hráče: (kind, param, lazy, slip); kind 'f' = FIFO(k), 'd' = DECAY(h)
def F(k, lazy=False):
    return ('f', k, lazy, 0.0)

def D(h, lazy=False, slip=0.0):
    return ('d', h, lazy, slip)

_NB = {}
def neighbors(N):
    if N not in _NB:
        s = int(round(math.sqrt(N)))
        nb = []
        for p in range(N):
            r, c = divmod(p, s)
            l = []
            if r > 0: l.append(p - s)
            if r < s - 1: l.append(p + s)
            if c > 0: l.append(p - 1)
            if c < s - 1: l.append(p + 1)
            nb.append(l)
        _NB[N] = nb
    return _NB[N]


def game(N, specs, R):
    """Vrací (skóre0, skóre1, tahy, zaseknuto)."""
    nb = neighbors(N)
    cards = [i // 2 for i in range(N)]
    R.shuffle(cards)
    on = set(range(N))
    mem = [OrderedDict(), OrderedDict()]
    score = [0, 0]
    rnd = R.random
    choice = R.choice
    kinds = [s[0] for s in specs]
    params = [s[1] for s in specs]
    qs = [1.0 / s[1] if s[0] == 'd' else 0.0 for s in specs]
    lazy = [s[2] for s in specs]
    slip = [s[3] for s in specs]

    def see(pos):
        for p in (0, 1):
            m = mem[p]
            if kinds[p] == 'f':
                m.pop(pos, None)
                m[pos] = cards[pos]
                while len(m) > params[p]:
                    m.popitem(last=False)
            else:
                q = qs[p]
                for x in [x for x in m if rnd() < q]:
                    del m[x]
                m.pop(pos, None)
                m[pos] = cards[pos]

    def take(a, b, p):
        on.discard(a); on.discard(b)
        for m in mem:
            m.pop(a, None); m.pop(b, None)
        score[p] += 1

    def grab_second(x, y, p):
        """x je už otočená, jdeme pro y z paměti. True = pár vzat."""
        if slip[p] > 0 and rnd() < slip[p]:
            cand = [z for z in nb[y] if z in on and z != x]
            if cand:
                y2 = choice(cand)
                see(y2)
                if cards[y2] == cards[x]:
                    take(x, y2, p)
                    return True
                return False
        see(y)
        take(x, y, p)
        return True

    p = 0
    turns = 0
    limit = 20 * N
    stalled = False
    while on:
        turns += 1
        if turns > limit:
            stalled = True
            break
        m = mem[p]
        seen = {}
        pair = None
        for pos, pic in m.items():
            if pic in seen:
                pair = (seen[pic], pos); break
            seen[pic] = pos
        if pair:
            x, y = pair
            see(x)
            if grab_second(x, y, p):
                continue
            p ^= 1
            continue
        unknown = [x for x in on if x not in m]
        if not unknown:
            unknown = list(on)
        a = choice(unknown)
        mate = next((pos for pos, pic in m.items() if pic == cards[a] and pos != a), None)
        see(a)
        if mate is not None:
            if grab_second(a, mate, p):
                continue
            p ^= 1
            continue
        rest = [x for x in unknown if x != a]
        b = None
        if lazy[p]:
            known = [x for x in m if x != a]
            if known:
                b = choice(known)
        if b is None:
            b = choice(rest) if rest else choice([x for x in on if x != a])
        see(b)
        if cards[a] == cards[b]:
            take(a, b, p)
            continue
        p ^= 1
    return score[0], score[1], turns, stalled


def run_cell(task):
    """task = (key, N, specA, specB, n, alternate, seed). Vrací (key, výsledky)."""
    key, N, sa, sb, n, alt, seed = task
    R = random.Random("%s|%s" % (seed, key))
    w = d = l = 0
    diff = 0
    st = 0
    tt = 0
    for i in range(n):
        if alt and i % 2 == 1:
            s1, s0, t, z = game(N, (sb, sa), R)
        else:
            s0, s1, t, z = game(N, (sa, sb), R)
        w += s0 > s1; d += s0 == s1; l += s0 < s1
        diff += s0 - s1; st += z; tt += t
    return key, dict(n=n, w=w, d=d, l=l, diff=diff, st=st, tt=tt)


def pct(x, n):
    return round(100.0 * x / n, 1)


def wdd(r):
    n = r['n']
    return dict(win=pct(r['w'], n), draw=pct(r['d'], n), diff=round(r['diff'] / n, 2))


def uniq(lst):
    return sorted(set(lst))


def build_tasks(gm, go, seed):
    T = []
    def add(key, N, sa, sb, n, alt=True):
        T.append((key, N, sa, sb, n, alt, seed))
    Ns = (16, 36, 64)
    # E1 matrix (horní trojúhelník včetně diagonály, zbytek se zrcadlí)
    ks = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 24, 32, 64]
    for i, a in enumerate(ks):
        for j, b in enumerate(ks):
            if j >= i:
                add(('matrix', i, j), 64, F(a), F(b), gm)
    # E2 saturation, E2b plus_one, E3 first, E4 tactic
    for N in Ns:
        for k in [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64]:
            if k <= N:
                add(('sat', N, k), N, F(k), F(N), go)
        for k in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 16, 24]:
            if k + 1 <= N:
                add(('plus', N, k), N, F(k + 1), F(k), go)
        for k in uniq([1, 2, 3, 4, 6, 8, 12, 16, N]):
            if k <= N:
                add(('first', N, k), N, F(k), F(k), go, False)
        for k in uniq([2, 3, 4, 6, 8, 12, 16, 24, N]):
            if k <= N:
                add(('tactic', N, k), N, F(k, True), F(k), go)
                add(('both_ll', N, k), N, F(k, True), F(k, True), go)
                add(('both_hh', N, k), N, F(k), F(k), go)
    for k in [3, 4, 6, 8, 12]:
        add(('tvm1', k), 64, F(k, True), F(k + 1), go)
        add(('tvm2', k), 64, F(k, True), F(k + 2), go)
    # E5 decay
    hs = [2, 3, 4, 5, 6, 8, 10, 12, 16, 24, 32, 64]
    for N in (36, 64):
        for i, a in enumerate(hs):
            for j, b in enumerate(hs):
                if j >= i:
                    add(('dmat', N, i, j), N, D(a), D(b), go)
        for h in [2, 3, 4, 5, 6, 8, 10, 12, 16]:
            add(('dplus', N, h), N, D(h + 1), D(h), go)
        for h in [8, 16]:
            add(('dslip', N, h), N, D(h, slip=0.1), D(h), go)
        for h in [3, 4, 6, 8, 12, 16, 32]:
            add(('dtac', N, h), N, D(h, True), D(h), go)
    # E6 length
    for k in [1, 2, 4, 8, 16, 32, 64]:
        add(('len', k), 64, F(k), F(k), go)
    return T


def assemble(res, gm, go, seed):
    g = lambda *k: res[k]
    ks = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 24, 32, 64]
    L = len(ks)
    win = [[0] * L for _ in range(L)]
    draw = [[0] * L for _ in range(L)]
    diff = [[0] * L for _ in range(L)]
    for i in range(L):
        for j in range(i, L):
            r = g('matrix', i, j)
            v = wdd(r)
            win[i][j] = v['win']; draw[i][j] = v['draw']; diff[i][j] = v['diff']
            if j != i:
                win[j][i] = round(100 - v['win'] - v['draw'], 1)
                draw[j][i] = v['draw']; diff[j][i] = round(-v['diff'], 2)
    out = {"meta": {"generated": datetime.now().isoformat(timespec='seconds'),
                    "games_matrix": gm, "games_other": go, "seed": seed},
           "matrix": {"ks": ks, "win": win, "draw": draw, "diff": diff}}
    Ns = (16, 36, 64)
    out["saturation"] = {}; out["plus_one"] = {}; out["first"] = {}
    out["tactic"] = {}; out["tactic_both"] = {}
    for N in Ns:
        n = str(N)
        out["saturation"][n] = [dict(k=k, **wdd(g('sat', N, k)))
                                for k in [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64] if k <= N]
        out["plus_one"][n] = [dict(k=k, **wdd(g('plus', N, k)))
                              for k in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 16, 24] if k + 1 <= N]
        fl = []
        for k in uniq([1, 2, 3, 4, 6, 8, 12, 16, N]):
            if k <= N:
                r = g('first', N, k)
                fl.append(dict(k=k, first=pct(r['w'], r['n']), draw=pct(r['d'], r['n']),
                               second=pct(r['l'], r['n'])))
        out["first"][n] = fl
        tl = []; bl = []
        for k in uniq([2, 3, 4, 6, 8, 12, 16, 24, N]):
            if k <= N:
                tl.append(dict(k=k, **wdd(g('tactic', N, k))))
                ll = g('both_ll', N, k); hh = g('both_hh', N, k)
                bl.append(dict(k=k, stalled=pct(ll['st'], ll['n']),
                               turns_lazy=round(ll['tt'] / ll['n'], 1),
                               turns_honest=round(hh['tt'] / hh['n'], 1)))
        out["tactic"][n] = tl
        out["tactic_both"][n] = bl
    out["tactic_vs_memory"] = [dict(k=k, vs_plus1=wdd(g('tvm1', k)), vs_plus2=wdd(g('tvm2', k)))
                               for k in [3, 4, 6, 8, 12]]
    hs = [2, 3, 4, 5, 6, 8, 10, 12, 16, 24, 32, 64]
    L = len(hs)
    out["decay_matrix"] = {}; out["decay_plus"] = {}; out["decay_tactic"] = {}
    for N in (36, 64):
        win = [[0] * L for _ in range(L)]
        draw = [[0] * L for _ in range(L)]
        diff = [[0] * L for _ in range(L)]
        for i in range(L):
            for j in range(i, L):
                v = wdd(g('dmat', N, i, j))
                win[i][j] = v['win']; draw[i][j] = v['draw']; diff[i][j] = v['diff']
                if j != i:
                    win[j][i] = round(100 - v['win'] - v['draw'], 1)
                    draw[j][i] = v['draw']; diff[j][i] = round(-v['diff'], 2)
        out["decay_matrix"][str(N)] = {"hs": hs, "win": win, "draw": draw, "diff": diff}
        out["decay_plus"][str(N)] = [dict(h=h, **wdd(g('dplus', N, h)))
                                     for h in [2, 3, 4, 5, 6, 8, 10, 12, 16]]
        out["decay_tactic"][str(N)] = [dict(h=h, **wdd(g('dtac', N, h)))
                                       for h in [3, 4, 6, 8, 12, 16, 32]]
    out["decay_slip"] = [dict(n=N, h=h, **wdd(g('dslip', N, h))) for N in (36, 64) for h in (8, 16)]
    out["length"] = [dict(k=k, turns=round(g('len', k)['tt'] / g('len', k)['n'], 1))
                     for k in [1, 2, 4, 8, 16, 32, 64]]
    return out


def table(title, header, rows):
    s = [title, '  ' + '  '.join('%8s' % h for h in header)]
    for r in rows:
        s.append('  ' + '  '.join('%8s' % (x if isinstance(x, str) else ('%g' % x)) for x in r))
    return '\n'.join(s) + '\n'


def summary(o):
    S = []
    m = o['matrix']
    S.append('Pexeso simulace  (generated %s, matrix %d her/bunka, ostatni %d)\n' % (
        o['meta']['generated'], o['meta']['games_matrix'], o['meta']['games_other']))
    S.append('E1 matrix N=64, FIFO honest: win%% radku A proti sloupci B')
    S.append('  k\\k ' + ' '.join('%5d' % k for k in m['ks']))
    for k, row in zip(m['ks'], m['win']):
        S.append('  %3d ' % k + ' '.join('%5.1f' % x for x in row))
    S.append('')
    for N in ('16', '36', '64'):
        S.append(table('E2 saturation N=%s: k vs dokonala pamet' % N, ['k', 'win', 'draw', 'diff'],
                       [[r['k'], r['win'], r['draw'], r['diff']] for r in o['saturation'][N]]))
    for N in ('16', '36', '64'):
        S.append(table('E2b plus_one N=%s: (k+1) vs k' % N, ['k', 'win', 'draw', 'diff'],
                       [[r['k'], r['win'], r['draw'], r['diff']] for r in o['plus_one'][N]]))
    for N in ('16', '36', '64'):
        S.append(table('E3 first N=%s (bez strid)' % N, ['k', 'first', 'draw', 'second'],
                       [[r['k'], r['first'], r['draw'], r['second']] for r in o['first'][N]]))
    for N in ('16', '36', '64'):
        S.append(table('E4 tactic N=%s: lazy vs honest, stejne k' % N, ['k', 'win', 'draw', 'diff'],
                       [[r['k'], r['win'], r['draw'], r['diff']] for r in o['tactic'][N]]))
    for N in ('16', '36', '64'):
        S.append(table('E4 tactic_both N=%s' % N, ['k', 'stalled%', 'turnsLL', 'turnsHH'],
                       [[r['k'], r['stalled'], r['turns_lazy'], r['turns_honest']] for r in o['tactic_both'][N]]))
    S.append(table('E4 tactic_vs_memory N=64: lazy(k) vs honest(k+1) / (k+2)',
                   ['k', 'win+1', 'draw+1', 'diff+1', 'win+2', 'draw+2', 'diff+2'],
                   [[r['k'], r['vs_plus1']['win'], r['vs_plus1']['draw'], r['vs_plus1']['diff'],
                     r['vs_plus2']['win'], r['vs_plus2']['draw'], r['vs_plus2']['diff']] for r in o['tactic_vs_memory']]))
    for N in ('36', '64'):
        dm = o['decay_matrix'][N]
        S.append('E5 decay_matrix N=%s: win%% radku h proti sloupci h' % N)
        S.append('  h\\h ' + ' '.join('%5d' % h for h in dm['hs']))
        for h, row in zip(dm['hs'], dm['win']):
            S.append('  %3d ' % h + ' '.join('%5.1f' % x for x in row))
        S.append('')
        S.append(table('E5 decay_plus N=%s: (h+1) vs h' % N, ['h', 'win', 'draw', 'diff'],
                       [[r['h'], r['win'], r['draw'], r['diff']] for r in o['decay_plus'][N]]))
        S.append(table('E5 decay_tactic N=%s: lazy vs honest' % N, ['h', 'win', 'draw', 'diff'],
                       [[r['h'], r['win'], r['draw'], r['diff']] for r in o['decay_tactic'][N]]))
    S.append(table('E5 decay_slip (win = hrac se slip 0.1 vs slip 0)', ['N', 'h', 'win', 'draw', 'diff'],
                   [[r['n'], r['h'], r['win'], r['draw'], r['diff']] for r in o['decay_slip']]))
    S.append(table('E6 length N=64: prumerny pocet tahu', ['k', 'turns'],
                   [[r['k'], r['turns']] for r in o['length']]))
    return '\n'.join(S)


def run_tasks(tasks, procs=None):
    res = {}
    with Pool(procs or os.cpu_count()) as pool:
        for key, r in pool.imap_unordered(run_cell, tasks, chunksize=1):
            res[key] = r
    return res


def selftest():
    ok = True
    R = random.Random(1)
    specs = [(F(4), F(64)), (F(3, True), F(3, True)), (D(8), D(8, slip=0.1)),
             (D(3, True), D(5)), (F(1), F(1))]
    for N in (16, 36, 64):
        for sp in specs:
            for _ in range(300):
                a, b, t, z = game(N, sp, R)
                if not z and a + b != N // 2:
                    print('FAIL pairs', N, sp, a, b); ok = False
    print('test 1: soucet paru == N/2 ve vsech hrach: %s' % ('OK' if ok else 'FAIL'))
    tasks = [(('t', 'kk'), 64, F(6), F(6), 6000, True, 7),
             (('t', 'dd'), 36, D(8), D(8), 4000, True, 7),
             (('t', '54'), 64, F(5), F(4), 4000, True, 7),
             (('t', '2464'), 64, F(24), F(64), 4000, True, 7)]
    r = dict(run_tasks(tasks))
    kk = r[('t', 'kk')]; w = pct(kk['w'], kk['n']); l = pct(kk['l'], kk['n'])
    t2 = abs(w - l) < 3.0
    print('test 2: k=6 vs k=6 se stridanim: win A %.1f, win B %.1f -> %s' % (w, l, 'OK' if t2 else 'FAIL'))
    dd = r[('t', 'dd')]; w = pct(dd['w'], dd['n']); l = pct(dd['l'], dd['n'])
    t2b = abs(w - l) < 3.5
    print('test 2b: DECAY h=8 vs h=8: %.1f / %.1f -> %s' % (w, l, 'OK' if t2b else 'FAIL'))
    w54 = pct(r[('t', '54')]['w'], 4000)
    t3 = 73 <= w54 <= 83
    print('test 3: FIFO 5 vs 4 (N=64) win %.1f (cil ~78) -> %s' % (w54, 'OK' if t3 else 'FAIL'))
    w24 = pct(r[('t', '2464')]['w'], 4000)
    t4 = 40 <= w24 <= 50
    print('test 4: FIFO 24 vs 64 (N=64) win %.1f (cil ~45) -> %s' % (w24, 'OK' if t4 else 'FAIL'))
    allok = ok and t2 and t2b and t3 and t4
    print('VYSLEDEK:', 'OK' if allok else 'FAIL')
    return allok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--test', action='store_true')
    ap.add_argument('--matrix-games', type=int, default=4000)
    ap.add_argument('--other-games', type=int, default=10000)
    ap.add_argument('--seed', type=int, default=20260101)
    a = ap.parse_args()
    if a.test:
        sys.exit(0 if selftest() else 1)
    t0 = time.time()
    tasks = build_tasks(a.matrix_games, a.other_games, a.seed)
    tasks.sort(key=lambda t: -t[4])
    print('cells: %d' % len(tasks), flush=True)
    res = run_tasks(tasks)
    out = assemble(res, a.matrix_games, a.other_games, a.seed)
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    js = json.dumps(out, ensure_ascii=False)
    with open(os.path.join(ROOT, 'results', 'results.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(ROOT, 'docs', 'data.js'), 'w', encoding='utf-8') as f:
        f.write('window.PEXESO_DATA = ' + js + ';\n')
    with open(os.path.join(ROOT, 'results', 'summary.txt'), 'w', encoding='utf-8') as f:
        f.write(summary(out))
    print('hotovo za %.0f s' % (time.time() - t0))


if __name__ == '__main__':
    main()
