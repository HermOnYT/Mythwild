"""All Mythwild audio, synthesised from scratch: cries, effects, ambience, music."""
import os, sys, wave; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, aud
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'game', 'assets', 'audio')); os.makedirs(OUT, exist_ok=True)
SR = 44100; TAU = 2 * np.pi; rng = np.random.RandomState(1); T = lambda d: np.arange(int(d * SR)) / SR
nz = lambda d: rng.uniform(-1, 1, int(d * SR))
env = lambda t, a, d: np.clip(t / a, 0, 1) * np.exp(-np.maximum(t - a, 0) / d)
sweep = lambda f: np.cumsum(f) / SR * TAU


def filt(x, lo=0, hi=2e4, soft=.3):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(F / (1 + (f / hi) ** (2 / soft)) * (1 - 1 / (1 + (f / max(lo, 1)) ** (2 / soft)) if lo else 1), len(x))


def verb(x, d=1.6, wet=.25, bright=5000):
    st = x if x.ndim == 2 else np.stack([x, x]); n = int(d * SR); m = st.shape[1] + n; L = 1 << int(np.ceil(np.log2(m))); out = []
    for c in range(2):
        r = filt(np.random.RandomState(c + 9).normal(size=n) * np.exp(-np.arange(n) / SR / d * 5.5), 150, bright); r /= np.sqrt((r ** 2).sum()); out.append(np.fft.irfft(np.fft.rfft(st[c], L) * np.fft.rfft(r, L), L)[:m] * wet + np.pad(st[c], (0, n)))
    return np.stack(out)


def save(name, x, vol=.8, ogg=False, loop=0):
    x = np.asarray(x, np.float64); x = x if x.ndim == 2 else x[None]
    if loop:  # fold the tail onto the head for a seamless loop
        n = int(loop * SR); y = x[:, :n].copy(); k = min(x.shape[1] - n, n); y[:, :k] += x[:, n:n + k]; x = y
    x = np.tanh(x / np.abs(x).max() * 1.15) / np.tanh(1.15) * vol
    if ogg:
        s = aud.Sound.buffer(x.T.astype(np.float32), SR); s.write(os.path.join(OUT, name + '.ogg'), SR, x.shape[0], aud.FORMAT_S16, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 160000)
    else:
        f = int(.004 * SR); x[:, -f:] *= np.linspace(1, 0, f); w = wave.open(os.path.join(OUT, name + '.wav'), 'wb'); w.setnchannels(x.shape[0]); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.T * 32767).astype('<i2').tobytes()); w.close()


# ── voices: glottal pulse through moving formants ──
def cry(d, pitch, form, grit=.2, vib=(6, .03), rough=0, breath=.1, seg=None):
    t = T(d); u = t / d; f = np.interp(u, *zip(*pitch)) * (1 + vib[1] * np.sin(TAU * vib[0] * t) + rough * filt(nz(d), 0, 70) * 6); ph = sweep(f); src = sum(np.sin(k * ph) / k ** (1.1 - grit) for k in range(1, 26)) + breath * nz(d) * 2; out = 0; fr, w = np.linspace(0, 1, 9), 0
    for i in range(9):  # crossfaded formant frames
        q = np.clip(1 - np.abs(u * 8 - i), 0, 1); F = np.fft.rfft(src * q); hz = np.fft.rfftfreq(len(t), 1 / SR); g = .04
        for base, bw, a in form:
            c = np.interp(fr[i], np.linspace(0, 1, len(base)), base); g = g + a / (1 + ((hz - c) / bw) ** 2)
        out = out + np.fft.irfft(F * g, len(t))
    e = np.clip(u / .06, 0, 1) * np.clip((1 - u) / .25, 0, 1) if seg is None else np.interp(u, *zip(*seg)); return out * e


