"""Build the Reel soundtracks: our own robot jingle, one per call.

Run once (needs numpy, ffmpeg and espeak-ng); the results are committed in audio/
so the daily job doesn't need to make them again.

    python tools/make_audio.py

The timing matches the Reel in skireport/render.py: verdict slams in at 0.22s,
cover at 1.4s, a mountain every 1.7s from 3.8s, call to action at 12.3s, 14.7s total.
"""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 44100
TOTAL = 14.7
BPM = 120
BEAT = 60 / BPM
OUT = Path(__file__).resolve().parent.parent / "audio"
SCENE_CUTS = [1.4, 3.8] + [3.8 + 1.7 * k for k in range(1, 6)]   # cover, each mountain, CTA (12.3)

# Per call: key (semitones from A), scale, mood.
STYLE = {
    "go":    {"root": 3,  "scale": [0, 2, 4, 7, 9],   "chords": [[0, 4, 7], [5, 9, 12], [7, 11, 14], [5, 9, 12]], "word": "Go!",      "bright": 1.0, "hats": 2},
    "maybe": {"root": 5,  "scale": [0, 2, 5, 7, 10],  "chords": [[0, 4, 7], [10, 14, 17], [5, 9, 12], [0, 4, 7]],  "word": "Maybe.",   "bright": .8,  "hats": 2},
    "skip":  {"root": 0,  "scale": [0, 3, 5, 7, 10],  "chords": [[0, 3, 7], [8, 12, 15], [3, 7, 10], [10, 14, 17]], "word": "Skip.",   "bright": .55, "hats": 1},
    "storm": {"root": 3,  "scale": [0, 2, 4, 7, 9],   "chords": [[0, 4, 7], [9, 12, 16], [5, 9, 12], [7, 11, 14]],  "word": "Powder alert! Go!", "bright": 1.2, "hats": 4},
}


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def hz(semi, octave=0):
    return 220.0 * 2 ** ((semi + 12 * octave) / 12)


