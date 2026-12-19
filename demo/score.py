# Copyright 2026 Varun Chopra
# SPDX-License-Identifier: Apache-2.0
"""Mixes the score: the music track, three soft ticks where the attacks turn harmless and one for the
click, at -15 LUFS with peaks under -1 dBTP. Usage: python3 demo/score.py MUSIC.mp3 OUT.wav"""
import os, subprocess, sys
import numpy as np

src, out = sys.argv[1], sys.argv[2]
RATE, END = 48000, 24.0
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '2', '-ar', str(RATE), '-f', 'f32le', '-'],
                     capture_output=True, check=True).stdout
music = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
n = int(END * RATE)
mix = np.zeros((n, 2), np.float32)
m = music[:n]; mix[:len(m)] = m
fade = int(1.2 * RATE)  # the track's own tail ends near 23.4 s; close it gently by 24 s
mix[n - fade:] *= np.linspace(1, 0, fade)[:, None] ** 2

def tick(at, freq, gain, pan):
    """A short sine blip with a fast attack, panned left (-1) to right (1)."""
    k = np.arange(int(.09 * RATE)) / RATE
    env = np.minimum(k / .002, 1) * np.exp(-k / .018)
    s = (np.sin(2 * np.pi * freq * k) + .3 * np.sin(2 * np.pi * freq * 2 * k)) * env * gain
    i = int(at * RATE)
    mix[i:i + len(s), 0] += s * (1 - pan) / 2 * 1.4
    mix[i:i + len(s), 1] += s * (1 + pan) / 2 * 1.4

for at, f, pan in [(4.99, 1320, -.3), (5.49, 1480, 0), (5.99, 1660, .3)]:
    tick(at, f, .16, pan)   # each attack turns harmless
tick(9.99, 2200, .10, -.2)  # the click on a link that goes nowhere

tmp = out + '.raw.wav'
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-',
                tmp], input=mix.astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-af', 'loudnorm=I=-15:TP=-2:LRA=11',
                '-ar', str(RATE), out], check=True)
os.remove(tmp)
print(out)
