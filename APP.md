# KLAMP som app (iOS / App Store)

Spelet är förberett för att packas som app med **Capacitor**. Lägg spelet **inuti** appen: peka inte på webbadressen. Apple nekar ofta appar som bara visar en hemsida, medan ett spel som ligger i appen och fungerar offline brukar gå igenom.

## Det som redan är fixat i `index.html`

| Vad | Hur |
|---|---|
| Fungerar offline | Typsnittet ligger inbäddat i filen. Spelet gör inga egna nätverksanrop. Bara köpet går via App Store, och gratisdelen fungerar utan nät. |
| Ljud även när iPhonen står på ljudlöst | `navigator.audioSession.type = 'playback'` sätts innan ljudet startar |
| Vibration på iPhone | Om pluginet `Haptics` finns används det, annars `navigator.vibrate` |
| Sparning som inte försvinner | Sparningen speglas till pluginet `Preferences` och läses tillbaka om iOS har rensat webbvyns lagring |
| Notch och hemindikator | `viewport-fit=cover` och `env(safe-area-inset-*)` |
| Paus i bakgrunden | Spelet pausar när appen inte syns |

Spelet hittar plugins via `window.Capacitor`, så det behövs ingen JavaScript-bundler. I en vanlig webbläsare händer ingenting extra.

## Bygga appen

```bash
mkdir klamp-app && cd klamp-app
npm init -y
npm i @capacitor/core @capacitor/cli @capacitor/ios @capacitor/haptics @capacitor/preferences
mkdir www && cp ../Klamp/index.html www/index.html
npx cap init "KLAMP" se.<ditt-namn>.klamp --web-dir www
npx cap add ios
npx cap sync ios
npx cap open ios
```

Kör `cp` och `npx cap sync ios` igen varje gång spelet har uppdaterats.

## I Xcode

- **Orientering:** endast stående (Portrait).
- **Enheter:** iPhone. Lägg till iPad om du vill, och ta i så fall skärmdumpar för iPad också.
- **Statusraden:** dölj den gärna så att spelet fyller hela skärmen.
- **Ljud, extra säkerhet:** sätt `AVAudioSession` till kategorin `.playback` i `AppDelegate`, så att ljudet hörs i ljudlöst läge även på äldre iOS.
- **Ikon:** 1024×1024 i pixelstil. Bakgrundsfärgen `#120c1c` matchar spelet, också för startskärmen.

## App Store Connect

- **Integritetspolicy:** https://nomarcus.github.io/Klamp/privacy.html
- **Dataskydd:** "Data Not Collected". Spelet samlar inte in något, och sparningen ligger bara på telefonen.
- **Kategori:** Games → Music, eller Arcade.
- **Skärmdumpar:** ta dem från telefonen eller simulatorn i stående läge. Kör `python3 tests/countin_shots.py` för exempel på bilder.

## Testa före inskick

1. Starta appen i flygplansläge. Allt ska fungera, även typsnittet.
2. Slå på ljudlöst-knappen. Musiken ska fortfarande höras.
3. Tryck på trummorna. Det ska vibrera lätt (Inställningar → Vibration).
4. Spela en bana, stäng appen helt och öppna den igen. Guld och framsteg ska finnas kvar.

## Första interna TestFlight-bygget
iOS-projektet finns i `ios/App/App.xcodeproj` med Bundle ID `com.nomarcus.klamp`.
Använd en Mac med Xcode för att köra och signera. För lokal uppdatering: `npm ci`, `npm run build:ios`, `npx cap sync ios`, `npx cap open ios`.
I Codemagic: välj arbetsflödet **Klamp - Internal TestFlight** på releasegrenen. Apple-integrationen behöver rätt team och en distributionsprofil för Klamp. Arbetsflödet laddar upp en intern testbuild, utan att skicka till beta- eller App Store-granskning. Lägg till den behandlade builden i **Klamp Internal** om den inte tilldelas automatiskt.

## Köp i appen: hela sagan

Spelet är gratis att ladda ner. Övningen och **kapitel 1, Midgard** (`SAGA` med `ch:0`) är gratis. Kapitlet har fyra banor och minispelet Jarlens gästabud. Resten av sagan låses upp med **ett enda engångsköp**:

