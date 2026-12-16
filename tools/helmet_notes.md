# Acting on Travis's helmet notes

Travis leaves requests from the map's edit mode ("Note for Claude" on a helmet). They are stored in the
`claudeNotes` collection of the claude.ai map (owner-only: only Travis and this job can read or write it):

    {school, key, suffix, firstSeason, lastSeason, text, status: "open" | "asked", question, savedAt}

Only act on notes with `status: "open"`. `asked` means a question is already waiting for him; when he
answers, the page sets the note back to `open` with his answer in `text`.

## Scope
A note may change **that one helmet at that one school**: its pictures, its seasons, or whether it is listed.
If it asks for anything else (other schools, page features, data, sharing), or you can't tell what he wants,
or you can't do it well, don't change anything: ask (below). A wrong change is public immediately, so
asking is always the better choice when unsure.

## Years, or removing the helmet
These are saved edits, the same thing his Edit button writes. Read `helmetEdits/<school>` with ArtifactData,
merge one entry into its `edits` list (`{key, year?, until?, flag?}` or `{key, removed: true}`, with the
note's `key`; keep every other entry as it is) and write it back with `if_version`. It shows on claude.ai at
once, and `bake_helmet_edits.py` later in the run carries it to GitHub.

## Pictures
Change them on claude.ai; `pull_claude_helmets.py` later in the run carries them to GitHub.
`IN` below is a fresh download of the claude.ai `assets/helmet-parts/` files.

1. `python3 -I tools/helmet_notes.py show IN <school> <suffix> before.png` and look at it with Read.
2. `python3 -I tools/helmet_notes.py extract IN <school> <suffix> WORK`, then edit the PNGs in WORK with PIL.
   `R` faces right, `L` faces left, `s` is the small single, `main` is the two-up (R then L).
   After changing R or L, run `... pair WORK` so `main` matches, and update `s` if the change shows on it.
   Keep lettering such as "Riddell" reading the right way when mirroring. Don't invent logos.
3. `python3 -I tools/helmet_notes.py put IN <school> <suffix> WORK OUT`, copy the written file(s) over IN, and
   `show` again. Look at before and after. If it isn't clearly right, stop and ask instead of publishing.
4. Publish only the changed part file(s), with the page unchanged:
   - `Artifact` action `read` on the map URL with no `path` (a publish needs this). It names the saved page file.
   - `python3 -I tools/helmet_notes.py source <saved page file> PUB/index.html`
   - `Artifact` publish with `url`, `file_path` PUB/index.html, and
     `files` `{"assets/helmet-parts/<name>.json": "<the file under OUT>"}`. Do not pass `capabilities`.
   - Read `index.html` back with `path` and check that it still has one `<!doctype html><html><head><meta charset=utf8>`
     and is within a few bytes of the size it had. Never publish the served page as it is: it gets wrapped twice.
   - If the publish is refused because the map changed underneath you, start again from a fresh read.

## Closing a note
- **Done:** once the change is published or saved, `ArtifactData` delete the note with `if_version`.
- **Asking:** `ArtifactData` update the note with `if_version`: `{"status": "asked", "question": "<one short plain question>"}`.
  He sees the question on that helmet, and also gets it in the notification.
- If the pinned write fails, he edited the note while you worked: re-read it and leave it for the new text.
