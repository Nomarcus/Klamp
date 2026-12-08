# KLAMP – grenen är redo för iPhone-bygge

**Gren:** `claude/klamp-fullgame-iap`
**Skriven:** 8 december 2026, efter att alla tester nedan gått igenom.

Den här filen ligger i grenens sista commit. Allt i commitarna före den är testat enligt listan nedan.

## Det här ska köras

Codemagic-flödet **Klamp - Purchase check (simulator build, no upload)** (`klamp-iap-check`).

Det här är inte gjort, med flit:

- Codemagic är inte startat.
- Inget är mergat till `klamp/internal-testflight`.
- Inget är uppladdat till TestFlight eller App Store.

## Marcus ändringar för iOS 27 är med

Commitarna `843979d` (scenstöd i `AppDelegate.swift`) och `89d862e` (scenmanifestet i `Info.plist`) ligger kvar oförändrade. Allt nytt är sammanslaget ovanpå dem.

## Byggfelet är åtgärdat (SwiftPM)

- **Låst version:** `@capacitor/core`, `@capacitor/ios` och `@capacitor/cli` är låsta till exakt **8.3.7** i `package.json` och `package-lock.json`. Taggen 8.3.8, som Xcode letade efter, finns inte i `capacitor-swift-pm`.
- **Package.swift:** `ios/App/CapApp-SPM/Package.swift` pekar på `capacitor-swift-pm` med `exact: "8.3.7"`.
- **Plugins:** Haptics och Preferences 8.0.1 kräver `from: "8.0.0"` och passar ihop med 8.3.7.
- **Inga gamla versioner kvar:** ingen `Package.resolved` är incheckad, ingen fil i grenen nämner 8.3.8, och `npx cap sync ios` ändrar ingen incheckad fil.

## Köp och gratisdel

- **Gratis:** Midgard, alltså kapitel 1 med nod 0–5: Skogsstigen, Vättebron, Jarlens gästabud, Gårdsräden, **Flottfärden** och Gravhögen. Det betyder två gratis minispel: Mjödhallen och Flotthoppet.
- **Betalt:** de övriga 32 av 38 noderna kräver helspelet `com.nomarcus.klamp.fullgame`.
- **Mardröm (☠)** följer den svåra varianten II och kräver alltså köpet. Utan köp finns ingen knapp, och variant n går inte att starta.
- **Testbutiken:** avbrutet, väntande och godkänt köp fungerar, liksom "Återställ köp".
- **Inga testknappar:** "Öppna alla banor" och "Testguld +500" finns inte i appen. `scripts/stage_ios.py` tar bort dem, och bygget avbryts om något blir kvar.
- **Gammal sparfil:** en sparfil med `allOpen=true` låser inte upp betalda banor. Framsteg, stjärnor, guld och köp finns kvar.

## Nytt i grenen sedan förra bygget

- **Flotthoppet är gratis:** Flottfärden ligger nu i Midgard (nod 4), före Gravhögen.
- **Variation i marschen:**
  - Varannan marsch i rad smyckar hövdingen ut med KLING på "och", och du härmar honom.
  - **Språngmarsch** är frivillig. Lägg KLING på alla tre "och" i MARSCH, så springer truppen 1,7 gånger så långt och får bonus.
- **Mardröm (☠)** är en supersvår nivå i alla nio minispel, och den låses upp när man vunnit II:
  - snävare tajming, högre tempo och de svåraste mönstren från start
  - dolda svar och få hjärtan, där varje miss kostar ett
- **Buggfix:** Örnflykten kunde krascha i ritningen när ett tryck tidsstämplades en aning framåt.

## Tester som gick igenom

Testerna kördes i Linux med Chromium och Playwright, på grenens kod och på samma spelkod i webbgrenen.

| Test | Resultat |
|---|---|
| `npm test`, `build:ios`, `cap sync ios`, `cmp`, testknappar och StoreKit-JSON (stegen i Purchase check utom `xcodebuild`) | OK |
| `ios_build_check.py`: appens paketerade sida med gratisdel, allOpen, köp, återställning, Mardröm och inga testknappar | 28/28 |
| `iap_flow.py`: köpflöden i webb- och appläge | 40/40 |
| `iap_chapter.py` mot appbygget med `allOpen=true`: Midgard (sex noder) utan köp, köpkortet efter Gravhögen och kapitel 2 efter köp | 3/3 |
| `iap_chapter.py` mot webben | 3/3 |
| `app_check.py`: inga nätanrop, typsnitt, vibration och sparning via Preferences | OK |
| `syntax_check.py`, `saga_flow.py`, `free_saga.py` | OK |
| Alla 20 banor med perfect-botten | 20/20 SEGER ★★★ |
| Språngmarsch-botten på bana 0, 2, 6, 10, 16 och 19 | 6/6 vunna |
| Slarvig bot på bana 2, 8 och 12 | vunna, ★★☆ |
| Alla 9 minispel på normal, svår och Mardröm med perfect-botten | 27/27 SEGER ★★★ |
| Slarvig bot på Mardröm (8 minispel) | förlorar alla, som det ska vara |
| Endless i alla 9 minispel utan tryck | 9/9 tar slut |

Banorna och minispelen kördes på webbgrenens kod (`cb48ee6`). Det är samma spelkod som här; köpgrenen lägger bara till köpspärren och appbitarna, och dem täcker köptesterna ovan.

## Inte testat på riktig iPhone

- **Bygget:** själva Xcode-bygget och SwiftPM-upplösningen. Det finns ingen Mac här, och det är just det som Purchase check gör.
- **Riktiga köp:** StoreKit, varken i sandbox eller med `KlampStore.storekit` i simulatorn. Testerna ovan kör mot en låtsasbutik (`tests/iap_mock.js`).
- **iOS 27-starten:** Marcus scenändringar är inte körda här, eftersom de bara syns i en riktig iOS-app.
- **Spelkänslan på telefonen:**
  - Mardröm med touch: om de snäva fönstren känns rättvisa med telefonens ljudfördröjning (kalibreringen räknas med)
  - styrningen i Flotthoppet
  - vibration och ljudfördröjning
- **Sparningen:** att sparfilen återställs från Preferences i en riktig WKWebView efter att appen rensats eller startats om.
- **Prestanda:** hur spelet flyter och hur varm telefonen blir på äldre iPhones.