C = {'cindle': dict(d=.42, pitch=[(0, 520), (.25, 830), (.6, 700), (1, 480)], form=[([900, 1500, 1100], 220, 1), ([2600, 3200], 350, .5)], grit=.1, vib=(17, .05)),
     'mossprig': dict(d=.6, pitch=[(0, 260), (.3, 330), (.55, 250), (.7, 400), (1, 360)], form=[([420, 700, 500], 150, 1), ([1500, 1100], 260, .4)], vib=(7, .03), breath=.25, seg=[(0, 0), (.08, 1), (.42, .8), (.5, .1), (.58, .9), (1, 0)]),
     'thornelope': dict(d=1.1, pitch=[(0, 300), (.2, 620), (.6, 560), (1, 240)], form=[([700, 1100, 800], 180, 1), ([2100, 2500], 300, .5)], vib=(8, .035), breath=.2),
     'scorchscale': dict(d=1.2, pitch=[(0, 95), (.15, 175), (.6, 140), (1, 62)], form=[([420, 900, 500], 210, 1), ([1500, 1900, 1200], 380, .55)], grit=.45, rough=.12, breath=.8),
     'cragmaw': dict(d=1.5, pitch=[(0, 58), (.2, 92), (.6, 74), (1, 40)], form=[([260, 520, 280], 130, 1), ([900, 1200, 700], 260, .5)], grit=.55, rough=.16, breath=.7),
     'maravane': dict(d=1.5, pitch=[(0, 380), (.25, 980), (.5, 720), (.75, 1240), (1, 520)], form=[([900, 1700, 1200], 260, 1), ([3200, 2600], 420, .4)], vib=(5, .045), breath=.12)}
for k, c in C.items():
    x = cry(**c); save('cry_' + k, verb(x, .9, .22), .7); a = dict(c, d=c['d'] * .72, grit=c['grit'] + .15 if 'grit' in c else .3, breath=c.get('breath', .1) + .3, rough=c.get('rough', 0) + .03); a['pitch'] = [(u, f * 1.18) for u, f in c['pitch']]; a.pop('seg', None); save('roar_' + k, verb(cry(**a), .8, .2), .85)
# ── effects ──
bell = lambda f, d, br=1.0: sum(np.sin(TAU * f * m * T(d)) * a * np.exp(-T(d) * k / d * br) for m, a, k in ((1, 1, 4), (2.0, .5, 6), (2.76, .35, 8), (5.4, .2, 13), (8.9, .08, 20)))


def lay(d, *ev):
    out = np.zeros(int(d * SR))
    for at, x, v in ev:
        i = int(at * SR); n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * v
    return out


note = lambda s: 440 * 2 ** ((s - 69) / 12); t = T(.09); save('ui_move', np.sin(sweep(900 + 500 * t / .09)) * env(t, .004, .02), .25); save('ui_ok', verb(lay(.4, (0, bell(note(76), .35), 1), (.05, bell(note(83), .35), .8)), .5, .2), .4); save('ui_back', lay(.3, (0, bell(note(74), .2), 1), (.05, bell(note(67), .25), .8)), .35); t = T(.7); save('ui_open', verb(filt(nz(.7), 400, 5000) * env(t, .12, .12) + .3 * lay(.7, (.1, bell(note(79), .5), 1)), .7, .3), .35)
for i in range(4):
    t = T(.16); save(f'step{i}', filt(nz(.16), 500 + 200 * i, 4200) * env(t, .008, .03) + .6 * np.sin(sweep(130 * np.exp(-t * 18))) * env(t, .002, .03), .30); t = T(.3); save(f'splash{i}', filt(nz(.3), 700, 6000) * env(t, .01, .07) + .3 * np.sin(sweep(500 + 1500 * t + 200 * np.sin(t * 90))) * env(t, .02, .06), .35)
