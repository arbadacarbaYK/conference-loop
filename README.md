# Noderunners conference loop

16:9 looping backdrop for **Noderunners Conference** — between speakers, on the hall screen.

Orange is the real Noderunners wordmark color (`#FD6D00`), not a washed Bitcoin-orange on black. Black circuit traces and white packets sit on that field: a living node mesh, Koepel-style rings, PCB runs that end in nodes, planes that breathe.

![Still from the loop](dist/noderunners-still.png)

**Repo:** https://github.com/arbadacarbaYK/conference-loop

**Download the video:** [dist/interval-16x9.mp4](https://github.com/arbadacarbaYK/conference-loop/raw/main/dist/interval-16x9.mp4)

**Live fullscreen (browser):** https://arbadacarbayk.github.io/conference-loop/

## On stage

`dist/interval-16x9.mp4`

- 1920×1080
- 30 fps
- 16 seconds, seamless loop
- H.264, no audio

Send as a **file / document**, not as an in-chat video. Telegram and Signal recompress “video” messages and can flatten the orange.

### Playback

- **VLC:** press `L` (loop)
- **mpv:** `mpv --loop dist/interval-16x9.mp4`
- **OBS / vMix / QLab:** media source, loop on
- **Browser:** open `index.html`, click or press `F` for fullscreen

Still for a slide: `dist/noderunners-still.png`.

## Voor Truus

Achtergrond voor tussen de sprekers, Noderunners-oranje:

- 16:9 Full HD
- Het echte logo-oranje, zwart circuit, witte pulses
- Nodes en lijnen die morphen, naadloze loop

VLC: loop aan. Of `index.html` fullscreen.

## Regenerate

Python 3 + cairo (`python3-cairo`) + `ffmpeg`.

```bash
python3 render.py --preview
python3 render.py
python3 render.py --width 3840 --height 2160 --out dist/interval-4k.mp4
```
