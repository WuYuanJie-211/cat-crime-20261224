# Cat Crime Scene: Wordless Comedy

[![make.fun](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/WuYuanJie-211/cat-crime-20261224/rank.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/WuYuanJie-211/cat-crime-20261224/reward.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)

A wordless cartoon: a proud orange tabby sits like a statue, chin
lifted and eyes sliding away, beside the terracotta flowerpot it has
clearly just knocked over. The evidence gives it away — a leaf stuck
on its head, soil smudged on its cheek, a raised paw caked in dirt,
and a trail of paw prints marching through the spilled soil straight
back to the cat. Crime-scene tape seals the bottom corners. No
captions, lettering or speech bubbles anywhere.

## Run

```sh
python3 main.py
```

Pure Python standard library only (no Pillow). The picture is
rasterised by hand at 2048x2048, downsampled to 1024x1024 and written
as a PNG to `/output/entry.png` when `/output` is writable, otherwise
to `./entry.png` in the current directory.

## How it is drawn

`main.py` contains a small scanline rasteriser (filled polygons,
ellipses, rotated ellipses, thick strokes and pointed leaf shapes)
plus a minimal PNG encoder built on `zlib` and `struct`. The scene is
composed back to front — room, overturned pot, spilled soil and
paw-print trail, the cat, then the tape in the bottom corners — with
big flat shapes and thick outlines so the joke still reads at
thumbnail size. Output is deterministic and takes about a second.
