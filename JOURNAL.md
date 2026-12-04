# JOURNAL

Experiment: **Pexeso — o kolik karet si musíte pamatovat víc?** (4. 12. 2026)

## Před schválením

- Návrh č. 1 „Proč se mariášky nemíchají?“ — sonda (100 000 rozdání, náhodná legální hra) ukázala silný signál (forhont má barvu 6+ ve 20,8 % místo 7,2 %). Zadavatel odmítl: mariáš je „příliš vznešená hra, to by nás rozcupovali“. Poučení: nebrat hry s komunitou znalců.
- Návrh č. 2 pexeso — sonda `sim/probe.py` (64 karet, 4 000 partií na řádek, paměť = posledních *k* viděných karet):
  - paměť 5 vs. 4 → 78 % výher; 6 vs. 4 → 93 %
  - paměť 24 vs. dokonalá → vyrovnané
  - začínající při paměti 4 vyhraje jen 42 % (13 % remíz)
  - taktika „nic neprozradím“ (jako druhou otočit známou kartu) při paměti 8 → 69 %
- Schváleno ve 21:32. Konec práce nejpozději 22:32.

## Realizace

> Oprava časových značek: značky od 21:41 dál jsem psal odhadem a předbíhají hodiny. Podle systémových hodin: stránka od subagenta 21:37, simulátor doběhl 21:42, diagnostika 21:47, první kalibrace 21:52, odhad v2 a opakovaný test 21:55, chytřejší taktika 21:58. Pořadí zápisů odpovídá, minuty ne.

### 21:33 — plán a rozdělení práce
- Rozhodnutí: dva subagenti na menším modelu paralelně.
  - A: simulátor v Pythonu (`sim/pexeso_sim.py`), výstup `results/results.json` + `docs/data.js`.
  - B: hratelná stránka `docs/index.html`, grafy čte z `docs/data.js` podle předem daného schématu.
- Důvod: jediná závislost mezi nimi je datové schéma; to určuji předem, aby na sebe nemuseli čekat.
- Texty se závěry dopíšu sám, až budou čísla — agent B je nezná.

### 21:41 — stránka od subagenta B a její ověření
- Subagent B dodal `docs/index.html` (40 kB), ale v prohlížeči ji nespustil: Playwright blokuje `file://` a lokální HTTP server mu prostředí nepovolilo. Ověřil jen syntaxi.
- Ověřil jsem sám jinou cestou: HTML vkládám do prázdné stránky přes `page.setContent` (skript `_test/test.js` generuje `mk_test.py`). Server jsem nespouštěl — zákaz, na který narazil subagent, jsem neobcházel.
- Výsledek bez dat: partie na 16 karet dohrána naskriptovanými kliky (5 : 3, 24 kliků), panel „Vaše paměť“ se zobrazil s odhadem, žádná chyba v konzoli, grafy ukazují „Data se počítají“, žádný vodorovný přesah.
- Nevýhoda této cesty: nástroj vypisuje celý vložený skript zpět, takže každý běh je drahý. Rozhodnutí: už jen jeden závěrečný běh s daty a snímky obrazovky.

