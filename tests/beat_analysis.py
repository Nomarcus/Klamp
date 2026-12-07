"""Mäter hur tydligt takten slår i en inspelning från record_audio.py.
ac_beat = hur starkt ljudets anslag upprepas med ett slags mellanrum (0-1, högre = lättare att följa).
Exempel:  python3 tests/beat_analysis.py tests/out/audio_hall_chip.npz"""
import sys, numpy as np

def analyze(f):
    d = np.load(f); x = d['x']; sr = int(d['sr']); t0 = float(d['t0']); et0 = float(d['et0']); beat = 60 / float(d['bpm']); bar = beat * 4
    hop, n = 256, 1024
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    S = np.abs(np.fft.rfft(frames, axis=1)); fr = np.fft.rfftfreq(n, 1 / sr)
    flux = lambda e: np.maximum(np.diff(np.log1p(e * 10), prepend=np.log1p(e[0] * 10)), 0)
    st = t0 + (np.arange(len(S)) * hop + n / 2) / sr - et0
    res = {}
    for name, band in [('all', fr > 0), ('low', (fr > 30) & (fr < 160))]:
        o = flux(S[:, band].sum(1))[st >= bar]; o = o - o.mean()
        ac = np.correlate(o, o, 'full')[len(o) - 1:]; ac /= ac[0]
        lag = int(round(beat / (hop / sr)))
        res[name] = round(float(ac[lag - 2:lag + 3].max()), 2)
    return res

for f in sys.argv[1:]:
    r = analyze(f)
    print(f, 'ac_beat', r['all'], 'bas', r['low'])
