"""Synthesises the ambient sounds (wind, birds, crickets, waves)."""
import numpy as np, subprocess, os, json
R = 44100
rng = np.random.default_rng(7)
OUT = 'src/main/resources/assets/retdaanav/sounds/ambient/'
os.makedirs(OUT, exist_ok=True)

def save(name, x):
    x = x / np.abs(x).max() * 0.7
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-',
                    '-c:a', 'libvorbis', '-q:a', '3', OUT + name + '.ogg'], input=x.astype(np.float32).tobytes(), check=True)

def band(n, lo, hi):
    s = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / R)
    s *= np.exp(-((np.log(f + 1) - np.log((lo * hi) ** .5)) / (np.log(hi / lo) / 2)) ** 2)
    y = np.fft.irfft(s, n)
    return y / y.std()

def fade(x, a=1.2):
    n = int(R * a)
    x[:n] *= np.linspace(0, 1, n) ** 2
    x[-n:] *= np.linspace(1, 0, n) ** 2
    return x

def wind(name, lo, hi, whistle):
    n = R * 8
    t = np.arange(n) / R
    swell = .6 + .25 * np.sin(2 * np.pi * t / 5.3) + .15 * np.sin(2 * np.pi * t / 2.1 + 1)
    x = band(n, lo, hi) * swell
    x += whistle * band(n, 600, 800) * np.clip(np.sin(2 * np.pi * t / 6.1), 0, 1) ** 2
    save(name, fade(x, 2.0))

wind('wind_soft', 90, 500, 0.08)
wind('wind_storm', 150, 1400, 0.35)

def chirp(f0, f1, dur, vib=0):
    t = np.arange(int(R * dur)) / R
    f = f0 + (f1 - f0) * t / dur + vib * np.sin(2 * np.pi * 38 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / R) * np.sin(np.pi * t / dur) ** 2

songs = [[(3200, 4300, .09, 0), (4300, 3300, .09, 0)] * 3,
         [(2600, 2600, .16, 180), (3500, 2900, .12, 0), (2600, 2700, .2, 250)],
         [(4800, 3800, .06, 0)] * 6,
         [(2000, 2900, .25, 0), (2900, 2500, .35, 60)]]
for i, song in enumerate(songs):
    parts = []
    for f0, f1, d, v in song:
        parts += [chirp(f0, f1, d, v), np.zeros(int(R * .05))]
    save(f'bird{i + 1}', np.concatenate(parts))

n = R * 4
t = np.arange(n) / R
pulse = (np.sin(2 * np.pi * 32 * t) > .2) * (np.sin(2 * np.pi * 1.7 * t) > .1)
save('crickets', fade(np.sin(2 * np.pi * 4300 * t) * pulse + .5 * np.sin(2 * np.pi * 4650 * t) * np.roll(pulse, 9000), .4))

n = R * 7
t = np.arange(n) / R
env = np.exp(-((t - 2.6) / 1.1) ** 2) + .5 * np.exp(-((t - 4.4) / 1.4) ** 2)
save('waves', fade(band(n, 200, 2500) * env + .15 * band(n, 100, 400), .8))

sounds = {f'ambient.{k}': {'sounds': [f'retdaanav:ambient/{v}' for v in vs]} for k, vs in
          {'wind_soft': ['wind_soft'], 'wind_storm': ['wind_storm'], 'bird': ['bird1', 'bird2', 'bird3', 'bird4'],
           'crickets': ['crickets'], 'waves': ['waves']}.items()}
json.dump(sounds, open('src/main/resources/assets/retdaanav/sounds.json', 'w'), indent=1)
