"""Diagnostika: proc lazy vyhrava ve FIFO a prohrava v DECAY. Kopie game() z pexeso_sim.py + instrumentace."""
import os, random, sys
from collections import OrderedDict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pexeso_sim import F, D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = ['known', 'first', 'lucky', 'turns', 'sees', 'memsum', 'gifts', 'pairs']


def game(N, specs, R, v1=False, v2=False, v3=False):
    cards = [i // 2 for i in range(N)]
    R.shuffle(cards)
    on = set(range(N))
    mem = [OrderedDict(), OrderedDict()]
    rnd = R.random
    choice = R.choice
    kinds = [s[0] for s in specs]
    params = [s[1] for s in specs]
    qs = [1.0 / s[1] if s[0] == 'd' else 0.0 for s in specs]
    lazy = [s[2] for s in specs]
    st = [dict.fromkeys(KEYS, 0), dict.fromkeys(KEYS, 0)]
    flags = {'dec_done': False}
    cur_flips = []

    def see(pos, actor, decay=True):
        st[actor]['sees'] += 1
        cur_flips.append(pos)
        if v3:
            if flags['dec_done']:
                decay = False
            else:
                flags['dec_done'] = True
        for p in (0, 1):
            m = mem[p]
            if kinds[p] == 'f':
                m.pop(pos, None)
                m[pos] = cards[pos]
                while len(m) > params[p]:
                    m.popitem(last=False)
            else:
                if decay:
                    q = qs[p]
                    for x in [x for x in m if rnd() < q]:
                        del m[x]
                m.pop(pos, None)
                m[pos] = cards[pos]

    def take(a, b, p):
        on.discard(a); on.discard(b)
        for m in mem:
            m.pop(a, None); m.pop(b, None)
        st[p]['pairs'] += 1

    p = 0
    turns = 0
    limit = 20 * N
    prev = None  # (hrac, otocene pozice, snapshot protihracovy pameti pred jeho tahem)
    while on:
        turns += 1
        if turns > limit:
            break
        flags['dec_done'] = False
        cur_flips = []
        pre_other = set(mem[p ^ 1])
        gift_info = prev if (prev and prev[0] != p) else None
        m = mem[p]
        st[p]['turns'] += 1
        st[p]['memsum'] += len(m)
        seen = {}
        pair = None
        for pos, pic in m.items():
            if pic in seen:
                pair = (seen[pic], pos); break
            seen[pic] = pos
        cont = False
        if pair:
            x, y = pair
            if gift_info:
                fl, snap = gift_info[1], gift_info[2]
                if any((z in fl and z not in snap) for z in (x, y)):
                    st[p]['gifts'] += 1
            st[p]['known'] += 1
            see(x, p); see(y, p); take(x, y, p)
            cont = True
        else:
            unknown = [x for x in on if x not in m]
            if not unknown:
                unknown = list(on)
            a = choice(unknown)
            mate = next((pos for pos, pic in m.items() if pic == cards[a] and pos != a), None)
            see(a, p)
            if mate is not None:
                st[p]['first'] += 1
                see(mate, p); take(a, mate, p)
                cont = True
            else:
                rest = [x for x in unknown if x != a]
                b = None
                known_flip = False
                if lazy[p]:
                    known = [x for x in m if x != a]
                    if known:
                        b = choice(known)
                        known_flip = True
                if b is None:
                    b = choice(rest) if rest else choice([x for x in on if x != a])
                see(b, p, decay=not (v1 and known_flip))
                if cards[a] == cards[b] and not (v2 and not lazy[p]):
                    st[p]['lucky'] += 1
                    take(a, b, p)
                    cont = True
        prev = (p, cur_flips, pre_other)
        if not cont:
            p ^= 1
    return st


def run(N, sa, sb, n, seed, **kw):
    R = random.Random(seed)
    agg = [dict.fromkeys(KEYS, 0), dict.fromkeys(KEYS, 0)]
    w = d = 0
    for i in range(n):
        if i % 2 == 0:
            st = game(N, (sa, sb), R, **kw); a, b = st[0], st[1]
        else:
            st = game(N, (sb, sa), R, **kw); a, b = st[1], st[0]
        for k in KEYS:
            agg[0][k] += a[k]; agg[1][k] += b[k]
        w += a['pairs'] > b['pairs']; d += a['pairs'] == b['pairs']
    return agg, 100.0 * w / n, 100.0 * d / n


def fmt(title, la, lb, agg, w, d, n):
    L = ['%s   (A=%s vyhra %.1f %%, remiza %.1f %%)' % (title, la, w, d)]
    L.append('  %-12s %8s %8s' % ('metrika/hra', la, lb))
    rows = [('par known', 'known'), ('par first', 'first'), ('par lucky', 'lucky'), ('pary celkem', 'pairs'),
            ('tahy', 'turns'), ('otoceni', 'sees'), ('dary', 'gifts')]
    for lab, k in rows:
        L.append('  %-12s %8.2f %8.2f' % (lab, agg[0][k] / n, agg[1][k] / n))
    L.append('  %-12s %8.2f %8.2f' % ('pamet/tah', agg[0]['memsum'] / max(1, agg[0]['turns']),
                                      agg[1]['memsum'] / max(1, agg[1]['turns'])))
    return '\n'.join(L) + '\n'


def main():
    N, n, seed = 64, 4000, 20260101
    out = ['Diagnostika pexeso N=64, %d her/konfig, seed %d, strany stridany.\n' % (n, seed)]
    cfgs = [('FIFO k=8 lazy(A) vs honest(B)', F(8, True), F(8), 'lazy', 'honest', {}),
            ('DECAY h=8 lazy(A) vs honest(B)', D(8, True), D(8), 'lazy', 'honest', {}),
            ('DECAY h=32 lazy(A) vs honest(B)', D(32, True), D(32), 'lazy', 'honest', {}),
            ('DECAY h=200 lazy(A) vs honest(B)', D(200, True), D(200), 'lazy', 'honest', {}),
            ('DECAY h=8 honest(A) vs honest(B)', D(8), D(8), 'honA', 'honB', {}),
            ('FIFO k=8 honest(A) vs honest(B)', F(8), F(8), 'honA', 'honB', {}),
            ('V1 DECAY h=8 lazy-known bez zapominani', D(8, True), D(8), 'lazy', 'honest', {'v1': True}),
            ('V2 DECAY h=8 honest bez lucky', D(8, True), D(8), 'lazy', 'honest', {'v2': True}),
            ('V3 DECAY h=8 zapominani 1x za tah', D(8, True), D(8), 'lazy', 'honest', {'v3': True}),
            ]
    for title, sa, sb, la, lb, kw in cfgs:
        agg, w, d = run(N, sa, sb, n, seed, **kw)
        out.append(fmt(title, la, lb, agg, w, d, n))
    txt = '\n'.join(out)
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    with open(os.path.join(ROOT, 'results', 'diagnostic.txt'), 'w', encoding='utf-8') as f:
        f.write(txt)
    print(txt)


if __name__ == '__main__':
    main()
