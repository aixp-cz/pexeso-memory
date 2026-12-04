"""Chytrejsi druhe karty (recent / endgame / luck) proti honest, FIFO a DECAY. python sim/tactics2.py [n] """
import os, sys, random, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pexeso_sim import neighbors, OrderedDict, ROOT

H = ('honest',)
def spec(kind, par, t):
    return (kind, par, t, 0.0)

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
    tac = [s[2] for s in specs]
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
        t = tac[p]
        use = False
        if t[0] == 'lazy' or t[0] == 'recent':
            use = True
        elif t[0] == 'endgame':
            use = len(on) > t[1]
        elif t[0] == 'luck':
            use = bool(rest) and 1.0 / len(rest) < t[1]
        if use:
            if t[0] == 'lazy':
                known = [x for x in m if x != a]
                if known:
                    b = choice(known)
            else:
                for x in reversed(m):
                    if x != a:
                        b = x
                        break
        if b is None:
            b = choice(rest) if rest else choice([x for x in on if x != a])
        see(b)
        if cards[a] == cards[b]:
            take(a, b, p)
            continue
        p ^= 1
    return score[0], score[1], turns, stalled



VARS = [('lazy', ('lazy',)), ('recent', ('recent',)),
        ('end8', ('endgame', 8)), ('end16', ('endgame', 16)), ('end24', ('endgame', 24)),
        ('luck.05', ('luck', 0.05)), ('luck.10', ('luck', 0.1))]
MEMS = [('d', 4), ('d', 8), ('d', 16), ('d', 32), ('f', 4), ('f', 8), ('f', 16)]

def cell(task):
    key, N, kind, par, t, n, seed = task
    R = random.Random("%s|%s" % (seed, key))
    sa, sb = spec(kind, par, t), spec(kind, par, H)
    w = d = l = diff = 0
    for i in range(n):
        if i % 2: s1, s0, _, _ = game(N, (sb, sa), R)
        else: s0, s1, _, _ = game(N, (sa, sb), R)
        w += s0 > s1; d += s0 == s1; l += s0 < s1; diff += s0 - s1
    return key, (100.0*w/n, 100.0*d/n, 100.0*l/n, diff/n)

def run(tasks):
    with Pool() as p:
        return dict(p.imap_unordered(cell, tasks, chunksize=1))

def tasks_for(N, names, n, seed):
    return [((N, nm, k, par), N, k, par, t, n, seed) for nm, t in VARS if nm in names for k, par in MEMS]

def fmt(res, N, names):
    s = ['N=%d: varianta (stejna pamet) vs honest; W=vyhry %%, D=remizy %%, L=prohry %%, diff=prum. rozdil paru (varianta-honest), W-L' % N,
         '%-9s' % 'varianta' + ''.join('%-27s' % ('%s%d' % ('DECAY h=' if k == 'd' else 'FIFO k=', par)) for k, par in MEMS)]
    for nm in names:
        row = '%-9s' % nm
        for k, par in MEMS:
            w, d, l, df = res[(N, nm, k, par)]
            row += '%-27s' % ('%4.1f/%4.1f/%4.1f %+5.2f %+5.1f' % (w, d, l, df, w - l))
        s.append(row)
    return chr(10).join(s) + chr(10)

if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    seed = 20260102
    t0 = time.time()
    names = [v[0] for v in VARS]
    res = run(tasks_for(64, names, n, seed))
    out = ['tactics2: %d her/bunka, strany se stridaji, seed %d. bunka: W/D/L diff W-L' % (n, seed), fmt(res, 64, names)]
    print(out[1], flush=True)
    # nejlepsi dve podle souctu W-L v DECAY
    sc = {nm: sum(res[(64, nm, 'd', h)][0] - res[(64, nm, 'd', h)][2] for h in (4, 8, 16, 32)) for nm in names}
    best = sorted(names, key=lambda x: -sc[x])[:2]
    out.append('Nejlepsi dve (podle souctu W-L v DECAY, N=64): %s' % best)
    if time.time() - t0 < 300:
        r2 = run(tasks_for(36, best, n, seed))
        out.append(fmt(r2, 36, best))
        print(out[-1])
    else:
        out.append('N=36 nestihnuto')
    out.append('cas %.0f s' % (time.time() - t0))
    open(os.path.join(ROOT, 'results', 'tactics2.txt'), 'w', encoding='utf-8').write(chr(10).join(out))
    print(out[-2], out[-1])
