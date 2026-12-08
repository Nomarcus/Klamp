# KLAMP – grenen är redo för iPhone-bygge

**Gren:** `claude/klamp-fullgame-iap`
**Skriven:** natten mot 8 december 2026, efter att alla tester nedan gått igenom.

Den här filen ligger i grenens sista commit. Allt i commitarna före den är testat enligt listan nedan.

## Det här ska köras

Codemagic-flödet **Klamp - Purchase check (simulator build, no upload)** (`klamp-iap-check`).

Det här är inte gjort, med flit:

- Codemagic är inte startat.
- Inget är mergat till `main` eller `klamp/internal-testflight`.
- Inget är uppladdat till TestFlight eller App Store.

## Byggfelet är åtgärdat (SwiftPM)

- **Låst version:** `@capacitor/core`, `@capacitor/ios` och `@capacitor/cli` är låsta till exakt **8.3.7** i `package.json` och `package-lock.json`. Taggen 8.3.8, som Xcode letade efter, finns inte i `capacitor-swift-pm`.
- **Package.swift:** `ios/App/CapApp-SPM/Package.swift` pekar på `capacitor-swift-pm` med `exact: "8.3.7"`.
- **Taggen 8.3.7 är kontrollerad:**
  - den har produkterna Capacitor och Cordova
  - båda xcframework-zipparna går att ladda ner
  - deras sha256 stämmer med checksummorna i taggens `Package.swift`
- **Plugins:** Haptics och Preferences 8.0.1 kräver `from: "8.0.0"` och passar ihop med 8.3.7.
- **Inga gamla versioner kvar:**
  - ingen `Package.resolved` är incheckad
  - ingen fil i grenen nämner 8.3.8
  - `npx cap sync ios` ändrar ingen incheckad fil

## Köp och gratisdel

- **Gratis:** Midgard, alltså kapitel 1 med nod 0–4: Skogen, Bron, Jarlens fest, Gården och Grottan.
- **Betalt:** de övriga 33 av 38 noderna kräver helspelet `com.nomarcus.klamp.fullgame`.
- **Testbutiken:** avbrutet, väntande och godkänt köp fungerar, liksom "Återställ köp".
- **Inga testknappar:** "Öppna alla banor" och "Testguld +500" finns inte i appen. `scripts/stage_ios.py` tar bort dem, och bygget avbryts om något blir kvar.
- **Gammal sparfil:** en sparfil med `allOpen=true` låser inte upp betalda banor. Framsteg, stjärnor, guld och köp finns kvar.

## Nytt i grenen sedan förra bygget

- **Sex nya hjältar**, 13 totalt: plundraren, sköldmön, skalden, Ulf, smeden och valkyrian. Var och en har en egen förmåga och låses upp av en nod i sagan.
- **Flotthoppet**, ett nytt styrspel utan trummor:
  - Gubben syns bakifrån och hoppar själv i takt.
  - Man drar i sidled för att landa på flottarna.
  - Spelet har två noder i sagan, i kapitel 2 och 6 (båda betalda), och ett endless-läge.
- **Buggfix:** Irrblossmyren (kapitel 2) gick inte att vinna. Två irrbloss i otakt höll truppen i SKÖLD för alltid, och felet finns även i webbversionen på `main`. Efter två anfallscykler i rad hämtar fienderna nu andan en cykel.

## Tester som gick igenom

Testerna kördes på grenens slutliga kod i Linux med Chromium och Playwright.

| Test | Resultat |
|---|---|
| Ren `npm ci` och alla steg i Purchase check utom `xcodebuild` | OK |
| `ios_build_check.py`: appens paketerade sida med gratisdel, allOpen, köp, återställning och inga testknappar | 24/24 |
| `iap_flow.py`: köpflöden i webb- och appläge | 39/39 |
| `iap_chapter.py` mot appbygget med `allOpen=true`: kapitel 1 utan köp, köpkortet och kapitel 2 efter köp | 3/3 |
| `iap_chapter.py` mot webben | 3/3 |
| `app_check.py`: inga nätanrop, typsnitt, vibration och sparning via Preferences | OK |
| `syntax_check.py`, `saga_flow.py`, `free_saga.py` | OK |
| Alla 20 banor med perfect-botten | 20/20 SEGER ★★★ |
| Alla 9 minispel, normal och svår, med perfect-botten* | 18/18 vunna |
| Endless i alla 9 minispel utan tryck* | 9/9 tar slut |
| Flotthoppet på slutkoden: perfect på normal och svår | vunna, 97/97 och 141/141 landningar |
| Flotthoppet på slutkoden: slarvig bot på normal | vunnen ★★☆ |
| Flotthoppet på slutkoden: endless utan styrning | tar slut |

\* Minispelen kördes på koden från strax före de två sista ändringarna: Flotthoppets mål och layout, och fiendernas andningspaus. Minispelen använder inte fiendernas anfallsregel, och Flotthoppet kördes om på den slutliga koden.

## Inte testat på riktig iPhone

- **Bygget:** själva Xcode-bygget och SwiftPM-upplösningen. Det finns ingen Mac här, och det är just det som Purchase check gör.
- **Riktiga köp:** StoreKit, varken i sandbox eller med `KlampStore.storekit` i simulatorn. Testerna ovan kör mot en låtsasbutik (`tests/iap_mock.js`).
- **Spelkänslan på telefonen:**
  - hur touchstyrningen i Flotthoppet känns, hur snabbt den svarar och att sidan inte scrollar
  - vibration och ljudfördröjning
- **Sparningen:** att sparfilen återställs från Preferences i en riktig WKWebView efter att appen rensats eller startats om.
- **Prestanda:** hur spelet flyter och hur varm telefonen blir på äldre iPhones.
