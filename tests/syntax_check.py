"""Kontrollerar att all JavaScript i index.html går att tolka (kräver node).
Ange en annan fil som argument för att kolla den, t.ex. appens kopia: python3 tests/syntax_check.py www/index.html"""
import re, subprocess, sys, tempfile, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
html = (pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'index.html').read_text(encoding='utf-8')
bad = 0
for i, js in enumerate(re.findall(r'<script[^>]*>([\s\S]*?)</script>', html)):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
        f.write(js)
    r = subprocess.run(['node', '-e', f"new Function(require('fs').readFileSync({f.name!r},'utf8'))"], capture_output=True, text=True)
    print(f'script {i}:', 'OK' if r.returncode == 0 else r.stderr.strip()[:400])
    bad += r.returncode != 0
sys.exit(1 if bad else 0)
