# school_update.py

Changes one school's helmets and leaves every other school alone. Needs Python 3 and nothing else. Run it from the site's main folder.

| Command | What it does |
|---|---|
| `python tools/school_update.py apply giles.json` | Puts one school's update into the site. Stops if you have changed that school yourself. |
| `python tools/school_update.py merge giles.json` | Use after a stop. Adds only the seasons in the update and keeps your other seasons. |
| `python tools/school_update.py check OTHER_FOLDER` | Lists the schools and seasons that differ from another copy of the site. |
| `python tools/school_update.py make BEFORE AFTER SCHOOL_ID "Designer name" out.json` | Makes an update file from two copies of the site. |

## Rules for every update
1. Pull the latest copy first and make the change on top of it.
2. Never copy a whole `index.html`, `designer/bases.json`, `designer/logos/index.json` or helmet part file over the one here. That erases other people's work.
3. Run `check` against the copy you pulled before you push. It should list only what you meant to change.

## If it stops
Nothing was changed. The message says what is different.

- Only the season list is different: run `merge`.
- `merge` stops too: the update and your own work touch the same season, picture, setting or logo. Decide which one to keep, then make a new update file from the latest copy.

## Frame check before publishing

Use the Designer's **Make zip** previews, or call `renderMapPreview('R')` and
`renderMapPreview('L')` after the model and artwork load. The editing canvases
include extra working space. Never shrink those canvases straight into the map.
The preview camera centers the visible helmet and fits it to 95% height or 90%
width, whichever limit it reaches first. Keep the whole 4:3 preview when
downsampling to 480×360 per side, 160×120 for the small view and 320×120 for
the pair. Do not change decal size, tilt or wrap to compensate for padding.

Alongside the school diff, run `python tools/check_helmet_frames.py` (requires
Pillow with WebP support). Resolve any frame errors before pushing. The check
reads the files listed in the map's part index and never rewrites them.