### 21:43 — výsledky simulátoru (subagent A), kontrola a změny závěrů
- Plný běh: 401 s, 16 procesů, 493 buněk, 4 000 her na buňku matice, 10 000 jinde, seed 20260101. Sanity testy prošly; 5 vs 4 = 76,8 % (sonda 78), 24 vs 64 = 45,6 % (sonda 45,5).
- Design hook označil štítek „Experiment AIXP“ nad nadpisem; odstraněn.
- **Závěr ze sondy, který neobstál:** „začínající je v nevýhodě“. Sonda ukázala 42 % výher prvního a já to četl jako nevýhodu, aniž jsem to srovnal s druhým hráčem. Plný běh: první 43,1 %, druhý 43,2 %, remízy 13,7 % (N=64, k=4). Sekci na stránce jsem přepsal na „Na tom, kdo začíná, nezáleží“ a chybu ve čtení sondy v ní přiznávám.
- **Potvrzeno:** jedna karta navíc (77 % / 68 % / 59 % pro 64 / 36 / 16 karet); nasycení na 24 z 64, 16 z 36, 8 z 16.
- **Upřesněno:** taktika „nic neprozradím“ funguje jen od paměti 4 karet a jen ve velké hře (64 karet až 69 %, 36 karet nejvýš 55 %, 16 karet nic). S pamětí 2 karty prohrává 12 : 80. Nahradí asi jednu kartu paměti, dvě ne.
- **Překvapení:** v modelu s postupným zapomínáním (DECAY) taktika prohrává (29–39 %). Podezření na chybu → kontrola `_test/check_decay.py`: pro h → ∞ se výsledek blíží FIFO (h=200: 50 %, h=1e9: 55 %, FIFO 64: 59 %). Chyba to tedy není, je to vlastnost modelu. Mechanismus neznám.
- Rozhodnutí: zadat třetímu subagentovi diagnostiku (`sim/diagnose.py`): odkud hráči berou páry, kolik dostávají „darů“ a tři kontrafaktuální varianty. Mezitím píšu texty do stránky.
- Zub v křivce (3 vs 2 = 92 %, 2 vs 1 = 85 %) jsem na stránce nechal bez vysvětlení; vysvětlení subagenta nebylo ničím podložené.

### 21:47 — diagnostika taktiky při zapomínání (subagent C) a závěrečný test stránky
- `sim/diagnose.py`, `results/diagnostic.txt` (N=64, 4 000 her na konfiguraci). Průměry na partii:
  - FIFO k=8: taktik bere 6,5 „známých“ párů (všechno dary od soupeře), poctivý 0. Šťastné shody poctivého 1,26.
  - DECAY h=8: taktik 6,3 známých párů, ale poctivý už 4,2 (z toho 2,4 dary) a 2,44 šťastných shod proti 0,35.
  - Kontrafaktuály (DECAY h=8): bez šťastných shod poctivého taktik vyhrává 67 %; zapomínání jednou za tah nic nemění (35 %); když taktikovo otočení známé karty nespouští zapomínání, je to pro něj ještě horší (26 %).
- Moje hypotéza „taktik platí za zapomínací kola navíc“ byla **špatně** (V1 a V3 ji vyvracejí).
- Výklad, který čísla podporují: ve FIFO mají oba hráči se stejným *k* totožnou paměť, takže taktik nikdy nenechá soupeři pár, který soupeř zná. Při nezávislém zapomínání se paměti liší a taktik dary rozdává taky; k tomu rozhodují šťastné shody druhé karty. Výhoda taktiky ve FIFO je tedy zčásti artefakt modelu „oba si pamatují totéž“. To je nejdůležitější omezení celého výsledku o taktice.
- Texty na stránce dopsány (perex, pět závěrů, metoda, omezení).
- Závěrečný test v prohlížeči s daty: partie 16 karet proti taktickému Slonovi dohrána (1 : 7), všech šest sekcí vykreslilo grafy, žádný placeholder, žádná chyba v konzoli, žádný vodorovný přesah na 1100 px ani 360 px (deska 8×8 má na mobilu 291 px, karta 32 px). Snímky v `_test/*.png` jsem prohlédl (desktop, mobil, tmavý režim).
- Dvě drobnosti ze snímků opraveny: osa sloupcového grafu zbytečně sahala do −20; skloňování „1 příležitostí“. Po opravě jen `node --check` (prošlo), prohlížeč jsem znovu nepouštěl.

### 21:49 — čím pokračovat ve zbylém čase
- Stránka slibuje odhad paměti čtenáře, ale nikdo neověřil, že odhad vrací správné číslo. Rozhodnutí: čtvrtý subagent přepíše logiku odhadu do Pythonu (`sim/calibrate.py`), posadí místo člověka modelového hráče se známou pamětí a změří vychýlení a rozptyl. Podle výsledku upravím text u odhadu, případně odhad opravím.
- Zavrženo: hledání lepší taktiky a vysvětlování zubu u k=1–2. Ověření toho, co stránka čtenáři tvrdí o něm samém, má přednost.

