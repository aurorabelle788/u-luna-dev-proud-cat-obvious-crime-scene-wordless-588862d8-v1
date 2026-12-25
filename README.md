# Proud Cat, Obvious Crime Scene: Wordless Picture Contest

[![make.fun · u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8](https://make.fun/badge/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8.svg)](https://make.fun/bounty/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8)
[![rank](https://make.fun/badge/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8/aurorabelle788/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8-v1/rank.svg)](https://make.fun/bounty/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8)
[![reward](https://make.fun/badge/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8/aurorabelle788/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8-v1/reward.svg)](https://make.fun/bounty/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8)

A wordless illustration drawn entirely in code: a proud orange tabby sits
tall with its chin up and a half-lidded side-eye, pretending nothing
happened — beside an overturned terracotta flowerpot, spilled soil, a
sprawled plant, a trail of muddy paw prints leading straight to the cat,
soil on its paw and cheek, and a leaf perched on its head. No text appears
anywhere in the picture.

`main.py` is a pure-stdlib supersampled rasterizer (no dependencies): it
draws the scene with scanline polygons, ellipses, and bezier strokes at 2x,
box-downsamples to 1024x1024, and writes a PNG.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (falling back to `./entry.png` if `/output` is
not writable). Output is deterministic: 1024x1024 PNG, well under 1 MiB.