| | |
|---|---|
| Produkt-ID | `com.nomarcus.klamp.fullgame` |
| Typ | Non-Consumable (permanent) |
| Pris | 39 kr i Sverige. Spelet visar alltid Apples lokaliserade pris (`displayPrice`). |
| Annonser och abonnemang | Inga |

### Hur det fungerar

- **Spärren** sitter i `index.html` (sök på `IAP` och "hela sagan: köpkortet"):
  - Den gäller bara i appen. På webben är allt öppet som förut.
  - `nodeOpen`, `startNode`, `startLevel`, `startMini`, `openNode`, minispelsmenyn och Nästa-knappen frågar alla `nodeLocked()`.
  - Därför kan varken kartan, minispelsmenyn, "Öppna alla banor" eller en gammal sparfil öppna betalinnehållet före köp. Framstegen i en gammal sparfil finns kvar och syns igen efter köpet.
- **Köpkortet** visas först när spelaren vill gå vidare till kapitel 2: Nästa efter Gravhögen, eller ett tryck på en låst nod när kapitel 1 är klart. Kortet har tre knappar:
  - **Lås upp hela sagan** med priset
  - **Fortsätt spela gratis**
  - **Återställ köp**

  Återställ köp finns också i Inställningar → Hela sagan.
- **StoreKit 2** sitter i `ios/App/App/KlampStorePlugin.swift`, som registreras i `MainViewController.swift` (Main.storyboard pekar på den).
  - Köprätten läses alltid från `Transaction.currentEntitlements`, alltså bara verifierade och inte återkallade köp. Den läses vid start, när appen kommer tillbaka från bakgrunden och via `Transaction.updates`.
  - Spelets sparfil lagrar aldrig köpet.
- **Fel och specialfall:**
  - Avbrutet köp: ingenting låses upp och ingenting dras.
  - Väntande köp (Be om lov): sagan låses upp av sig själv när köpet godkänns.
  - Inget nät: spelaren får ett meddelande och knappen Försök igen.
  - Återbetalt köp: sagan låses igen.
  - I alla dessa fall går gratisdelen att spela som vanligt.

### Testknapparna finns inte i appen

`npm run build:ios` (`scripts/stage_ios.py`) bygger `www/index.html` från `index.html`. Det gäller både TestFlight och App Store. I appens kopia tas tre saker bort:

- **Öppna alla banor (testläge)**
- **Testguld +500** och dess klickfunktion
- all läsning av `SET.allOpen`. En gammal `allOpen=true` i sparfilen kan därför inte längre låsa upp banor. Framsteg, stjärnor, guld och köp ligger kvar.

Webbversionen (`index.html`) behåller testknapparna. Skriptet avbryter bygget om något av det inte hittas, så att ingen testknapp kan följa med av misstag. Codemagic kontrollerar dessutom att knapparna saknas i `ios/App/App/public/index.html`. Testa bygget med `python3 tests/ios_build_check.py`.

### Testa lokalt i Xcode (ingen App Store Connect behövs)

Schemat **App** pekar redan på `ios/App/App/KlampStore.storekit` (Product → Scheme → Edit Scheme → Run → Options → StoreKit Configuration). Testfilen använder butiken Sverige, så priset visas som 39,00 kr.

1. Kör `npm ci`, `npm run build:ios`, `npx cap sync ios` och `npx cap open ios`. Kör sedan på en simulator.
2. Spela kapitel 1 utan köp. Kartan och minispelsmenyn visar resten som låst.
3. Tryck på Nästa efter Gravhögen. Köpkortet ska visa 39,00 kr.
   - **Avbryt** i köprutan: meddelandet "Köpet avbröts".
   - **Köp**: "Tack!" och sedan "Fortsätt sagan", som öppnar kapitel 2.
