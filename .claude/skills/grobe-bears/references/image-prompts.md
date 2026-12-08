# Making new bear art with an image model

The original art was made with Google Gemini's image model. Any model that accepts **reference images**
works best. Text alone drifts off-model quickly.

## 1. Attach references

Always attach:
- `art/reference/model-sheet-papa.jpg`
- `art/reference/model-sheet-panda.jpg`
- `art/reference/waving-hello.jpg` (the best single picture of both)

Add `art/reference/expression-sheet.jpg` when the expression matters. Add a scene from `art/scenes/`
when you want its lighting or mood.

## 2. Paste the canon block

> Two cartoon mascot bears from Grobe Games, matching the attached reference sheets exactly.
> **Papa Bear**: a golden-brown bear with a cream muzzle and cream belly, dark brown nose, round ears,
> warm **brown eyes**. **Panda Bear**: a panda with a white face and belly, black eye patches, black
> round ears, black arms, legs and shoulders, black nose, **blue eyes**. Both wear a purple pullover
> hoodie with mustard-gold drawstrings, a kangaroo pocket and a gold letter "G" on the chest, and a
> purple baseball cap with a gold "G" on the front, brim forward. Sturdy, friendly proportions with
> big heads and short legs, not chubby or round. Style: bright cozy cartoon illustration, bold dark
> outlines, soft painterly shading with visible fur strokes, big glossy eyes with white highlights,
> wide happy smiles. Every letter G must read correctly (not mirrored).

## 3. Describe the scene

Template:

> [Canon block]
> Scene: [where, when, lighting]. Papa Bear is [pose/action, expression]. Panda Bear is [pose/action,
> expression]. [Optional: Pippy the bee, a small fuzzy yellow-and-black bee with see-through wings,
> is (action).] Composition: [aspect ratio], [where to leave empty space for text], bears filling about
> [half] of the frame.

Aspect ratios for each placement:

| Placement | Ratio | Pixels |
|---|---|---|
| Instagram feed post | 4:5 | 1080×1350 |
| Story / Reel / TikTok | 9:16 | 1080×1920 |
| Avatar, sticker, square post | 1:1 | 1080×1080 |
| Website hero, YouTube, splash (wide) | 16:9 | 1920×1080 |

The original scenes come out at 928×1152 (about 4:5), 1264×843 (3:2) or 1376×768 (16:9), so crop
or extend them for other placements.

## 4. Seasonal outfits

Swapping the hoodie is fine: Nordic sweaters, scarves, Santa hats, party hats over the caps. Keep a
gold G visible, usually on the cap, and keep purple somewhere on each bear.

## 5. Check and fix

Image models often slip in these ways. Check every result against the on-model checklist in
SKILL.md:
- **G missing, garbled or mirrored**: regenerate, or fix the G by hand. Never fix it by flipping the
  whole image.
- **Panda has brown eyes**: ask again with "blue eyes" stated twice, or recolor the iris in an editor.
- **Too round or chubby**: say "same proportions as the reference sheet, not chubby".
- **Extra or merged fingers, odd paws**: regenerate that area.
- **Wrong hoodie** (zip-up, text instead of a G): mention "pullover hoodie, only a G on the chest".
- **Style drift** (realistic fur, 3D render, anime): repeat the style sentence and attach the
  references again.

## 6. Editing existing art

For small changes like recoloring the eyes, removing a background or adding a hat, edit the original
rather than generating from scratch. That way the faces stay identical.

The gray or lavender backgrounds on the reference art come off cleanly with a color-key plus a flood
fill from the edges. `bears-splash/build/rig/stageA.py` does exactly this for `waving-hello.jpg`.
