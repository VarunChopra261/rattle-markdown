# The demo film

`rattle-markdown-demo.mp4`: 24 seconds, 1920 × 1080 at 60 fps, H.264 with AAC stereo. `preview.gif` is a silent
960-pixel copy at 12 fps, because GitHub plays a GIF on the page but not an MP4 from the repository.

Every HTML line in it is the real output of the verified build, for the input in `post.md` and for the attack
strings in `tests/attacks/cases.json`. The web page in the third scene is drawn by `video.py` from that HTML; it
is not a browser capture. The proof log in the fifth scene is the one in `results/RESULTS.md`.

## Rebuilding it

You need Python 3 with NumPy, OpenCV and Pillow, FFmpeg, the Inter and DejaVu Sans Mono fonts, and `fx.py`
from the cinetic-studio skill (`FX_DIR` below is the folder that holds it).

```sh
python3 demo/score.py MUSIC.mp3 /tmp/score.wav    # adds four soft ticks, sets -15 LUFS
python3 demo/video.py out/markdown /tmp/score.wav FX_DIR demo/rattle-markdown-demo.mp4
python3 demo/video.py out/markdown /tmp/score.wav FX_DIR /tmp/proof.mp4 --proof   # a quick silent preview
ffmpeg -i demo/rattle-markdown-demo.mp4 -vf "fps=12,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" -loop 0 demo/preview.gif
python3 demo/examples.py                          # redraws examples/*.png from examples/*.md and *.html
```

## Music

The music is an original instrumental track made with ElevenLabs Music (model `eleven_music_v2_5`) on
2026-12-19, on a paid plan, so its use follows ElevenLabs' terms. The track itself is not in this repository,
and the Apache-2.0 license of the code doesn't cover it.
