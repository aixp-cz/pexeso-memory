# REPORT — Pexeso: o kolik karet si musíte pamatovat víc?

Experiment s autonomním jednáním, 4. 12. 2026, 21:32–22:32.

## Co jsem si vybral a proč

Otázku, kolik v pexesu rozhoduje paměť a jestli se dá vyhrát i jinak než pamatováním. Dva počítačoví hráči se liší jen tím, kolik naposledy viděných karet si pamatují; měřil jsem, kdo vyhrává.

Důvody:
- Pexeso zná každý a závěr se dá říct jednou větou u stolu.
- Optimální hru s dokonalou pamětí matematici rozebrali (Zwick a Paterson 1993, Kuběna ~2010). Výhernost podle velikosti omezené paměti jsem ve dvou dotazech nenašel. Důkladná rešerše to nebyla.
- Sonda před návrhem ukázala silný signál.

První návrh (proč se mariášky nemíchají) zadavatel odmítl: mariáš má znalce, kteří by zjednodušený model rozebrali.

## Co vzniklo

| Soubor | Co to je |
|---|---|
| `docs/index.html` | Popularizační stránka s živou simulací (vznikla 5. 12. po experimentu) |
| `docs/hra.html` | Hratelné pexeso proti soupeři s nastavitelnou pamětí, odhad paměti čtenáře, pět závěrů s grafy, metoda a omezení |
| `docs/data.js` | Výsledky simulace pro grafy |
| `sim/pexeso_sim.py` | Simulátor: dva modely paměti, dvě strategie, 493 konfigurací |
| `sim/diagnose.py` | Rozbor, odkud hráči berou páry, a tři kontrafaktuální varianty |
| `sim/calibrate.py` | Kalibrace odhadu paměti ze stránky |
| `sim/tactics2.py` | Chytřejší varianty taktiky v obou modelech paměti |
| `sim/probe.py` | Původní sonda před schválením |
| `results/*.txt`, `results/results.json` | Tabulky všech měření |
| `_test/` | Skripty a snímky ze závěrečného testu stránky |
| `JOURNAL.md` | Rozhodnutí, důvody a změny směru |

## Co vyšlo

Hlavní model: hráč si přesně pamatuje posledních *k* různých karet, které kdokoli otočil. 10 000 partií na bod (matice 4 000), nejistota zhruba ±1 procentní bod.

1. **Jedna karta navíc.** Paměť 5 proti 4 vyhrává 77 % partií na 64 kartách, 68 % na 36 a 59 % na 16. Paměť 6 proti 4 vyhrává 93 %.
2. **Nasycení.** Od 24 karet z 64 už lepší paměť nepomáhá (16 z 36, 8 z 16). Pod touto hranicí je propad strmý: paměť 8 prohrává s dokonalou o 22 párů z 32.
3. **Na tom, kdo začíná, nezáleží.** První 43,1 %, druhý 43,2 %, remízy 13,7 % (64 karet, paměť 4).
4. **Taktika „nic neprozradím“** (jako druhou otočit už známou kartu) vyhrává při stejné paměti 8 karet 69 % partií na 64 kartách. Funguje až od paměti 4, na 36 kartách dá nejvýš 55 %, na 16 nic. Nahradí asi jednu kartu paměti, dvě ne.
5. **Při postupném zapomínání taktika prohrává** (34 % při střední výdrži 8 otočení). Závěr o jedné kartě navíc v tomto modelu drží (69 %).

Bod 5 je podle mě nejzajímavější a zároveň nejvíc omezuje bod 4. V hlavním modelu mají dva hráči se stejným *k* totožnou paměť, takže taktik soupeři nikdy nenechá pár, který soupeř zná. Když každý zapomíná něco jiného, taktik takové páry nechává (poctivý hráč jich bere 4,2 za partii místo 0) a rozhodují náhodné shody druhé karty (2,4 proti 0,35). Výhoda taktiky je tedy zčásti artefakt předpokladu „oba si pamatují totéž“.

6. **Chytřejší taktika obstojí i při zapomínání, ale jen mírně.** Otáčet naposledy viděnou známou kartu místo náhodné a posledních 16 karet dohrát poctivě: na 64 kartách 46 % výher proti 41 % (střední výdrž 8 otočení), 51 % proti 37 % (výdrž 32). Při výdrži 4 prohrává dál (40 % proti 47 %). První měření na 4 000 partiích bylo u výdrže 8 na hraně šumu, proto jsem ho zopakoval s 20 000 partiemi (nejistota rozdílu asi ±1,3 bodu); rozdíl +4,4 bodu se potvrdil. Na 36 kartách zisk při výdrži 8 mizí (41 % proti 42 %) a objevuje se až od výdrže 16 (+4 až +8 bodů).

