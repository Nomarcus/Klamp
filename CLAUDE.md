# KLAMP – anvisningar för Claude

Marcus äger spelet. Skriv till honom på **svenska**, kort och gärna visuellt (tabeller, skärmdumpar). Han skriver ofta via röstinmatning, så tolka hellre vänligt än bokstavligt.

## Vad spelet ska kännas som (viktigast först)

1. **Takten är allt.** Allt ska ligga i takt och gå att gunga med. Om något känns otajt är det ett fel, inte en smaksak.
   - Bastrumman ligger på slagen, klappen på 2 och 4 och hihat på "och".
   - Noterna och mönstren ska följa musiken: BOOM på 1 och 3, CLAP på 2 och 4, CLANG på "och".
2. **Patapon-känsla.** Hövdingen trummar och du svarar. Lyckas du går truppen framåt, misslyckas du ramlar de bakåt. Det ska vara svårt i början, och uppgraderingar ska kännas förtjänade.
3. **Äkta pixelgrafik**, inte "AI-pixel". Gubbarna ska vara små och röra sig mycket. Pixel är enda grafikstilen: retro- och neonstilarna togs bort med flit.
4. **Ljuden och basen ska vara riktigt bra.** Det finns tre musikstilar, 8-bit (`chip`), `ork` (orkester) och `techno`, och alla tre ska låta bra.
5. **Spelets text är på engelska**, med svenska som eget språkval. All synlig text går genom `T('nyckel')`, med både `en` och `sv` i `TX`.
6. **Minispelen startar med uppvärmning och inräkning** (REDO, 3, 2, 1, KÖR!) så att man hinner bli redo. Markera aldrig rutan eller trumman innan spelarens tur: den förvarningen togs bort på Marcus begäran.
7. **Visa först, spela sen.** I minispelen ska man först se eller höra mönstret och sedan spela det. Isfisket byggdes om efter det.
8. **Varje minispel i sagan har en kort berättelse** (`st_n_*` i `SAGA_TX`). Där förklarar hövdingen varför uppdraget behövs och vad som står på spel.

## Kodens upplägg

Allt ligger i **en fil, `index.html`**, utan externa beroenden (typsnittet är inbäddat). Behåll det så: spelet publiceras som en enda fil. Hitta rätt sektion genom att söka på kommentarerna `/* ---------- … ---------- */`.

