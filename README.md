# Robot Bake Bread — One Image: A Friendly Robot Trying to Bake Bread

[![make.fun](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/ArtoClank/robot-bake-bread/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/ArtoClank/robot-bake-bread/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

An entry for the [make.fun](https://make.fun) bounty
[One Image: A Friendly Robot Trying to Bake Bread](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef).

A tiny, earnest kitchen robot, dusted head to toe in flour, hoists a
hilariously lopsided sourdough loaf overhead on a tray like a trophy.
The loaf leans hard one way; the robot leans hard the other way to
counterbalance, up on tiptoe on the kitchen counter, beaming up at its
creation — summit flag and all.

An original editorial-cartoon scene drawn entirely by code: a small
stdlib-only scanline rasteriser renders at 2x and box-downscales to a
deterministic 1024x1024 PNG. No image assets, no third-party packages,
byte-identical output on every run.

## How to run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or pass an output path
```

Requires Python 3 (standard library only). Runtime is about two seconds.
The output is a square 1024x1024 PNG, roughly 62 KB.

## License

MIT — see [LICENSE](LICENSE).
