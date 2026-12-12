# Animating the bears

## Where things are (grobegamesdotcom repo)

| Path | What |
|---|---|
| `bears-splash/bears.js` | The player, one module: `createBears(canvas, options)` gives `play`, `pause`, `resume`, `wave` and `renderAt(t)`, which draws the frame for time t, so recording is exact. Options are listed at the top of the file. Use this for anything new; don't copy the drawing code. |
| `bears-splash/index.html` | The player full window, with URL options. `window.SPLASH` is the player, for the recorder. |
| `bears-splash/rig/` | The bears cut into parts (WebP) plus `rig.js`/`rig.json`, which hold each part's position, pivot, layer order and face data. |
| `bears-splash/parts/` | The logo letters, "GAMES" and the tagline pill, cut from the logo and cleaned by `build/clean_logo.py` (the paws hid the tops of the G and E). |
| `bears-splash/build/record.js` | Records videos, a GIF or still frames with Playwright and ffmpeg. |
| `bears-splash/build/rig/build_rig.sh` | Rebuilds `rig/` from the original art in this skill (`stageA` → `stageB` → `msarm` → `stageC`). |

Page options (add to the URL): `?loop`, `?idle`, `?bg=none` (transparent), `?calm` (less motion), `?nologo`,
`?record`, `?caption=TEXT` (not used: the owner prefers the word logo to a text line).

**The story and the idle.** The story runs 11.2 s. After it, the bears idle forever in a 14 s cycle
(`IDLE`, `idleState`): looks at each other with a shared giggle, glances to the side, a look down at the
logo, a head tilt, blinks, breathing, and one closed-mouth smile each (`hush`, at different times; the
mouth swaps in about 0.14 s, since a slower crossfade shows a double mouth). The cycle starts from the story's last frame and loops without a
seam, so it records as a loop (`record.js --idle`). Keep every idle event inside the cycle, and keep
anything that repeats (breathing, twinkles, the logo's shine, the background) at a whole number of
repeats per cycle. The closed-mouth patch (`stageC.py`) covers the whole mouth opening, holes filled: the
tongue's light highlights fail its colour test, and when they were left out they bled pink into the fill
(a pink smudge under the closed mouth, fixed December 2026).

**Where it's used.** The grobegames.com homepage hero (the story, then the idle; tap to wave; the logo
picture for reduced motion and no JavaScript) and Silly Retro Arcade's 4-second intro (3.2–8.4 s of
the story at 1.3× speed, tap to skip; a copy of `bears.js` and the parts lives in that repo's `src/intro/`).

The word logo sits **under** the bears' feet (`LOGO_M`, `LOGO_TOP`). Its letters hop up into place
one by one, so they never fall across the bears, and the bears glance down at them.

Recording:
```bash
node bears-splash/build/record.js                                   # post, reel, wide MP4s + GIF into bears-splash/video/
node bears-splash/build/record.js --stills 2.5,4.0 --only post --out DIR   # check frames first
node bears-splash/build/record.js --only post --until 6 --query nologo --out DIR   # short test clip
node bears-splash/build/record.js --idle                            # the idle as seamless loops
```
Formats: post 1080×1350, reel 1080×1920, wide 1920×1080, GIF 540×675.

## How the rig is built

- **Body**: from `waving-hello.jpg`. The background comes off with a color key plus a flood fill,
  then the two bears are split apart at the point where they touch.
- **Arms**: each arm is one of two drawings, swapped mid-swing:
  - lowered: the hanging arm from the model sheet, scaled about 1.3× and color-matched
  - raised: the waving arm from `waving-hello.jpg`

  The inner arm is the outer arm, mirrored. For the high five, the raised paw is mirrored onto the
  inner shoulder.
- **Shoulders**: the torso is cut along the lowered sleeve's own outer edge, so the shoulder slopes
  from the neck into the arm. The top of the lowered sleeve fades softly into the hoodie (an outlined
  copy, `*-arm-out-x`, fades in once the arm lifts off the body). A raised arm needs the art's fuller
  shoulder, so `*-shoulder-up` appears in the last frames of the lift.
- **Lifting arm**: the drawn lowered arm tapers to a point at the top (it tucks under the hoodie),
  so it is only used near rest. From 15° out, the rig swaps in `*-arm-out-f`. That piece's upper arm
  keeps its full width up to a rounded shoulder, warped from the sleeve's own fabric, and it pivots
  at the centre of that shoulder. The swap takes one frame, because a crossfade shows the new
  shoulder as a see-through ghost. The raised drawing then comes in 50° low.
- **Waving paw**: the raised paw is its own part (`*-paw-up`), cut off at the top of the cuff and
  pivoting at the wrist. Its base runs on down, hidden under the cuff, so tipping it never opens a
  gap.
