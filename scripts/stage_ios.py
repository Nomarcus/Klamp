from pathlib import Path
from shutil import copyfile

root = Path(__file__).resolve().parents[1]
output = root / 'www'
output.mkdir(exist_ok=True)
for path in ('index.html', 'privacy.html'):
    copyfile(root / path, output / path)
