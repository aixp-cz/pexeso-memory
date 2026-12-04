"""Kontrola podezřelého výsledku: taktika v modelu DECAY prohrává. Je to chyba, nebo vlastnost modelu?"""
import random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'sim'))
from pexeso_sim import game, F, D

def duel(sa, sb, n=3000, N=64, seed=7):
    R = random.Random(seed); w = d = 0
    for i in range(n):
        if i % 2 == 0:
            a, b, _, _ = game(N, (sa, sb), R)
        else:
            b, a, _, _ = game(N, (sb, sa), R)
        w += a > b; d += a == b
    return round(100 * w / n, 1), round(100 * d / n, 1)

print('FIFO 64 lazy vs honest      ', duel(F(64, True), F(64)))
for h in (8, 32, 200, 1e9):
    print('DECAY h=%-6g lazy vs honest' % h, duel(D(h, True), D(h)))