### 21:53 — kalibrace odhadu paměti (subagent D): odhad na stránce byl vychýlený
- `sim/calibrate.py`, `results/calibration.txt`: místo člověka modelový hráč se známou pamětí, 2 000 opakování na buňku.
- Výsledek původního odhadu (v1): u malých pamětí systematicky o 1 kartu níž (k=4 → medián 3). Na 36 kartách u velkých pamětí silné nadhodnocení (k=8 → 10–11, k=12 → 20–25). Uváděné rozmezí obsahovalo skutečnou hodnotu jen ve 3–56 % případů. Rozptyl z jedné partie široký (k=4 na 36 kartách: 2–8).
- Příčiny podle čtení kódu: (1) u páru, jehož obě karty už byly ukázány, se do hloubky nepočítala druhá karta páru, přestože v paměti místo zabírá → posun o 1; (2) šance trefit dvojici bez paměti byla pevně 5 %, jenže ke konci hry je mnohem vyšší (1 / počet zbylých karet) → šťastné shody v koncovce se počítaly jako důkaz velké paměti.
- Rozhodnutí: opravit obojí na stránce (odhad „v2“) a nechat téhož subagenta změřit v1 proti v2. Když v2 nepomůže, vrátím část se šancí zpět a jen zpřísním text.
- JS upraven (hloubka páru bez výjimky pro druhou kartu; ke každé příležitosti se ukládá šance náhodné shody). `node --check` prošlo.

### 21:57 — odhad v2 změřen, ponechán; závěrečný test zopakován
- `results/calibration_v2.txt` (stejné partie, v1 vedle v2): posun −1 u malých pamětí zmizel (64 karet, k 3–6: medián = skutečnost), pokrytí rozmezí u k ≤ 6 vzrostlo ze 7–56 % na 59–99 %. Nadhodnocení velkých pamětí na 36 kartách se jen zmírnilo (k=12: 20–25 → 18–19).
- Rozhodnutí: v2 nechat. Zbylé nadhodnocení přiznat přímo v panelu (u vysokého odhadu poznámka „berte jako X karet nebo víc“) a s čísly v oddílu omezení.
- Závěrečný test v prohlížeči zopakován na opravené stránce: partie 16 karet dohrána (6 : 2 proti taktickému Slonovi), 6 příležitostí, odhad „asi 6 karet, nejspíš 5 a více“, všechny grafy vykresleny, žádná chyba, žádný přesah. Cesta přes `setContent` je levnější, než jsem si myslel: příliš dlouhý výpis nástroj uloží do souboru a stačí přečíst první řádky.

### 21:58 — poslední krok: obstojí chytřejší taktika i při zapomínání?
- Nejzajímavější otevřená otázka experimentu. Zadáno pátému subagentovi (`sim/tactics2.py`): otáčet naposledy viděnou známou kartu místo náhodné, ke konci hry přejít na poctivou hru, taktizovat jen při malé šanci na šťastnou shodu. Limit 9 minut; když to nestihne, zůstane to v reportu jako návrh na další hodinu.

### 22:02 — chytřejší taktika (subagent E): při zapomínání obstojí, ale jen mírně
- `sim/tactics2.py`, `results/tactics2.txt`, 4 000 her na buňku, běh 42 s.
- N=64, DECAY, výhry / prohry varianty proti poctivému se stejnou pamětí:
  - původní taktika (náhodná známá karta): prohrává všude (30–38 % výher).
  - „naposledy viděná známá karta“: h=8 42 / 46, h=16 45 / 43, h=32 48 / 40.
  - totéž + posledních 16 karet poctivě: h=4 40 / 47, h=8 46 / 41, h=16 49 / 39, h=32 51 / 38.