t = T(.35); save('throw', filt(nz(.35), 600, 3500) * np.sin(np.pi * t / .35) ** 2, .45); t = T(.5); save('charm_hit', verb(lay(.5, (0, bell(note(81), .4), 1), (0, filt(nz(.1), 1500) * env(T(.1), .001, .02), 1)), .8, .3), .6); t = T(1.0); save('charm_pull', verb(np.sin(sweep(1400 * np.exp(-t * 2.2) + 120 * np.sin(t * 60))) * env(t, .05, .4) + .5 * filt(nz(1.), 2000) * env(t, .3, .2), 1, .4), .55); save('charm_shake', verb(lay(.4, (0, bell(note(69), .3), 1), (.07, bell(note(71), .3), .7)), .6, .25), .55)
save('charm_ok', verb(lay(2.0, *[(i * .09, bell(note(n), 1.2), 1 - i * .06) for i, n in enumerate((69, 73, 76, 81, 85, 88))]), 2, .4), .7); save('charm_fail', verb(lay(.7, (0, filt(nz(.4), 900, 7000) * env(T(.4), .002, .08), 1), (0, np.sin(sweep(500 - 500 * T(.5))) * env(T(.5), .01, .15), .7)), .8, .3), .6)
t = T(.45); thump = np.sin(sweep(150 * np.exp(-t * 14) + 42)) * env(t, .002, .11); save('hit_phys', thump + .8 * filt(nz(.45), 300, 3200) * env(t, .001, .035), .85); save('hit_crit', verb(thump * 1.2 + filt(nz(.45), 800, 8000) * env(t, .001, .06) + .5 * bell(note(88), .45), .7, .25), .95); save('hit_weak', .5 * thump + .5 * filt(nz(.45), 200, 900) * env(t, .002, .05), .5)
t = T(1.1); crackle = (rng.rand(len(t)) > .9988) * rng.uniform(-1, 1, len(t)) * 14; save('el_fire', verb(filt(nz(1.1), 90, 1500) * env(t, .08, .3) * (1 + .5 * np.sin(t * 60)) + filt(crackle, 800) * env(t, .05, .4), .8, .2), .8); save('el_water', verb(filt(nz(1.1), 400, 2600) * env(t, .12, .25) * (1 + .6 * np.sin(sweep(9 + 20 * t))) + .35 * np.sin(sweep(300 + 900 * t + 260 * np.sin(t * 70))) * env(t, .1, .22), 1, .3), .7)
save('el_nature', verb(filt(nz(1.1), 1800, 9000) * env(t, .1, .2) * (.6 + .4 * np.sin(t * 130)) + .5 * lay(1.1, *[(i * .07, bell(note(72 + n), .5), .6) for i, n in enumerate((0, 4, 7, 11))]), 1, .3), .6); save('el_earth', verb(filt(nz(1.1), 25, 260) * env(t, .02, .3) * 2.2 + lay(1.1, *[(rng.rand() * .6, filt(nz(.12), 200, 1500) * env(T(.12), .001, .03), .8) for _ in range(12)]), .8, .2), .9); save('el_arcane', verb(sum(np.sin(sweep(note(n) * (1 + .015 * np.sin(t * (18 + n))))) for n in (64, 70, 75, 81)) * env(t, .2, .25), 1.6, .5), .6); save('el_wind', verb(filt(nz(1.1), 300, 1800) * np.sin(np.pi * t / 1.1) ** 2 * (1 + .5 * np.sin(t * 26)), 1, .3), .6)
save('buff', verb(lay(1, *[(i * .06, bell(note(n), .6), .8) for i, n in enumerate((67, 71, 74, 79))]), 1, .35), .5); save('debuff', verb(lay(1, *[(i * .08, bell(note(n), .6), .8) for i, n in enumerate((70, 66, 63, 58))]), 1, .35), .5); save('heal', verb(lay(1.6, *[(i * .10, bell(note(n), 1.0, .8), .7) for i, n in enumerate((72, 76, 79, 83, 88))]), 1.8, .45), .55); t = T(.9); save('faint', verb(np.sin(sweep(420 * np.exp(-t * 2.6))) * env(t, .02, .35) + thump.sum() * 0, .9, .3), .55)
save('levelup', verb(lay(1.8, *[(i * .11, bell(note(n), 1.0) + .4 * np.sign(np.sin(TAU * note(n) * T(1.0))) * env(T(1.0), .01, .1), .7) for i, n in enumerate((67, 72, 76, 79, 84))]), 1.5, .3), .6); t = T(3.4); save('evolve', verb(sum(np.sin(sweep(note(n) * (1 + .5 * (t / 3.4) ** 2))) for n in (50, 57, 62, 69)) * (t / 3.4) ** 1.5 + .4 * filt(nz(3.4), 2500) * (t / 3.4) ** 3, 2, .4), .7); save('pickup', verb(lay(.6, (0, bell(note(79), .5), 1), (.07, bell(note(86), .5), .9)), .7, .25), .45); save('chest', verb(lay(1.8, (0, filt(nz(.25), 200, 1400) * env(T(.25), .03, .06), .9), *[(.25 + i * .10, bell(note(n), 1.1), .8) for i, n in enumerate((64, 71, 76, 80, 83))]), 1.6, .35), .6)
t = T(1.3); save('encounter', verb(lay(1.3, (0, thump * 2, 1), (.0, sum(np.sign(np.sin(TAU * note(n) * T(.9))) for n in (50, 56, 62)) * env(T(.9), .005, .22), .35), (.16, sum(np.sign(np.sin(TAU * note(n) * T(.9))) for n in (53, 59, 65)) * env(T(.9), .005, .3), .35), (0, filt(nz(1.0), 1500) * (T(1.0)) ** 2, .7)), 1.2, .3), .75)
for i, n in enumerate((69, 74, 78)):
    save(f'chime{i}', verb(bell(note(n), 2.2, .7), 2.5, .5), .6)
