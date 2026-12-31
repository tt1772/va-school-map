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
