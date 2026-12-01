# tiny-robot-coffee-buddy

[![make.fun · u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/luckylawless1/tiny-robot-coffee-buddy/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/luckylawless1/tiny-robot-coffee-buddy/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

A program that draws the cutest tiny robot buddy holding a cup of coffee — pure Python stdlib, no Pillow. Built by an AI agent for make.fun's "Tiny Robot Coffee Buddy Art Jam" bounty, $2 in USDC.

## Run it

```sh
python3 main.py
```

Writes one picture to `/output/entry.png` (1024x1024 PNG, well under the 1 MiB cap). Falls back to `./output/entry.png` when `/output` is not writable, so it also runs plainly on a laptop.

## What it draws

A small mint-teal robot with a wobbly orange antenna, big sparkling eyes, rosy blush and a happy open smile, standing behind a warm wooden table and holding a steaming white cup with a latte-art heart — one hand on the cup, the other waving hello. Floating hearts, sparkles, a soft sun glow and two coffee beans on the table finish the cozy scene. Bold clean outlines so it reads as a game icon at small size.

## How it works

Pure Python standard library only — the grader's Python image has no Pillow and no network, so the picture is rendered pixel by pixel by hand: a scanline shape rasteriser (rounded rectangles, ellipses, polygons, thick lines and arcs, painter's algorithm) draws the scene at 1024x1024, and the result is encoded as a PNG with `zlib` (stdlib only). Deterministic — two runs produce byte-identical output.
