# Rules for Claude working on this mod (Raymond's standing instructions)

## Every change must hot reload. Never delete-and-recreate files in this folder.
The game's -debug_mode file watcher only reloads files that are modified in place. A file that
is deleted and written again (or a brand-new file) is missed until the game restarts.

- NEVER run `git checkout`, `git switch`, `git reset --hard`, `git stash`, `git restore`, `git merge`
  or `git pull` in this live folder. They replace files instead of modifying them.
- NEVER `rm` / `rm -rf` generated folders or files.
- This live folder stays on branch `prod` (what Raymond plays). Do dev work (branch `main`) in a
  separate worktree/clone OUTSIDE this folder (e.g. `git worktree add %TEMP%\zwfit_main main`,
  or a clone made with `-c core.autocrlf=false --no-local`).
- To deploy into this folder: run `C:\Python313\python.exe tools\generate.py` here (it writes
  in place and only when content changed), or copy bytes into the existing files by opening
  them for in-place write ('r+b' + truncate). Then commit here with `git add -A; git commit`.
  Bring the branch ref of other clones in with `git fetch <clone> prod:prod` only when this
  folder's content already matches (never move HEAD under the files).
- If a change truly needs a new file or an on_actions change (restart-only), say so plainly and
  prefer a design that avoids it.
- Put the build stamp (BUILD in tools/generate.py) in visible labels so Raymond sees the reload.

## Agree on a design before any non-minor change
Raymond's standing rule: before any change that is not minor, propose the design and wait for his
agreement. Give him all the context to judge whether it is valid:
- the evidence (logs, code, screenshots; verified engine functions vs. guesses, clearly marked),
- performance impact (per-tick / per-frame / per-month cost, loop bounds, GUI widget counts),
- a rigorous corner-case analysis (empty/huge queues, stale GUI vs. script state, save/load,
  hot reload, mode switches, wars/annexations/lost rights, several sources queueing at once,
  his manual Alt-click construction, hard stops against runaway queueing).
Act as a professional software engineer: corner cases need real care, not a footnote.

## Always push
Raymond's standing rule: after every commit, push both branches to GitHub
(`git push origin main prod`, retry once if auth fails), without asking.