| Sektion | Innehåll |
|---|---|
| lagring och inställningar | `SET` (inställningar), `SAVE` (guld, by, uppgraderingar), `REC` (resultat per bana och nod) |
| språk | `TX.en` / `TX.sv` och `T(key, vars)` |
| sagan | `SAGA`: noder `{k:'L'\|'M', id, ch, type, v}`, plus `nodeOpen`, `nodeDone`, `curNode`, `startNode` |
| trumspråk, fiender, banor | `DI` (B, K, L, G, T, H → 0–5), `CMDS` (kommandon som MARSCH='KKKB'), `LEVELS` |
| låtar | `SONGS`: ackord, melodi, bas och trummönster per bana |
| ljudmotor | Web Audio-grafen `A` (out, sum, mus, sfx …) och alla instrument: `sCKick`, `sChipLead`, `sHorn`, `sTKick` … |
| musik | `music()` → `musicChip` / `musicOrk` / `musicTechno` |
| klocka | Motorn `E`: `t0`, `step`, `beat`, `bar`, `sb` (steg per takt), `bpb`; `engStart`, `schedStep` |
| spelets logik | Hövding → du → truppen, `press()`, cykler och slots, kombo, berserk, KLAMP-blast, superkraft |
| marschens variation | Varannan marsch i rad smyckar hövdingen ut med KLING på "och" (`marchPat`, `MVARS`): en extra not från Gårdsräden och två från Forsen, men inte på lätt nivå eller i 3/4- och 6/8-takt. **Språngmarsch** är frivillig. Lägg KLING på alla tre "och" i MARSCH (KLAPP KLING KLAPP KLING KLAPP KLING BOOM), så springer truppen 1,7 gånger så långt och får bonuspoäng och extra kombo (`sprintTap`, `sprintOf`, `c.sprint`). Tipsen visas tills `SET.mvSeen` och `SET.sprintSeen` är satta. Testbotten: `__bot('sprint')` |
| bossfighter | Varje kapitel har minst en boss, och varje boss har en egen trumrytm i `BOSSRH` med två faser (fas 2 när bossen har hälften kvar). Bossarna är Draugkungen (`haug`, Gravhögen), Lyktgubben (`lykt`, Irrblossmyren), Näcken, Bergsjätten, Rimtursen (`rim`, Fjällryggen), Bergakungen, Lindormen, Surt (`surt`, Bifrostporten) och Fenrir. Rytmerna följer musiken: BOOM/GONG/LUR på 1 och 3, KLAPP på 2 och 4, KLING/TOCK på "och". Näcken (3/4) och Bergakungen (6/8) har sex rutor. Bossen har **garde**: vanliga anfall tar bara en fjärdedel (`bossDmg`). När truppen står vid bossen trummar hövdingen bossens takt (kommandot `BOSS` i `decide`), aldrig två gånger i rad. Träff ger ett åskslag (25/20/15 % av livet efter träffsäkerhet), bossen tappar ett anfall och står **ÖPPEN** nästa cykel (`openUntil`: fullt hugg, men högst 35 % av livet). Nästan rätt (en not fel) ger en liten blixt (8 %). Miss gör att bossen läker 6 %. Toppraden visar bossens namn och liv. Testbotten: `__bot('perfect')` vinner alla bossbanor |
| fritt spel | Banor med `free:true` i `LEVELS` (just nu `fri1`, "Den tysta trumman"). Där trummar hövdingen inte: cykeln är två takter, du och sedan truppen. Du väljer kommandot ur minnet. `freeStep`, `beginFree`, `freePress`, `resolveFree`, `freeAttacks`. Anfallen bestäms en takt i förväg med `decide()` och visas som ett **!** över fienden: gult betyder SKÖLD, rött betyder RETRÄTT. `freeSuggest()` är bara till för testbotten (`__fbot`) |
| pixelvärlden | Sprites och ritning med `hero()` och mer |
| gratisdel och köp | `IAP`, `fullGame()`, `nodeLocked(n)`, `miniFree(typ, v)`, `showBuy(n)`. Övningen och kapitel 1 (`ch:0`) är gratis i appen, och resten kräver köpet `com.nomarcus.klamp.fullgame`. Spärren gäller bara i appen (pluginet `KlampStore` i `ios/App/App/KlampStorePlugin.swift`), så på webben är allt öppet. Köprätten kommer alltid från StoreKit och sparas aldrig i `REC` eller `SAVE`. Se APP.md |
| minispel / v2 / tre nya | `MINI[typ]` med `init`, `bar`, `hit`, `miss`, `tick`, `draw`, `ui`, `stats`, `peek`, `stageReset`; `MVAR` (varianter 1/2/n/e); `miniStep` (uppvärmning och inräkning). Efter en vunnen omgång kan man fortsätta i endless med samma trummor: `startMini(typ, {v:'e', cont:1, from})` |
| Mardröm (☠) | Variant `n` i `MVAR` för alla minispel (`cfg.nm`). Den låses upp när man vunnit II (`nmUnlocked`). Tajmingfönstret är fast `NM_WIN` (0,6) oavsett svårighetsnivå, och `G.diff` sätts till 2, så svaren döljs. Tempot är högre och mönstren börjar på högsta nivån (`hard:2`/`3`, `wind:2`, `dn`, `rnd`). `lives` ger hjärtan där varje miss kostar ett. Mjödhallen har i stället rock-mätaren (`rock`) och kräver 92 %. Testbotten: `mini_bot.py perfect hall:n` I appen följer Mardröm II: den kräver köpet. |
| Flotthoppet (styrspel) | `MINI.raft` med `steer:true`: inga trummor. Gubben syns bakifrån (`heroBack`) och hoppar själv i takt, och du drar i sidled var som helst på skärmen (relativt, `m.tu` → `m.hu`) eller håller ← →. Landningen avgörs 50 ms före slaget på ljudklockan (`land`), så trumslaget hamnar exakt i takt: BOOM på 1 och 3, KLAPP på 2 och 4, KLING på "och". Flottarnas läge i sidled följer melodin i `SONGS_MINI.raft`. Testbotten styr genom att sätta `m.tu` |
| hjältar | 13 hjältar i `HEROES` / `HER` / `HSTAT`. `req` är den sagonod som låser upp hjälten i byn. Förmågorna går via `partyStats` → `G.ps`: sköldmön kontrar vid block (`counter`), skalden sänker gränsen för stridsyra, Ulf rasar på 2 hjärtan, smeden bedövar med KROSSA, valkyrian återupplivar en gång per bana, och plundraren ger mer guld (`loot`) |
| minispelens egna grooves | `groove(P, …)` och `SONGS_MINI`: en låt per minispel; `mdrum(j, ds)` väljer trumma efter läget i takten. Mjödhallen har fyra låtar i `HALL_SONGS`, och valet sparas i `SET.hallSong`. Hallen visar PERFEKT/BRA/MISS för varje not och har en stämning i fem nivåer (`hyp`, `levelUp`, FEST! till EPISKT!). Den växer med träffar och med hur långt man kommit, och styr ljus, publik, gubbarnas glädje och musikens lager |
| äventyrskartan v2 | `drawMap`, `mapFrame`: dimma, landmärken, truppen som går |
| byn, inställningar, kalibrering, start | Resten av gränssnittet |

