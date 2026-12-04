"""Sonda: pexeso 64 karet, hráči s omezenou pamětí (posledních k viděných karet)."""
import random
from collections import OrderedDict

R = random.Random(2)
PAIRS = 32

def game(ks, lazy=(False, False)):
    cards = [i // 2 for i in range(2 * PAIRS)]
    R.shuffle(cards)
    on = set(range(2 * PAIRS))
    mem = [OrderedDict(), OrderedDict()]  # pozice -> obrázek
    score = [0, 0]

    def see(pos):
        for p in (0, 1):
            m = mem[p]
            m.pop(pos, None)
            m[pos] = cards[pos]
            while len(m) > ks[p]:
                m.popitem(last=False)

    def take(a, b, p):
        on.discard(a); on.discard(b)
        for m in mem:
            m.pop(a, None); m.pop(b, None)
        score[p] += 1

    p = 0
    while on:
        m = mem[p]
        seen = {}
        pair = None
        for pos, pic in m.items():
            if pic in seen:
                pair = (seen[pic], pos); break
            seen[pic] = pos
        if pair:
            see(pair[0]); see(pair[1]); take(pair[0], pair[1], p)
            continue
        unknown = [x for x in on if x not in m]
        if not unknown:  # zná vše, ale žádný pár (nemůže nastat při sudém počtu), pojistka
            unknown = list(on)
        a = R.choice(unknown)
        mate = next((pos for pos, pic in m.items() if pic == cards[a] and pos != a), None)
        see(a)
        if mate is not None:
            see(mate); take(a, mate, p); continue
        rest = [x for x in unknown if x != a]
        if lazy[p] and m and len(m) > 1:
            # "nic neprozradím": jako druhou otočí kartu, kterou už zná
            known = [x for x in m if x != a]
            b = R.choice(known) if known else R.choice(rest)
        else:
            b = R.choice(rest) if rest else R.choice([x for x in on if x != a])
        see(b)
        if cards[a] == cards[b]:
            take(a, b, p); continue
        p ^= 1
    return score

def duel(ka, kb, n=4000, lazy=(False, False)):
    w = d = 0; diff = 0
    for i in range(n):
        if i % 2 == 0:
            s = game((ka, kb), lazy); a, b = s
        else:
            s = game((kb, ka), lazy[::-1]); b, a = s
        w += a > b; d += a == b; diff += a - b
    return 100 * w / n, 100 * d / n, diff / n

print('Paměť A vs. dokonalá paměť (64): výhra A %, remíza %, rozdíl párů')
for k in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32):
    print('  k=%2d  %5.1f %5.1f %+6.2f' % ((k,) + duel(k, 64)))
print('Paměť A vs. paměť 4:')
for k in (1, 2, 3, 5, 6, 8, 12, 16, 64):
    print('  k=%2d  %5.1f %5.1f %+6.2f' % ((k,) + duel(k, 4)))
print('Výhoda začínajícího (stejná paměť): výhra prvního %')
for k in (2, 4, 8, 64):
    w = sum(1 for _ in range(4000) if (lambda s: s[0] > s[1])(game((k, k)))) / 40
    t = sum(1 for _ in range(4000) if (lambda s: s[0] == s[1])(game((k, k)))) / 40
    print('  k=%2d  %5.1f (remíz %4.1f)' % (k, w, t))
print('Taktika "nic neprozradím" (A otáčí jako druhou známou kartu) vs. poctivý se stejnou pamětí:')
for k in (4, 8, 64):
    print('  k=%2d  %5.1f %5.1f %+6.2f' % ((k,) + duel(k, k, lazy=(True, False))))