- **Raised arm swung part-way down**: the art's raised-arm shoulder stays on the whole time the raised
  drawing is used, so the sleeve always meets the body.
  - Near rest it's the full `*-shoulder-up`, and the sleeve's soft root melts into it.
  - Beyond 6°, `*-shoulder-up-t` takes over. It is trimmed along the drawn shoulder line, losing the
    hood-rim point and straight cut, and has a small rounded joint of sleeve fabric round the pivot.
  - The sleeve beyond 6° is `*-arm-up-s`: soft at the root below the pivot (that part only moves into
    the body), solid above it (that part moves out over the background).
- **Hidden areas**: the torso sides under the arms are rebuilt by mirroring the clean side, then
  given proper outlines. The legs are extended up under the hoodie so stepping never shows a gap.
- **Face**:
  - Eye whites with separate iris layers clipped to each eye, which slide for glances.
  - Lids drawn live with soft edges. A closed "u" shape is a blink; a "∩" shape is laughing.
  - A closed-mouth muzzle patch plus a drawn mouth line goes from a straight face to a smile, then
    crossfades to the original open smile.
- **Panda's eyes**: keep the original **blue**. The rig has an `iris_recolor` switch in
  `stageC.py`, and it stays off.

## Lessons learned

1. **Start from full-body art of the bears on their own.** Version 1 was cut from the logo art,
   where the letters hide the arms. Without the logo, the arms looked cut off and bent at the
   shoulder.
2. **Never mirror a whole bear.** The G on the cap and hoodie would read backwards and the faces would
   turn away. Mirror only parts without lettering, like arms.
3. **Hide every seam.** Anything a moving part uncovers needs a believable silhouette with an outline:
   the shoulders, the sides of the body under a raised arm, the hips when a leg steps.
4. **Check stills at key moments** (walk, blink, smile, high five, laugh) zoomed in at 2–3× before
   recording. Then **send the owner a short test clip** before recording all formats.
5. **The arms and shoulders are the bear's outer edge; nothing sticks out past them** (owner
   feedback). A band of hood past the top of the arm, plus the sleeve's hard top edge, read as a
   backpack and its straps, so the shoulder line is the sleeve's own edge. The hips are trimmed to
   the hoodie's width, so no fur bulges past the paws, or past the hoodie side when an arm is up.
6. **Keep every movement natural** (owner feedback). No squash-and-stretch: the bears never grow,
   shrink or "pop" in size. No hops, no sliding feet once they stop, no head jitter. Arms lift out to
   the side, never across the body. Use small leans (2–4°), a gentle chuckle, soft knee dips, slow
   breathing, smiles, blinks and looking around instead.
7. **Papa's chest G stays visible.** His right arm sits slightly wide (`MIRROR_C` 642) and the inside
   of his upper sleeves is slimmed (`crease_trim` in `stageC.py`) so the sleeve doesn't cover the G.
8. **Expressions sell it.** Blinks every few seconds, a glance at each other, a smile that grows and
   a laugh after the high five made the biggest difference.
9. **A wave bends at the wrist, not the shoulder** (owner feedback: "choppiness in the arm during
   the wave"). Swinging the whole stiff arm looked choppy. Now the paw rocks about 13° at the wrist,
   1.6 times a second, and the arm sways only 1–2°. Keep the raised paws inside the frame:
   - the bears stand a little apart (`HOME` ±105)
   - the framing is wider (`FOCUS`)
   - check the palms still meet at the high five (`palmsAt`)
10. **Arms keep their thickness at every angle** (owner feedback: "the arms at the elbows get too
   thin when raising"). A drawing made for one pose can't simply be rotated far from it. Rotated
   45–70°, the hanging arm's pointed top read as a thin cone. Build a variant for the far poses with
   a full-width upper arm and a ball-joint shoulder, and pivot at the joint's centre.
11. **An arm must never look detached** (owner feedback: "his arm briefly appears disconnected"). When
   a joint opens, check for:
   - a straight seam where a cut edge sits over the body
   - a thin V opening between the sleeve's outline and the shoulder line
   - see-through specks where a soft edge leaves the body

   Fill the joint with a rounded piece of the same fabric centred on the pivot, and keep the shoulder
   piece on for the whole move.
12. **Step through the arm frame by frame at 2×**, both lifting and lowering. Look for stray bits of
   the original drawing riding along with a part: a hood-rim nub (`up_clip`), a sliver of paw outline
   in the shoulder cap. Also look for decorations that land beside a paw and read as a glitch, such
   as the background twinkles.
13. **Look at logo pieces on a colored background before using them.** The letters cut from the
   logo-with-bears art had paw smudges on the G and E, white in the letter holes and stray outline
   specks. Above the bears these were half hidden, but as a standalone logo they stood out. Render
   them on green or lavender at 2–4× to find them.

## Ideas this rig can do next

Walking in and out, waving, high fives, pointing at something (reuse the raised arm),
celebrating a game launch with the burst effect, a new cut of the story for another app's intro (`play({ from, to, speed })`).
For poses the art doesn't cover, such as sitting or turning around, generate matching art first (see
`image-prompts.md`) and add it to the rig the same way.
