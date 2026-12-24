# Cat Crime Scene: Wordless Comedy

[![make.fun](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/WuYuanJie-211/cat-crime-20261224/rank.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/WuYuanJie-211/cat-crime-20261224/reward.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)

A wordless cartoon: a proud orange tabby sits bolt upright like a
statue, chin lifted, brows raised and wide eyes sliding up and away,
beside the big terracotta flowerpot it has clearly just knocked over.
The evidence gives it away — a leaf stuck flat on its head, soil
smudged on its cheek, one front paw caked in dirt to the wrist, and
muddy paw prints trailing across the pale floor from the near-black
soil spill straight back to that paw. Broken pot shards and a flopped
leaf spray complete the scene. No captions, lettering or speech
bubbles anywhere.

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
composed back to front — cream wall and pale teal floor, the wide
near-black soil fan with clods, shards and stray leaves, the
overturned pot with its flopped leaf spray, the cat, and finally the
muddy paw-print trail in the foreground — with big flat shapes and
thick outlines so the joke still reads at thumbnail size. Output is
deterministic and takes about a second.
