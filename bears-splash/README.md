# Grobe Bears splash animation (prototype)

The brown bear and the panda from `grobe-bears-logo.png` walk in, high-five,
hop back to their spots, and the GROBE GAMES logo drops in around them. It's
about 8.6 seconds long. It's a cut-out ("paper puppet") animation of the real
logo art, drawn on a `<canvas>`. There's no video file and no animation library.

| File | What it is |
|---|---|
| `index.html` | The animation. Open it in a browser and tap it to replay. |
| `parts/*.webp` | The logo cut into 19 parts (bodies, arms, legs, letters). The page loads these, about 256 KB in total. |
| `parts/*.png` | Lossless copies of the same parts, for game engines or editors. |
| `parts/parts.json`, `parts/parts.js` | Where each part sits, its pivot point, and its stacking order. |
| `video/*.mp4`, `video/*.gif` | Recordings: 4:5 feed post, 9:16 reel/story, 16:9 wide, and a 540×675 GIF. |
| `build/extract_parts.py` | Cuts the logo into the parts. |
| `build/record.js` | Renders the page frame by frame into the videos. |

## Page options

Add these to the URL:

- `?loop`: play forever. It fades out and starts again.
- `?bg=none`: transparent background, for layering over something else.
- `?caption=grobegames.com`: adds a small line under the logo at the end.
- `?calm`: the background stays still.

Visitors who ask their system for reduced motion see the finished logo as a still image.

## Rebuilding

Run these from the repo root.

```bash
pip install Pillow numpy opencv-python-headless
python3 bears-splash/build/extract_parts.py     # re-cut the parts from the logo
node bears-splash/build/record.js               # re-record the videos (needs Playwright and ffmpeg)
node bears-splash/build/record.js --stills 3,7  # or just a few PNG stills, for checking
```

## Known limits of using the flat logo

- The hoodie areas the big G and E cover had to be invented, along with the
  tops of the letters under the paws. They look fine in motion but are soft up close.
- The brown bear's raised arm is bent at the elbow. That makes the high-five
  more of a paw bump, and the burst and the "HIGH FIVE!" text sell it.
- The bears can only bob, lean, step and lift their arms a little. They can't
  turn around or swing their arms freely.

All three go away with rig-ready art. That means each bear standing, facing
mostly forward, arms slightly away from the body, nothing overlapping, on a
transparent background. Arms and legs as separate layers would be even better.
