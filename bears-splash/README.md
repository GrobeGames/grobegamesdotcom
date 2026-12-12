# Grobe Bears splash animation (v2)

Papa Bear and Panda Cub walk in, notice each other, smile and give each other
a high five, then laugh. Next, the GROBE GAMES word logo hops into place under
their feet, one letter at a time, with GAMES and the "Play More. Grin More."
pill after it. The bears glance down at it, then wave at the viewer. The story
runs about 11 seconds.

After the story the bears idle for as long as the page is open. They look at
each other and share a giggle, glance off to the side, admire the logo, tilt a
head, blink and breathe, and each rests in a closed-mouth smile for a moment.
The idle is a 14-second cycle that picks up from the
story's last frame and loops without a seam.

It's a cut-out ("paper puppet") animation of the bears' own artwork, drawn on a
`<canvas>`. It uses no video file and no animation library. The bears blink,
glance, smile and laugh. Their arms keep their full width and stay attached
at every angle.

| File | What it is |
|---|---|
| `bears.js` | The player: the whole animation as one module, used by this page, the homepage hero and Silly Retro Arcade's intro (which keeps a copy in its `src/intro/`). How to use it is at the top of the file. |
| `index.html` | The animation full window. Open it in a browser and tap to replay. |
| `rig/*.webp` | The bears, cut into 34 parts: torso, head, eyes, irises, mouth, legs, arms lowered and raised, and the waving paw. They come to about 280 KB. |
| `rig/rig.js`, `rig/rig.json` | Where each part sits, its pivot point, its stacking order, and the face geometry used for blinks, glances and expressions. |
| `parts/letter-*`, `parts/games.*`, `parts/pill.*` | The word logo in pieces (`.webp` for the page, `.png` lossless), about 140 KB. |
| `parts/high-five.*` | The "HIGH FIVE!" shout as a picture, so the player needs no web font. |
| `parts/brown-*`, `parts/panda-*` | v1 bear parts cut from the logo. v2 doesn't use them. |
| `video/grobe-bears-*` | The story: a 4:5 feed post, a 9:16 reel or story, a 16:9 wide version, and a 540×675 GIF. |
| `video/grobe-bears-idle-loop-*` | The idle as seamless 14-second loops: 4:5, 16:9 and a GIF. Set them to repeat. |
| `build/rig/build_rig.sh` | Rebuilds `rig/` from the raw art in `.claude/skills/grobe-bears/art/reference/` (the waving-hello picture plus the model sheets for the lowered arms). |
| `build/extract_parts.py` | Cuts the logo-with-bears art (`grobe-bears-logo.png`) into the v1 parts and the logo letters. |
| `build/clean_logo.py` | Cleans up the letters so the word logo can stand on its own. It rebuilds the tops of the G and E that the bears' paws hid, makes the letter holes see-through, and removes leftover specks. |
| `build/bake_shout.js` | Draws the "HIGH FIVE!" picture in the Nunito font. |
| `build/record.js` | Renders the page frame by frame into the videos. |

## Page options

Add these to the URL:

- `?loop`: play the story forever. It fades out and starts again.
- `?idle`: skip the story and start in the idle.
- `?bg=none`: transparent background, for layering over something else.
- `?nologo`: just the bears, with no word logo.
- `?calm`: the background stays still. The GIF uses this.
- `?caption=TEXT`: a small line of text under everything at the end. The videos don't use it.

Visitors who have reduced motion turned on in their system settings see a single still frame: the bears waving above the logo.

## Rebuilding

Run these from the repo root. They need Python 3 with Pillow, numpy, scipy and opencv-python-headless, and for recording, Playwright with Chromium plus ffmpeg.

```bash
bash bears-splash/build/rig/build_rig.sh
```

```bash
python3 bears-splash/build/extract_parts.py && python3 bears-splash/build/clean_logo.py bears-splash/parts bears-splash/parts
```

```bash
node bears-splash/build/record.js
```

```bash
node bears-splash/build/record.js --idle
```

```bash
node bears-splash/build/record.js --stills 3,7.9 --only post
```

The first command rebuilds the bear parts. The second re-cuts the logo pieces and cleans them; run `clean_logo.py` straight after `extract_parts.py`. The third re-records the story's videos and GIF, the fourth the idle loops. The last renders a few PNG stills, for checking (the idle starts at 11.2 s).

## Where it's used

- **The grobegames.com homepage hero** (`/index.html`). The story plays once, then the bears idle; tapping them makes them wave. It stops drawing while the hero is scrolled out of view. Visitors with reduced motion turned on, and browsers without JavaScript, see the logo picture (`grobe-bears-logo.png`) instead.
- **Silly Retro Arcade's intro.** A 4-second cut (3.2 s to 8.4 s of the story, played 1.3 times as fast) before the mall, tap to skip. It lives in that game's own repository; copy `bears.js` and the parts there when they change here.
