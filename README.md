# KLAMP

KLAMP is a rhythm game for the browser, inspired by Patapon. The chief drums a pattern, you answer with the same beat, and your little Viking troop marches, attacks and defends. It runs as one self-contained HTML file with pixel art, sounds generated live with Web Audio, and three music styles: 8-bit, orchestra and techno.

*Svenska: KLAMP är ett rytmspel i webbläsaren. Hövdingen trummar ett mönster, du svarar i takt och truppen marscherar. Allt ligger i `index.html`.*

## Play

**▶ Play online: https://nomarcus.github.io/Klamp/**

Or open `index.html` in a browser. No build step and no install are needed.

| Drum | Keys |
|---|---|
| BOOM | A · J · ← · 1 |
| CLAP | S · K · ↓ · 2 |
| CLANG | D · L · → · 3 |
| GONG | F · ; · ↑ · 4 |
| TOCK | G · 5 |
| HORN | H · 6 |

You can also tap the drum buttons on mobile.

## What's in the game

- **Saga:** a long adventure map with 36 stops across 6 chapters. It mixes 20 marching levels with 16 mini-games, and has fog, landmarks and a troop that walks between the stops.
- **Boss fights:** every chapter has a boss with its own drum beat, and the beat changes when the boss is down to half. Bosses keep their guard up, so normal attacks barely hurt. Nail the boss's beat and thunder strikes, and the boss is open for one full blow. The nine bosses are the Draug King, the Lantern Man, the Nix, the Mountain Giant, the Frost Giant, the Mountain King, the Lindworm, Surt and Fenrir.
- **Free play:** in The Silent Drum (chapter 3) the chief stays silent. You drum the commands from memory and choose them yourself: march, attack, shield, retreat or rest. A yellow **!** over an enemy means an attack is coming (SHIELD). A red **!** means a huge one (RETREAT).
- **Mini-games (8):** Jarl's Feast, Longship, The Escape, Smithy, Shield Wall, Duel, Ice Fishing and Eagle Flight.
  - Each has a normal mode, a hard mode, a **Nightmare** mode and an endless mode.
  - Nightmare (☠) unlocks once you beat the hard mode. It has tighter timing, a faster beat, the hardest patterns from the start, hidden answers and a few hearts where every miss costs one.
  - Each has its own song, and the notes follow the beat. The Jarl's Feast has four songs to choose from.
  - Before each one in the saga, the chief tells you why it matters.
- **Village:** spend gold on upgrades and new classes.
- **Combos:**
  - **Berserk:** the music builds as your combo grows.
  - **KLAMP blast:** an automatic blast at a long combo.
  - **Super power:** you trigger it yourself by drumming a special pattern.
- **Settings:** music style, English or Swedish, difficulty and latency calibration.

## App (iOS)

In the app, the tutorial and chapter 1 are free. One purchase unlocks the rest of the saga, and the web version stays fully open.

The game is ready to be packaged as an app with Capacitor. See [APP.md](APP.md). The privacy policy is at [privacy.html](https://nomarcus.github.io/Klamp/privacy.html).

## Tests

The tests are Playwright bots that play the game through the hook `window.__klamp`. Install them once:

```bash
pip install playwright numpy
playwright install chromium
```

Then run:

```bash
python3 tests/syntax_check.py                       # syntax check of all JavaScript
python3 tests/mini_bot.py perfect ship:1,hall:2     # play mini-games (1 = normal, 2 = hard, n = nightmare, e = endless)
python3 tests/level_bot.py 0 sloppy                 # play a level with a sloppy bot
python3 tests/level_bot.py 2 sprint                 # perfect, plus a CLANG on every 'and' in MARCH (sprint march)
python3 tests/saga_flow.py                          # saga map: fail, skip, move on
python3 tests/boss_check.py                         # every boss level: the boss's own beat, thunder strikes, perfect wins
python3 tests/level_bot.py 9 perfect                # free play (fri1); modes: perfect | sloppy | noshield | none
python3 tests/free_saga.py                          # free play in the saga: win it and open the next stop
python3 tests/free_shots.py                         # screenshots of free play
python3 tests/countin_shots.py ship,run             # screenshots of the count-in
python3 tests/record_audio.py hall chip             # record a song …
python3 tests/beat_analysis.py tests/out/audio_hall_chip.npz   # … and measure how clear the beat is
python3 tests/app_check.py                          # app readiness: offline, haptics, saves that survive
python3 tests/iap_flow.py                           # free part and purchase gate with the test store
python3 tests/iap_chapter.py                        # play all of chapter 1 for free, then buy (takes a few minutes)
python3 tests/ios_build_check.py                    # the iOS build: no test buttons, normal progression, purchase (run npm run build:ios && npx cap copy ios first)
python3 tests/iap_diag.py                           # every purchase outcome in the iOS build, with purchase diagnostics off and on
python3 tests/mem_soak.py 15 ork                    # long session: checks that memory, audio nodes and audio load don't grow
```

Screenshots and recordings end up in `tests/out/`.