4. Stäng appen helt och starta igen. Den ska fortfarande vara upplåst, och guld och stjärnor ska finnas kvar.
5. Gå till Debug → StoreKit → Manage Transactions, välj köpet och **Refund Purchases** eller ta bort det. Sagan ska låsas igen.
6. Gör samma sak igen och tryck **Återställ köp**.
7. Väntande köp: Editor → **Enable Ask to Buy**, köp, och godkänn sedan i Manage Transactions. Sagan ska låsas upp av sig själv.
8. Fel: Editor → **Fail Transactions** och välj till exempel Network Error. Prova också flygplansläge med kapitel 1.

`python3 tests/iap_flow.py` och `python3 tests/iap_chapter.py` testar samma flöden i webbläsaren med testbutiken `tests/iap_mock.js`.

I Codemagic finns arbetsflödet **Klamp - Purchase check**. Det bygger appen för simulatorn utan signering och laddar inte upp något. Använd det för att se att Swift-koden kompilerar.

### Köpdiagnos i TestFlight (grenen `klamp/iap-diagnostics`)

Diagnosen finns kvar i koden men är **av** i releasebygget: den syns bara när `Info.plist` har `KlampIAPDiagnostics = YES`. Den nyckeln sätts bara av arbetsflödet **Klamp - IAP diagnostics (internal TestFlight)** på grenen `klamp/iap-diagnostics` (det fanns bakom TestFlight 1.0 (17)). Releasegrenen har inte det flödet, och **Klamp - Internal TestFlight** och **Klamp - App Store candidate** stoppar bygget om nyckeln finns i `Info.plist`. Köpkoden är densamma med och utan diagnos; `python3 tests/iap_diag.py` kör alla köputfall i båda lägena.

I ett diagnosbygge visar köpkortet och Inställningar en gul ruta med:

| Rad | Innehåll |
|---|---|
| KÖPDIAGNOS | byggnummer (version) och miljö: `sandbox` i TestFlight |
| produkt-ID | `com.nomarcus.klamp.fullgame` |
| Butik / Pris | StoreKits landkod just nu (`SWE`, `USA` …), priset som StoreKit gav, valuta och landet när priset hämtades, och om enheten får köpa |
| Upplåst | om det finns en verifierad köprätt, och antalet verifierade, overifierade och oavslutade transaktioner |
| Senaste steg | tid, metod och var det stannade: `result.userCancelled`, `result.pending`, `verified`, `purchase` (kastat fel), `products` … |
| Fel | feltyp (till exempel `StoreKitError.userCancelled`), domän och kod, och ↳ det underliggande felets domän och kod |
| Butik före → efter | landet före och efter köprutan. Om det har ändrats hämtas priset igen |

Rutan visar inget Apple-ID, inga transaktions-ID:n och inga kvitton. Den syns inte i vanliga byggen. `python3 tests/iap_diag.py` testar rutan och alla köputfall mot appbygget.

### Det här behöver göras hos Apple

1. **Avtal:** Business → Agreements. Avtalet *Paid Applications* måste vara aktivt, och bank- och skatteuppgifterna måste vara ifyllda. Annars går inga köp att hämta.
2. **Köpet:** App Store Connect → Klamp → Monetization → In-App Purchases → +.
   - Typ: Non-Consumable
   - Reference Name: `Klamp Full Saga`
   - Product ID: `com.nomarcus.klamp.fullgame`
3. **Pris:** välj Sverige som baspris, 39 kr. Apple räknar fram priser för andra länder.
4. **Lokalisering:** Display Name "Full saga" / "Hela sagan" och en kort beskrivning på engelska och svenska.
5. **Granskning:** lägg till en skärmdump av köpkortet och en rad i Review Notes, till exempel "Play chapter 1 (4 battles + 1 mini-game). Tap Next after The Barrow to see the purchase."
6. **Första köpet skickas med en ny appversion** (In-App Purchases-sektionen på versionen).
7. **Sandbox:** Users and Access → Sandbox → Testers. TestFlight-byggen använder sandbox automatiskt, och testköp kostar ingenting.
8. **Capability:** kontrollera att App ID:t `com.nomarcus.klamp` har In-App Purchase påslaget. Det brukar vara på som standard.
9. **Integritetspolicyn** kan behöva en mening om att köp hanteras av Apple och att spelet inte sparar några betaluppgifter. "Data Not Collected" gäller fortfarande.