## Co nefungovalo a co jsem pokazil

- **Špatně přečtená sonda.** V návrhu jsem tvrdil, že začínající je v nevýhodě, protože vyhrál jen 42 %. Nesrovnal jsem to s druhým hráčem, který vyhrává stejně. Plný běh to vyvrátil a stránka to přiznává.
- **Špatná hypotéza o mechanismu.** Myslel jsem, že taktik při zapomínání platí za otočení navíc, která spouštějí zapomínání. Dvě kontrafaktuální varianty to vyvrátily; skutečný důvod je výše.
- **Subagent nedokázal stránku spustit.** Playwright blokuje `file://` a lokální server mu prostředí nepovolilo. Zákaz jsem neobcházel; stránku jsem otestoval vložením HTML do prázdné stránky. Fungovalo to; celkem tři běhy, poslední po opravě odhadu paměti. Po závěrečných textových úpravách už jen kontrola syntaxe.
- **Odhad paměti na stránce byl v první verzi vychýlený.** Odhalila to až kalibrace, kterou jsem zařadil ve zbylém čase; podrobnosti níže.
- **Zub v křivce** (3 proti 2 vyhrává častěji než 2 proti 1) zůstal nevysvětlený.
- **Hra na 64 kartách v prohlížeči nebyla dohrána testem**, jen vykreslena na šířce 360 px. Dohrána byla dvakrát partie na 16 kartách.

## Kalibrace odhadu paměti

Stránka čtenáři slibuje odhad jeho paměti, tak jsem ověřil, že vrací správné číslo: místo člověka hrál modelový hráč se známou pamětí (2 000 opakování na buňku).

První verze odhadu byla vychýlená. U malých pamětí vracela o kartu méně (skutečné 4 → medián 3), na 36 kartách u velkých pamětí silně nadhodnocovala (skutečných 12 → 20 až 25) a uváděné rozmezí obsahovalo skutečnou hodnotu jen ve 3–56 % případů. Příčiny byly dvě: do hloubky se nepočítala druhá karta známého páru a šance trefit dvojici bez paměti byla pevně 5 %, i když v koncovce je mnohem vyšší.

Po opravě obojího (měřeno na stejných partiích):

| Deska, počet partií | Skutečná paměť | Medián odhadu, původní → opravený | Rozmezí obsahuje skutečnou hodnotu |
|---|---|---|---|
| 64 karet, 1 partie | 4 | 3 → 4 | 46 % → 88 % |
| 64 karet, 1 partie | 8 | 7 → 8 | 46 % → 72 % |
| 64 karet, 3 partie | 4 | 3 → 4 | 23 % → 94 % |
| 36 karet, 1 partie | 4 | 4 → 4 | 54 % → 74 % |
| 36 karet, 1 partie | 12 | 20 → 18 | 20 % → 27 % |

Nadhodnocení velkých pamětí na 36 kartách oprava jen zmírnila. Stránka proto u vysokých odhadů sama píše, že číslo nadsazuje, a v omezeních to uvádí i s čísly. Lidského hráče jsem nekalibroval; kalibrace říká jen to, že odhad sedí na hráče, kteří se chovají jako model.

Opravená stránka prošla znovu celým testem v prohlížeči (dohraná partie, grafy, 360 px, konzole bez chyb).

## Co výsledek neříká

- Lidská paměť není seznam posledních *k* karet. Čísla platí pro modelové hráče.
- Hráči nehrají optimálně: nepočítají zbývající karty a nemění taktiku podle stavu hry.
- Model, kde si oba pamatují totéž, taktiku nadhodnocuje. Skutečný přínos pro lidi bude nejspíš někde mezi oběma modely; kde přesně, z tohoto experimentu neplyne.

## Čemu bych se věnoval další hodinu

1. **Taktika pořádně.** Chytřejší varianta při zapomínání mírně vyhrává. Chtělo by to jemnější mřížku parametrů, variantu, která odhaduje, co si soupeř pamatuje, a graf na stránce; teď je tam výsledek jen odstavcem textu.
2. **Skutečná lidská data.** Stránka už sbírá příležitosti; stačilo by je anonymně sečíst a zjistit, jak vypadá lidská křivka zapomínání a který model jí sedí lépe.
3. **Tři a čtyři hráči.** U stolu se pexeso málokdy hraje ve dvou; dárek pro „toho, kdo hraje po vás“ pak znamená něco jiného.
4. **Zub u nejmenších pamětí** a obecně, proč je křivka jedné karty navíc nemonotónní.
