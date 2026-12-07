# KLAMP som app (iOS / App Store)

Spelet är förberett för att packas som app med **Capacitor**. Lägg spelet **inuti** appen: peka inte på webbadressen. Apple nekar ofta appar som bara visar en hemsida, medan ett spel som ligger i appen och fungerar offline brukar gå igenom.

## Det som redan är fixat i `index.html`

| Vad | Hur |
|---|---|
| Fungerar offline | Typsnittet ligger inbäddat i filen. Spelet gör inga nätverksanrop alls. |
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
