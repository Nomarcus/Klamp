# KLAMP 1.0 – releasekandidat för iPhone

**Gren:** `klamp/release-1-0`
**Grund:** `4454e1a` på `klamp/iap-diagnostics`, alltså koden bakom TestFlight 1.0 (17). Där fungerade köpet på en riktig iPhone: 39 kr, hela sagan upplåst och kvar efter omstart.
**Skriven:** 9 december 2026, efter att testerna nedan gått igenom.

**Uppdaterad 10 december 2026:** bossfighterna från main (PR #9, `f242daa`) är inslagna i merge `0d67c0c`. Köpkoden (`ios/App/App/KlampStorePlugin.swift`) och köpspärren i `index.html` är oförändrade sedan bygge 17. Den enda konflikten var testkroken `window.__klamp`, som nu har både köpets och bossarnas exporter.

## Det här ska byggas

Codemagic-flödet **Klamp - App Store candidate** (`klamp-appstore`) på den här grenens sista commit.

- Det laddar upp till App Store Connect men skickar inget till granskning (`submit_to_testflight: false`, `submit_to_app_store: false`).
- Bygget syns i TestFlight för interna testare. Där testar du köp och omstart, och sedan kan **samma bygge** skickas till granskning.
- Använd **inte** "Klamp - Internal TestFlight" för releasen. Det exporterar med `testFlightInternalTestingOnly`, och ett sådant bygge går inte att skicka till App Store-granskning.
- Byggnumret blir `PROJECT_BUILD_NUMBER + 5`, alltså högre än 17.

Inget flöde startar av sig självt vid push till den här grenen.

## Allt från webbversionen är med

`main` (`c174403`) har samma innehåll som `cb48ee6`, och den commiten finns i grenens historik. Allt kom in via riktiga merges, inte cherry-pick:

| Merge i köpgrenen | Tog in från main |
|---|---|
| `d3b4054` | Mjödhallen med PERFEKT/BRA/MISS och festen som växer (`fd0e455`, PR 6) |
| `d39c3de` | Sex nya hjältar och Flotthoppet (`f1db1cc`), brygga i mål (`17cedeb`), SKÖLD-fixen i Irrblossmyren (`f01edfc`) |
| `0cabe8c` | Variation i marschen, språngmarsch och Flotthoppet i Midgard (`8d40781`, PR 7) |
| `51c3dc9` | Dokumentation av marschen (`ae1e022`) och Mardröm i alla nio minispel (`cb48ee6`, PR 8) |

Marcus iOS-ändringar finns också med: scenstödet (`843979d`, `89d862e`), App Store-flödet (`efbcf90`) och diagnosbygget (`4454e1a`).

## Bossfighter (PR #9)

- Varje kapitel har en boss med en egen trumtakt i två faser: Draugkungen, Lyktgubben, Näcken, Bergsjätten, Rimtursen, Bergakungen, Lindormen, Surt och Fenrir.
- Testat på main före merge: `boss_check.py` vann alla nio bossbanor med perfect-botten. Alla banor och alla nio minispel vann också med perfect, och `app_check.py` gick igenom.
- Testat på releasecommiten: `syntax_check.py` och `npm run build:ios` gick igenom, och `cap copy ios` gav en identisk kopia (`cmp`). Testknapparna och diagnosnyckeln saknas.
- Köptesterna nedan kördes på `3f1c4ce`, före bossarna. Bossarna rör inte köpkoden.

## Ändrat i releasegrenen

- **Diagnosen är av.** Rutan syns bara om `Info.plist` har `KlampIAPDiagnostics = YES`, och den nyckeln finns inte här.
  - Diagnosflödet är borttaget ur `codemagic.yaml`.
  - "Klamp - Internal TestFlight" och "Klamp - App Store candidate" stoppar bygget om nyckeln ändå dyker upp.
- **Köpkoden är densamma.** `tests/iap_diag.py` kör alla köputfall både med diagnosen av och på, och beteendet är identiskt.
- **Nytt test:** `tests/mem_soak.py` spelar banor, minispel och menyer i en lång session och mäter om minne, ljudnoder, DOM eller ljudtrådens last växer.

## Tester som gick igenom

Testerna kördes i Linux med Chromium och Playwright.

| Test | Resultat |
|---|---|
| `npm run build:ios`, `cap copy ios`, `cmp`, `syntax_check.py` (webb och app) | OK |
| `ios_build_check.py`: inga testknappar, ingen diagnosnyckel, gratisdel, köp, återställning, Mardröm | 29/29 |
| `iap_diag.py`: alla köputfall med diagnos av och på (avbrutet, kastat avbrott, overifierat, väntande, fel, landbyte USA → SWE, köp, omstart, återställning) | 26/26 |
| `iap_flow.py`: gratisdel och köpspärr | 40/40 |
| `iap_chapter.py` mot appen och mot webben: kapitel 1 gratis, köpkort efter Gravhögen, kapitel 2 efter köp | 3/3 och 3/3 |
| Alla nio minispel med perfect-botten, plus Mardröm i Örnflykten och Mjödhallen | 11/11 SEGER |
| `app_check.py`: offline, vibration, sparning via Preferences | OK |
| `mem_soak.py`: 32 min 8-bit, 15 min orkester, 15 min techno | Ingen läcka (se nedan) |

## Minne och lagg

- **Ingen läcka.** Minnet efter skräpsamling planar ut runt 4,8 MB. Ljudnoder, DOM-noder och lyssnare växer inte. Heap-snapshots vid samma punkt i varv 2, 3 och 4 skiljer bara 12 kB.
- **Orkesterstilen är tyngst för ljudtråden.** Den är 2–3 gånger tyngre än 8-bit och techno: median 18,6 % mot 6,6 % och 9,9 % i Flykten, med toppar upp mot 90 % på en server.
  - Kören och stråkarna använder många samtidiga sågtandsoscillatorer.
  - På en äldre iPhone räcker det för att ljudet ska hacka.
  - Ljudet är inte ändrat i den här kandidaten.

## Känd egenhet (finns även på webben, inte ändrad)

- **Trumduellen:** perfekt spel ger ibland ★☆☆, ibland ★★★. Stjärnorna verkar bero på hur rundorna faller ut, inte bara på träffsäkerheten. Spelkoden är densamma som i bygge 17 och på webben.

## Inte testat på riktig iPhone

- **Bygget:** själva Xcode-bygget av den här commiten. Koden är densamma som i bygge 17, som byggde.
- **Köpet:** riktigt köp, avbrott, omstart och Återställ köp i det nya bygget.
- **Lagg på äldre telefoner:** om orkesterstilen hackar, och om 8-bit håller längre.
