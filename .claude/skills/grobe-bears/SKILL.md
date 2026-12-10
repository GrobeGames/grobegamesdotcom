---
name: grobe-bears
description: Character guide and raw artwork for Papa Bear and Panda Cub, the Grobe Games mascots (a golden-brown bear and a panda in purple "G" hoodies and caps). Use this skill whenever a task involves the Grobe Games bears in any way — generating or editing bear images, choosing existing bear art for an Instagram post, story, website page, app menu, splash screen, sticker or merch, animating the bears, writing captions or lines for them, or checking whether a bear picture is "on-model" — even if the user only says "the bears", "Papa Bear", "Panda Cub", "Panda Bear", "the panda", "our mascots" or "the Grobe bears".
---

# Grobe Bears: Papa Bear & Panda Cub

Grobe Games is a father & daughter game studio making cozy puzzle games for iPhone and iPad.
**Papa Bear** (a golden-brown bear) and **Panda Cub** (a panda) are dad and daughter: they stand for
the father and daughter who started Grobe Games together (owner, December 2026).
They appear on the website, in the games (they wave on the Photon Light Quest menu), on Instagram,
in the animated splash screen, and on merch. People should be able to recognize them right away, so
this skill exists to keep them consistent: same faces, same colors, same outfit, same friendly style.

All the original artwork is bundled in `art/`. Start with `art/contact-sheet.jpg` to see every image
at once, then open the full-size file you need.

## What they look like (canon)

| | Papa Bear | Panda Cub |
|---|---|---|
| Fur | Golden-brown, about `#B77015`, lighter honey highlights; soft visible fur strokes | Warm off-white `#F1EADD` with soft charcoal-black `#36322F` |
| Face | Cream/light-tan muzzle `#F5D27C`, dark brown nose, round ears with tan insides | Black eye patches, black round ears, white muzzle, black nose |
| Body | Cream-tan belly showing below the hoodie; golden paws with darker pads | Black arms, legs and shoulder band (visible at the hoodie neckline); white belly below the hoodie |
| Eyes | **Brown** (warm brown iris, about `#845E36`, white highlight) | **Blue** (blue-gray iris, about `#4E6C7D`, white highlight) |
| Build | Sturdy, upright, friendly; big head, short legs | Same build, same height or slightly smaller |

**Panda Cub's eyes are blue, everywhere.** The owner decided this in December 2026: new art, edits,
animation, stickers and merch all show blue eyes. Most older scene art shows the panda with brown eyes;
before reusing one of those pictures, recolor the panda's eyes to blue (iris about `#4E6C7D`, keep the
white highlight). Never copy brown panda eyes into anything new.

**Shared outfit.** The bears wear matching outfits, and the outfit is the brand:
- A purple pullover hoodie (mid purple about `#7332A1`, shading from `#5E1F96` to `#9B59D0`). It has
  mustard-gold drawstrings with metal tips, a kangaroo pocket, and ribbed cuffs and hem.
- A gold **G** (about `#CF9853` to `#F0C030`) on the chest, usually the wearer's left, which is the
  viewer's right. Some art puts it on the pocket instead.
- A purple baseball cap with a gold **G** on the front, brim forward.

Seasonal art swaps in sweaters, scarves, Santa hats or party hats. When it does, keep a **G** visible,
usually on the cap or hat, and keep purple in the picture.

**Proportions.** Keep them sturdy and huggable but not round. The owner turned down one picture
because the bears looked "a little too rotund". Use `art/reference/waving-hello.jpg` and the two
model sheets as the target body shape.

## Style

Bright, cozy cartoon mascot illustration:
- bold dark outlines (dark brown or deep purple, never pure black on the fur)
- soft painterly shading with visible fur strokes
- big glossy eyes with white highlights
- wide, open, friendly smiles with a pink tongue
- warm lighting, saturated colors and rounded shapes

Scenes are wholesome and homey: the studio desk, the fireside, snowy outdoors, the porch. The bears
are never scary, realistic or aggressive.

## Personality (as the existing art and captions show it)

They are a team. They high-five, brainstorm, play-test, and celebrate holidays together. In the art,
Panda Cub is often the one doing the creative thing, like pointing at the idea board, drawing on the
tablet, throwing the snowball or placing the tree-topper star. Papa Bear is the proud, supportive one:
thinking with a pencil, an arm around Panda Cub, lifting Panda Cub up. Both are warm, upbeat and
encouraging.

