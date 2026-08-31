# Interval — looping conference backdrop

16:9 abstract loop in **Bitcoin orange, black, and white**. Geometric planes and lines morph and fold, then return to the start so it repeats without a cut.

Made as an in-between-speakers screen background for a Bitcoin / Nostr conference.

![Still from the loop](dist/frame-00.png)

**Send this repo:** https://github.com/arbadacarbaYK/conference-loop

**Download the video:** [dist/interval-16x9.mp4](https://github.com/arbadacarbaYK/conference-loop/raw/main/dist/interval-16x9.mp4)

**Live fullscreen loop (browser):** https://arbadacarbayk.github.io/conference-loop/

## What to play on stage

Use this file:

`dist/interval-16x9.mp4`

- 1920×1080
- 30 fps
- 16 seconds, seamless loop
- H.264, no audio

**Send it as a file / document**, not as an in-chat video. Telegram and Signal recompress “video” messages and can break the loop.

### Playback

- **VLC:** Media → Loop, or press `L`
- **mpv:** `mpv --loop dist/interval-16x9.mp4`
- **OBS / vMix / QLab:** add as media source, enable loop
- **Browser (no file needed):** open `index.html`, click the image or press `F` for fullscreen

If the hall desk wants a still for a slide template, use `dist/frame-00.png`.

## Voor Truus

Klaar voor het scherm tussen de sprekers:

- Formaat 16:9 (Full HD)
- Oranje / zwart / wit
- Abstracte vlakken en lijnen die langzaam morphen
- Loopt naadloos door, dus je kunt hem de hele pauze laten staan

Zet in VLC de loop aan. Of open `index.html` fullscreen in Chrome.

## Regenerate

Needs Python 3 with cairo (`python3-cairo`) and `ffmpeg`.

```bash
python3 render.py --preview          # three stills
python3 render.py                    # Full HD mp4
python3 render.py --width 3840 --height 2160 --out dist/interval-4k.mp4
```
