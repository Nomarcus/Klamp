"""Bygger www/ för iOS-appen (intern TestFlight och App Store) från index.html och privacy.html.

index.html i repot är webbversionen och ändras inte. I appens kopia tas testfunktionerna bort:
- raden "Öppna alla banor (testläge)" och raden "Testguld +500" i inställningarna
- testguldets klickfunktion
- alla läsningar av SET.allOpen, så att en gammal allOpen=true i sparfilen inte kan låsa upp banor

Framsteg, stjärnor, guld och köp ligger kvar orörda. Varje ändring måste hitta precis det den
letar efter, annars avbryts bygget i stället för att en testknapp råkar följa med till appen.
"""
from pathlib import Path
from shutil import copyfile
import re
import sys

root = Path(__file__).resolve().parents[1]
output = root / 'www'


def fail(msg):
    sys.exit('stage_ios: ' + msg)


def drop_line(html, marker, what):
    """Ta bort den enda raden som innehåller marker."""
    lines = html.split('\n')
    hits = [i for i, line in enumerate(lines) if marker in line]
    if len(hits) != 1:
        fail(f'{what}: hittade {len(hits)} rader med {marker!r}, väntade 1')
    del lines[hits[0]]
    return '\n'.join(lines)


def strip_test_features(html):
    html = drop_line(html, 'data-t="allOpen"', 'raden Öppna alla banor')
    html = drop_line(html, 'id="bGold"', 'raden Testguld')
    html = drop_line(html, "$('#bGold').addEventListener(", 'testguldets klickfunktion')
    n = len(re.findall(r'\bSET\.allOpen\b', html))
    if n == 0:
        fail('hittade ingen SET.allOpen att stänga av')
    html = re.sub(r'\bSET\.allOpen\b', 'false', html)
    for left in ('bGold', 'data-t="allOpen"', 'SET.allOpen', 'id="lOpen"', 'data-tx="s_tgold"'):
        if left in html:
            fail(f'{left!r} finns kvar i appens index.html')
    return html


def main():
    output.mkdir(exist_ok=True)
    html = (root / 'index.html').read_text(encoding='utf-8')
    (output / 'index.html').write_text(strip_test_features(html), encoding='utf-8')
    copyfile(root / 'privacy.html', output / 'privacy.html')
    print('stage_ios: www/index.html utan testknappar (Öppna alla banor, Testguld)')


if __name__ == '__main__':
    main()