def env(n, a=.005, r=.15):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def add(buf, sig, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def saw(f, t):
    return 2 * ((f * t) % 1) - 1


def square(f, t, duty=.5):
    return np.where((f * t) % 1 < duty, 1.0, -1.0)


def kick(len_s=.35):
    t = t_axis(len_s)
    f = 50 + 110 * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def clap(len_s=.22, rng=np.random.default_rng(1)):
    t = t_axis(len_s)
    n = rng.standard_normal(len(t))
    n = n - np.concatenate([[0], n[:-1]]) * .6  # brighten
    return n * np.exp(-t * 22) * .5


def hat(len_s=.05, rng=np.random.default_rng(2)):
    t = t_axis(len_s)
    n = rng.standard_normal(len(t))
    n = n - np.concatenate([[0], n[:-1]])
    return n * np.exp(-t * 90) * .18


def pluck(f, len_s=.25, bright=1.0):
    t = t_axis(len_s)
    s = .6 * square(f, t, .25) + .4 * saw(f * 2.005, t) * bright
    return s * env(len(t), .002, .09)


def pad(freqs, len_s):
    t = t_axis(len_s)
    s = sum(saw(f, t) + saw(f * 1.004, t) for f in freqs) / (2 * len(freqs))
    # simple one-pole lowpass
    out = np.empty_like(s); acc = 0.0; a = .08
    for i, x in enumerate(s):
        acc += a * (x - acc); out[i] = acc
    fade = np.minimum(1, t / .08) * np.minimum(1, (len_s - t) / .15)
    return out * fade


def whoosh(len_s=.35, rng=np.random.default_rng(3)):
    t = t_axis(len_s)
    n = rng.standard_normal(len(t))
    out = np.empty_like(n); acc = 0.0
    for i, x in enumerate(n):
        a = .02 + .3 * (i / len(n))
        acc += a * (x - acc); out[i] = acc
    return out * np.sin(np.pi * t / len_s) ** 2 * .6


def zip_up(len_s=.22):
    t = t_axis(len_s)
    f = 200 * 2 ** (t / len_s * 3)
    return square(1, np.cumsum(f) / SR, .3) * (t / len_s) * .25


def robot_voice(text, pitch=30, speed=150):
    """espeak-ng voice, then ring-modulated and crushed so it sounds like the robot."""
    with tempfile.TemporaryDirectory() as d:
        raw = Path(d) / "v.wav"
        subprocess.run(["espeak-ng", "-v", "en-us+m3", "-p", str(pitch), "-s", str(speed), "-a", "180",
                        "-w", str(raw), text], check=True)
        res = Path(d) / "r.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-ar", str(SR), "-ac", "1", str(res)], check=True)
        with wave.open(str(res)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    t = np.arange(len(x)) / SR
    x = x * (.55 + .45 * np.sin(2 * np.pi * 70 * t))          # ring mod = robot
    x = np.round(x * 24) / 24                                  # light bitcrush
    # tiny slap echo
    d = int(.06 * SR)
    y = x.copy(); y[d:] += .35 * x[:-d]
    return y / (np.abs(y).max() + 1e-9) * .9


def build(name):
    s = STYLE[name]
    n = int(TOTAL * SR)
    drums = np.zeros(n); music = np.zeros(n); fx = np.zeros(n); vox = np.zeros(n)
    root = s["root"]

    # 0.00 zip, 0.22 slam (kick + chord stab), voice on the slam
    add(fx, zip_up(), 0.0)
    add(drums, kick(.5) * 1.2, .22)
    add(music, sum(pluck(hz(root + c, 0), .6, s["bright"]) for c in s["chords"][0]) * .5, .22)
    add(music, pad([hz(root + c, -1) for c in s["chords"][0]], 1.1) * .5, .22)
    add(vox, robot_voice(s["word"]), .24)

    # groove from 1.4s to the end
    start = 1.4
    nbeats = int((TOTAL - start) / BEAT)
    for b in range(nbeats):
        at = start + b * BEAT
        bar = b // 4
        chord = s["chords"][bar % 4]
        if b % 2 == 0 or (name == "storm" and b % 4 == 3):
            add(drums, kick(), at)
        if b % 2 == 1:
            add(drums, clap(), at)
        for h in range(s["hats"]):
            add(drums, hat(), at + h * BEAT / s["hats"] + (BEAT / 2 / s["hats"] if s["hats"] == 1 else 0))
        # bass on every beat
        bf = hz(root + chord[0], -2)
        tb = t_axis(BEAT * .9)
        add(music, (np.sin(2 * np.pi * bf * tb) + .3 * square(bf, tb)) * env(len(tb), .005, .25) * .45, at)
        # arpeggio, eighth notes
        for k in range(2):
            note = chord[(b * 2 + k) % 3] + (12 if (b + k) % 5 == 0 else 0)
            add(music, pluck(hz(root + note, 1), .22, s["bright"]) * .22, at + k * BEAT / 2)
        if b % 4 == 0:
            add(music, pad([hz(root + c, 0) for c in chord], BEAT * 4) * .28, at)

    # whoosh into each scene change
    for c in SCENE_CUTS:
        add(fx, whoosh(), c - .3)

    # sign-off: stab + robot asks the app's question
    add(music, sum(pluck(hz(root + c, 1), .5, s["bright"]) for c in s["chords"][0]) * .35, 12.3)
    add(vox, robot_voice("Should I ski today?", pitch=35, speed=160) * .9, 12.45)

    # mix: duck the music under the voice
    vol = np.abs(vox)
    win = int(.05 * SR)
    duck = np.convolve(vol, np.ones(win) / win, mode="same")
    duck = 1 - .55 * np.clip(duck * 6, 0, 1)
    mix = (drums * .8 + music * .9) * duck + fx * .7 + vox * 1.1
    fade = np.minimum(1, (TOTAL - t_axis(TOTAL)[:n]) / .6)
    mix *= fade
    mix = np.tanh(mix * 1.3) * .9                                  # glue + limit
    left = mix + .02 * np.roll(music, 300)
    right = mix + .02 * np.roll(music, 600)
    st = np.stack([left, right], 1)
    st = st / (np.abs(st).max() + 1e-9) * .95
    OUT.mkdir(exist_ok=True)
    wav = OUT / f"{name}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    m4a = OUT / f"{name}.m4a"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", "160k", str(m4a)], check=True)
    wav.unlink()
    print(m4a)


if __name__ == "__main__":
    for name in STYLE:
        build(name)