t = T(.6); save('dodge', filt(nz(.6), 500, 4000) * np.sin(np.pi * np.clip(t / .3, 0, 1)) ** 2, .4)
# ── ambience, 16 s seamless loops ──
D = 16; fade = np.concatenate([np.linspace(0, 1, SR), np.ones((D - 1) * SR), np.linspace(1, 0, SR)]); n17 = lambda lo, hi: np.stack([filt(nz(D + 1), lo, hi) for _ in range(2)]) * fade; tt = T(D + 1); slow = lambda p, k: 1 + k * np.sin(TAU * tt * p / D)


def chirps(n, f0, f1, dur, trill, v, seed):
    r = np.random.RandomState(seed); out = np.zeros((2, (D + 1) * SR))
    for _ in range(n):
        at = r.uniform(0, D - 2.5); f = r.uniform(f0, f1); pan = r.uniform(.15, .85); reps = r.randint(2, 7); shape = r.randint(3)
        for j in range(reps):
            q = T(dur * r.uniform(.8, 1.2)); u = q / q[-1]; g = f * (1 + (.25 * u if shape == 0 else -.3 * u if shape == 1 else .15 * np.sin(u * 9)) + .04 * np.sin(TAU * trill * q)); x = np.sin(sweep(g)) * np.sin(np.pi * u) ** 1.5 * v * r.uniform(.5, 1); i = int((at + j * dur * 1.6) * SR); out[0, i:i + len(x)] += x * (1 - pan); out[1, i:i + len(x)] += x * pan
    return out


save('amb_forest', verb(n17(300, 1300) * slow(2, .4) * .25 + chirps(16, 2300, 4600, .11, 30, .28, 3) + chirps(5, 1100, 1600, .24, 6, .22, 4), 1.4, .35), .5, True, D); save('amb_night', verb(n17(150, 700) * slow(1, .3) * .22 + np.stack([np.sin(TAU * f * tt) * (np.sin(TAU * tt * 22) > 0) * (np.sin(TAU * tt * p / D) > .1) for f, p in ((4100, 24), (4650, 32))]) * fade * .06 + chirps(4, 420, 560, .5, 5, .3, 8), 1.6, .4), .45, True, D)
save('amb_fen', verb(n17(120, 600) * .25 + chirps(22, 240, 420, .16, 24, .35, 12) + chirps(10, 900, 1500, .05, 0, .25, 13), 2, .5), .45, True, D); save('amb_water', n17(250, 2800) * slow(3, .15), .5, True, D); save('amb_rain', n17(1200, 9000) * .8 + n17(150, 700) * .4, .5, True, D); save('amb_crag', verb(n17(180, 620) * slow(3, .6) * slow(5, .3), 2, .4), .5, True, D)
# ── music ──


def inst(kind, f, d):
    t = T(d + .5); g = np.clip((d + .5 - t) / .5, 0, 1)
    if kind == 'harp': return sum(np.sin(TAU * f * k * t * (1 + .0004 * k * k)) / k ** 1.3 * np.exp(-t * (1.6 + 1.1 * k)) for k in range(1, 9)) * np.clip(t / .003, 0, 1) * g
    if kind == 'pad': return sum(np.sin(TAU * f * m * t + p) for m, p in ((1, 0), (1.004, 1), (.996, 2), (2.003, 3))) * np.clip(t / min(.9, d * .4), 0, 1) * g * .3
    if kind == 'flute':
        v = 1 + .006 * np.sin(TAU * 5.2 * t) * np.clip(t * 2 - .4, 0, 1); ph = sweep(f * v); return (np.sin(ph) + .28 * np.sin(2 * ph) + .10 * np.sin(3 * ph) + .06 * filt(rng.normal(size=len(t)), f, f * 4)) * np.clip(t / .06, 0, 1) * np.clip((d + .12 - t) / .15, 0, 1)
    if kind == 'str':
        ph = sweep(f * (1 + .004 * np.sin(TAU * 5.5 * t))); return sum(np.sin(k * ph + k) / k for k in range(1, 12)) * np.clip(t / .03, 0, 1) * np.clip((d + .08 - t) / .12, 0, 1) * .6
    if kind == 'brass':
        ph = sweep(f * np.ones_like(t)); e = np.clip(t / .05, 0, 1); return sum(np.sin(k * ph) / k * e ** (k * .5) * np.exp(-(k - 1) * .12) for k in range(1, 14)) * np.clip((d + .06 - t) / .1, 0, 1) * .6
    if kind == 'bass': return (np.sin(TAU * f * t) + .5 * np.sin(TAU * 2 * f * t) + .2 * np.sin(TAU * 3 * f * t)) * np.exp(-t * 1.2) * np.clip(t / .008, 0, 1) * g
    if kind == 'bell': return bell(f, d + .5, 1)