**Backstory (from the owner).** Papa Bear is the dad and Panda Cub is the daughter. Together they
represent the dad and daughter who founded Grobe Games, so the warmth between them is the studio's
own story: a parent and kid making games together. Before you add any more lore (catchphrases, ages,
other family members), check with the owner first.

**Pippy the bee** is a separate character, the star of Word Meadow: a fuzzy yellow-and-black bee with
see-through wings. Pippy often appears with the bears but is never a bear. The studio's captions call
Pippy "his".

## Choosing existing art

Full details for every file, including where each was used and what it's best for, are in
`references/art-catalog.md`. Quick picks:

| Need | Use |
|---|---|
| Clean pair, standing, waving (intro, website, animation master) | `art/reference/waving-hello.jpg` |
| Turnarounds (front / ¾ / side / back) for drawing or AI reference | `art/reference/model-sheet-papa.jpg`, `art/reference/model-sheet-panda.jpg` |
| Expressions (laugh, wink, surprised, thinking, smug, unimpressed) | `art/reference/expression-sheet.jpg` |
| Avatar / profile picture | `art/reference/profile-picture.jpg` |
| Stickers, cut-outs, "thumbs up" | `art/reference/sticker-thumbs-up.jpg`, `art/reference/sticker-peeking.jpg` |
| Bears with the logo | `art/reference/logo-v1-with-bears.png`: **the official logo** (owner, December 2026). Bears in hoodies, on the live site, transparent PNG. `art/reference/logo-v2.jpg` is an alternate without hoodies; don't use it for official material. For the word logo on its own, use the cleaned letters in `bears-splash/parts/`. |
| "Meet the bears" / studio life | `art/reference/studio-high-five.jpg`, `art/scenes/brainstorm.jpg`, `art/scenes/play-testing.jpg`, `art/scenes/drawing-pippy.jpg` |
| Seasonal | `art/scenes/`: pumpkin-carving, thanksgiving-feast, trimming-tree, cocoa-fireside, festival-kickoff, holiday-card, snowball-fight, ice-skating, new-year |
| Photon Light Quest | `art/scenes/photon-prism.jpg` |

## Making new bear art

Read `references/image-prompts.md`. In short:
1. Attach the model sheets and `waving-hello.jpg` as references.
2. Paste the canon description block from that file.
3. Describe only the scene and pose.
4. Check the result against the checklist below.

Image models often lose the G, flip it, add fingers, make the bears too round, or give the panda
brown eyes. Fix or regenerate when that happens.

## Animating the bears

Read `references/animation.md`. The splash animation lives in `bears-splash/` in the
grobegamesdotcom repo. It's a cut-out rig built from `waving-hello.jpg`, with arms from the model
sheets, and a face rig for blinks, glances, smiles and laughs. That file also covers the lessons
learned along the way, such as why you should never mirror a whole bear.

## Writing for or about the bears

- Call them by name: **Papa Bear** and **Panda Cub**. Together: "Papa Bear & Panda Cub" or "the bears".
  Use the names rather than pronouns. The 🐻🐼 emoji pair marks studio posts.
- The studio speaks as "we" ("Hi! We're Grobe Games 🐻🐼").
- Tone: warm, short, playful and inviting. Ask the audience to join in, for example "Have an idea of
  something you'd like in our next game? Tell us in the comments and Papa Bear & Panda Cub will add
  it to the board."
- Tagline: **Play More. Grin More.**
- Studio facts, games, links, colors, fonts and the usual caption ending are in `references/brand.md`.

## On-model checklist

Run through this before sharing any bear image, new or old:
1. Papa Bear: golden-brown, cream muzzle and belly, **brown eyes**.
2. Panda Cub: black eye patches, ears, arms, legs and shoulder band; white face and belly; **blue eyes**
   everywhere (recolor older art).
3. Both wear the purple G cap. Hoodie (or seasonal outfit) is purple with gold drawstrings.
4. Every **G** reads correctly, not mirrored. Text like "GROBE GAMES" isn't garbled.
5. Friendly proportions: big heads, sturdy bodies, not overly round.
6. Paws look right: no extra, missing or merged fingers.
7. Bold outlines and soft shading match the rest of the art, so it doesn't look like a different artist.
8. Logos come from the real files (`art/reference/logo-*`) and are big enough to read. The owner has
   asked more than once for logos to be larger.