- Nejistota rozdílu výher a proher je asi ±3 body (subagent uvedl ±1,5, to je jedna směrodatná chyba). Výsledek pro h=8 je tedy na hraně, pro h ≥ 16 zřetelný.
- Ve FIFO se nové varianty od původní taktiky neliší nad šum.
- Dopsáno jako odstavec do oddílu o slábnoucí paměti na stránce a jako bod 6 v reportu. Grafy k tomu na stránce nejsou; na další datovou sadu a test už nezbývá bezpečná rezerva.
- Po této textové úpravě stránky jen kontrola syntaxe a placeholderů, prohlížeč znovu nepouštím (JS se neměnil).

### 22:02 (podle hodin) — chytřejší taktika zopakována s 20 000 partiemi
- Důvod: rozdíl u výdrže 8 byl při 4 000 partiích na hraně šumu a šel na stránku jako tvrzení. Běh 192 s; původní výstup uložen jako `results/tactics2_4000.txt`, nový je `results/tactics2.txt`.
- N=64, „naposledy viděná + posledních 16 karet poctivě“: h=4 39,7 / 46,7; h=8 45,7 / 41,3; h=16 49,1 / 38,7; h=32 51,2 / 37,4. Rozdíl u h=8 (+4,4 bodu) je při nejistotě ±1,3 bodu skutečný.
- N=36: při h=8 žádný zisk (41,3 / 42,3), od h=16 +4 až +8 bodů. To jsem z prvního běhu nevěděl (subagent tam pustil jiné dvě varianty); doplněno na stránku i do reportu.
- Čísla na stránce a v reportu upravena podle většího běhu. Konec práce; nic není commitnuto ani zveřejněno.

### 21:36 — rešerše během čekání na subagenty (zápis je zařazen mimo časové pořadí)
- Zwick & Paterson, „The memory game“, Theoretical Computer Science 110 (1993), s. 169–196: optimální strategie pro **dokonalou** paměť. V návrhu jsem to uváděl z paměti; teď ověřeno.
- Kuběna (ÚTIA AV ČR, ~2010), „Pexeso (Concentration game) as an arbiter of bounded-rationality models“: dva dokonale racionální hráči s dokonalou pamětí hru téměř jistě nikdy nedohrají (oba donekonečna otáčejí známé karty). Chybující hráči dohrají vždy. Paměť omezené velikosti ani pravděpodobnosti výhry podle velikosti paměti článek neřeší.
- Hledání studie „výhra podle velikosti paměti“ nic přímého nenašlo. Závěr: omezená paměť + výhernost je volné pole, aspoň podle dvou dotazů (ne důkladná rešerše).
- Důsledek pro experiment: přidat do výkladu, že taktika „nic neprozradím“ má známou teoretickou hranici — dovedená do důsledku hru zabije. Simulace to má změřit (`tactic_both`).

## 5. 12. 2026 — popularizační stránka (mimo hodinu experimentu)

- Na pokyn `/popularizuj` vznikl nový `docs/index.html`; původní hratelná stránka je `docs/hra.html`. Podklady zkopírovány do `docs/podklady/`.
- Ukázka na nové stránce je vlastní přepis FIFO modelu do JavaScriptu (psal jsem ji sám, ne subagent). Kontrola v Node (`_test/check_demo.js`, 11 nastavení po 10 000 partiích) sedí s Pythonem v mezích šumu.
- Jediný větší rozdíl: 36 karet, 5 proti 4. Původní běh 68,1 %, JS 69,5 %. Přeměření na 60 000 partií: Python 69,16 %, JS 69,2 %. Stejně 16 karet: původně 58,9 %, přeměřeno Python 58,28 %, JS 58,22 %. Původní hodnoty byly tedy asi o bod vedle (kolem 2 směrodatných chyb), ne chyba simulátoru. Nová stránka uvádí 69 % a 58 % a rozdíl přiznává; `hra.html`, `REPORT.md` a `results/` nechávám s původními čísly.