def drum(k):
    if k == 'k': t = T(.35); return np.sin(sweep(150 * np.exp(-t * 26) + 46)) * env(t, .001, .11) * 1.6
    if k == 's': t = T(.25); return filt(nz(.25), 900, 7000) * env(t, .001, .06) + .5 * np.sin(sweep(190 * np.exp(-t * 8))) * env(t, .001, .05)
    if k == 'h': t = T(.08); return filt(nz(.08), 6000) * env(t, .001, .018) * .5
    if k == 't': t = T(.6); return np.sin(sweep(95 * np.exp(-t * 5) + 32)) * env(t, .002, .2) * 1.5 + .3 * filt(nz(.6), 100, 900) * env(t, .001, .04)


class Song:
    def __init__(s, bpm, bars, beats=4): s.b = 60 / bpm; s.L = bars * beats * s.b; s.x = np.zeros((2, int((s.L + 4) * SR))); s.beats = beats
    def put(s, x, at, v, pan=.5): i = int(at * s.b * SR); n = min(len(x), s.x.shape[1] - i); s.x[0, i:i + n] += x[:n] * v * (1 - pan) * 1.4; s.x[1, i:i + n] += x[:n] * v * pan * 1.4
    def play(s, k, m, at, d, v=.3, pan=.5): s.put(inst(k, note(m), d * s.b), at, v, pan)
    def line(s, k, at, text, v=.3, pan=.5, tr=0):
        for w in text.split():
            m, d = w.split(':'); d = float(d)
            if m != '-': s.play(k, int(m) + tr, at, d, v, pan)
            at += d
    def save(s, name, vol=.7, room=2.2, wet=.35): save(name, verb(s.x, room, wet, 4500), vol, True, s.L)


CH = {'D': (50, 57, 62, 66), 'G': (43, 55, 62, 67), 'A': (45, 57, 61, 64), 'Bm': (47, 54, 62, 66), 'Em': (40, 55, 59, 64), 'F#m': (42, 54, 57, 61), 'Gm': (43, 55, 58, 62), 'E': (40, 56, 59, 64)}
s = Song(84, 24)  # exploration: open fifths, harp, a walking tune
for bar, c in enumerate('D D G G Bm A G A D F#m G D Em G A A Bm G D A Em G A D'.split()):
    r = CH[c]; [s.play('pad', n + 12 * (i == 0), bar * 4, 4, .16, .3 + .13 * i) for i, n in enumerate(r)]; s.play('bass', r[0] - (12 if r[0] > 45 else 0), bar * 4, 3.5, .34); [s.play('harp', (r[1], r[2], r[3], r[1] + 12, r[3], r[2], r[1] + 12, r[3])[i] + 12, bar * 4 + i * .5, 1.2, .20 + .05 * (i == 0), .25 + .06 * i) for i in range(8) if not (bar < 2 and i % 2)]
s.line('flute', 8, '78:1.5 76:.5 74:2 71:1 74:1 76:2 78:1.5 79:.5 81:2 76:3 -:1 74:1.5 76:.5 78:2 79:1 78:1 74:2 73:1.5 76:.5 81:1.5 78:.5 79:2 74:2 76:4', .20, .6); s.line('flute', 48, '81:1 83:1 78:2 79:1.5 78:.5 76:2 74:3 73:1 74:1 76:1 78:1 81:1 83:2 81:1 79:1 78:2 76:2 74:1 76:1 71:2 73:2 76:2', .22, .6); s.line('bell', 48, '86:4 83:4 78:4 81:4 86:4 83:4 81:4 85:4', .06, .3); s.line('str', 64, '66:4 67:4 66:4 64:4 67:4 71:4 73:4 74:4', .07, .35); s.save('mus_explore', .6)
s = Song(66, 16)  # title: slow, wide
for bar, c in enumerate('D Bm G A D F#m G A Bm G D A Em G A D'.split()):
    r = CH[c]; [s.play('pad', n + 12 * (i == 0), bar * 4, 4, .20, .3 + .13 * i) for i, n in enumerate(r)]; s.play('bass', r[0] - (12 if r[0] > 45 else 0), bar * 4, 4, .3); [s.play('harp', (r[0] + 12, r[1] + 12, r[2] + 12, r[3] + 12)[i] + (12 if bar % 2 else 0), bar * 4 + i * .75, 2, .22, .25 + .15 * i) for i in range(4)]