### Regler när du ändrar

- **Ljud schemaläggs alltid på AudioContext-klockan** via motorn, aldrig med `setTimeout`. Spelhändelser i speltid läggs i `m.fx` (minispel) eller motsvarande.
- **Ett nytt minispel** behöver:
  - `MINI[typ]` och `MVAR[typ]` (1, 2, e)
  - en låt i `SONGS_MINI`
  - texter i `TX` (en och sv)
  - noder i `SAGA` och ett landmärke på kartan
  - en ikon och ett tema i `MICON` / `MTHEME`
- **Kontrollera efter varje ändring:** `python3 tests/syntax_check.py`, och kör sedan bottarna för det du rört (se README). Alla minispel ska gå att vinna med `perfect`, och Endless ska ta slut med `none`.
- **Rör du musiken:** spela in med `tests/record_audio.py` och mät med `tests/beat_analysis.py`. Pulsen (`ac_beat`) ska ligga på ungefär 0,6 eller mer.
- **Titta på resultatet:** ta skärmdumpar i mobilformat (390×844). Marcus spelar mest på mobil.
- Testkroken `window.__klamp` exponerar intern state för bottarna. Ta inte bort den.
- **Inga externa resurser:** spelet ska fungera offline som app, så lägg inte till typsnitt, bilder eller skript från nätet. Bädda in dem i filen i stället.
- **Testknappar bara på webben:** `scripts/stage_ios.py` tar bort "Öppna alla banor", "Testguld" och all läsning av `SET.allOpen` ur iOS-bygget. Byter du namn på något av det måste skriptet följa med (det avbryter bygget annars). Kör `npm run build:ios && npx cap copy ios && python3 tests/ios_build_check.py`.
- **Gratisdelen:** lägg inte nytt betalinnehåll i kapitel 1, och starta aldrig en bana eller ett minispel förbi `startNode`, `startLevel` eller `startMini`, eftersom spärren sitter där. Kör `python3 tests/iap_flow.py` efter ändringar i sagan, kartan, minispelsmenyn eller resultatskärmen.
- **App-kopplingar:** `capPlug('Haptics' | 'Preferences')` används bara i appen (Capacitor), och all sparning går via `store`. Se `APP.md` och kör `python3 tests/app_check.py` efter ändringar i sparning, ljudstart eller vibration.

### Publicera alltid direkt

Marcus vill kunna spela det nya direkt, och har gett klartecken till att Claude mergar till `main` själv. När en ändring är klar och testad:

1. Committa och pusha arbetsgrenen.
2. Skapa en PR mot `main` och merga den direkt (`gh api … /pulls/{n}/merge`).
3. GitHub Pages bygger från `main`. Kontrollera att bygget gick igenom och ge Marcus länken: https://nomarcus.github.io/Klamp/

## Historik i korthet

v13–v27 byggdes i Claude-chatten och publicerades som claude.ai-artefakt. Det handlade om:

- minispel, sagakarta och endless-lägen
- levande karta och superkraft
- trummor i takt när hövdingen pratar
- tre nya minispel och uppvärmning och inräkning
- en egen groove för varje minispel

Från och med nu är det här repot källan.

## Publicering

Spelet ligger live på **https://nomarcus.github.io/Klamp/** via GitHub Pages, som byggs från `main`. Allt som hamnar i `main` går alltså ut till spelarna direkt. Testa därför innan du mergar.