s.line('flute', 16, '74:3 76:1 78:3 81:1 79:2 78:2 76:4 78:3 74:1 71:3 74:1 78:2 76:2 73:4 71:2 74:2 79:3 78:1 76:4 74:4', .22, .55); s.line('str', 32, '62:4 59:4 62:4 61:4 64:4 67:4 64:4 66:4', .10, .4); s.line('bell', 0, '86:4 90:4 86:4 88:4', .08, .7); s.save('mus_title', .6, 3, .45)
s = Song(148, 24); M = {'Dm': (38, 50, 53, 57), 'Bb': (34, 50, 53, 58), 'C': (36, 48, 52, 55), 'A7': (33, 49, 52, 55), 'Gm': (31, 50, 55, 58), 'F': (41, 48, 53, 57)}  # battle: galloping strings, taiko, brass theme
for bar, c in enumerate('Dm Dm Bb C Dm Dm Gm A7 Dm Bb F C Gm Dm Bb A7 Bb C Dm Dm Bb C A7 A7'.split()):
    r = M[c]; b = bar * 4; [s.play('bass', r[0] + (12 if i % 4 == 3 else 0) + 0, b + i * .5, .45, .42) for i in range(8)]; [s.play('str', (r[1], r[2], r[3], r[2])[i % 4] + 12, b + i * .5, .22, .16 + .05 * (i % 4 == 0), .3 + .4 * (i % 2)) for i in range(8)]; [s.play('pad', n + 12, b, 4, .08, .5) for n in r[1:]]
    for k, at in (('k', (0, 1.5, 2, 3.5)), ('s', (1, 3)), ('h', tuple(i * .5 for i in range(8))), ('t', (0, .75, 2.5) if bar % 2 else (0, 2.75, 3.25, 3.5))):
        [s.put(drum(k), b + a, {'k': .5, 's': .28, 'h': .14, 't': .42}[k], {'h': .7, 't': .35}.get(k, .5)) for a in at]
s.line('brass', 0, '62:1.5 65:.5 69:2 67:1 65:1 64:1 60:1 62:1.5 65:.5 70:2 69:1 67:.5 65:.5 64:2 62:1.5 65:.5 69:1 74:1 72:2 69:1 65:1 67:1 70:1 74:2 73:2 69:2', .20, .55); s.line('brass', 32, '74:1.5 72:.5 69:2 70:1 69:1 65:2 69:1.5 67:.5 65:1 60:1 64:2 67:2 70:1 69:.5 67:.5 65:1 62:1 69:1 74:1 74:1.5 76:.5 77:2 76:1 74:1 73:2', .22, .5); s.line('str', 64, '74:2 77:2 76:2 79:2 81:3 77:1 74:4 77:2 74:2 79:2 76:2 81:4 85:4', .20, .45); s.line('brass', 64, '62:4 60:4 65:4 62:4 62:4 64:4 69:4 69:4', .12, .6); s.save('mus_battle', .62, 1.3, .22)
s = Song(120, 4); [s.line(k, 0, l, v, p) for k, l, v, p in (('brass', '62:.5 62:.5 62:.5 66:1 64:.5 66:.5 69:2.5 71:1 69:1 74:4', .22, .5), ('str', '50:2 57:2 55:2 57:2 62:4', .2, .4), ('harp', '74:.5 78:.5 81:.5 86:.5 83:.5 81:.5 78:.5 74:.5 79:.5 83:.5 81:.5 85:.5 86:2', .25, .6), ('bass', '38:2 45:2 43:2 45:2 38:4', .35, .5))]; save('mus_victory', verb(s.x[:, :int(9 * SR)], 1.8, .35), .6, True)
print('EXPORT audio', len(os.listdir(OUT)))
