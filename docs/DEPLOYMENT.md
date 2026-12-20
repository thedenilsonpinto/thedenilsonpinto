# Install and deploy guide

How to put **THE HIMALAYAN AI FRONTIER · Arcade Edition 2.0** on the live profile repository, check it, and roll it back if needed.
Nothing here has been done for you: the build session only had read access to the live repository, and the owner asked that nothing
is pushed without approval.

## 1. What you receive

| Item | Purpose |
| :--- | :--- |
| `himalayan-arcade-2.0.bundle` | Git bundle with the upgrade branch, the backup branch and the backup tag, including full history |
| `thedenilsonpinto-himalayan-arcade-2.0.zip` | The same files as a plain folder (no `.git`), for reading or manual copying |
| `vampire-edition-backup-2026-12-13.tar.gz` | Archive of the previous edition exactly as it was at commit `822db72` |
| `README-preview-*.png` | Approximate renders of the new README (desktop light, desktop dark, mobile) |

The previews are drawn by a local Markdown renderer, not by GitHub, so spacing can differ slightly on the real page.

## 2. Recommended route: pull request from the bundle

This keeps `main` untouched until you press merge, and the old edition stays one click away.

```bash
# 1. In your existing local clone of thedenilsonpinto/thedenilsonpinto
git fetch ../himalayan-arcade-2.0.bundle \
    himalayan-arcade-2.0:himalayan-arcade-2.0 \
    backup/vampire-edition-2026-12-13:backup/vampire-edition-2026-12-13 \
    --tags

# 2. Look at it before sending anything
git log --oneline main..himalayan-arcade-2.0
git diff --stat main himalayan-arcade-2.0

# 3. Send only the upgrade branch and the backup
git push origin himalayan-arcade-2.0
git push origin backup/vampire-edition-2026-12-13 vampire-edition-final
```

Then open a pull request from `himalayan-arcade-2.0` into `main` on GitHub. The **Arcade Asset Validator** workflow runs on the pull
request. Merge when it is green and the page looks right in the pull request's file view.

If you prefer to let Claude do the push, say so explicitly; Claude then needs push access to the repository, and will push the branch only
(not `main`) and tell you before doing it.

### If `main` moved while you were reviewing

The old nightly Pulse workflow keeps committing new statistics to `main` until this branch is merged. This branch already contains the commits
up to 2026-12-17. If a newer nightly commit appears, GitHub will report conflicts in `assets/github/*.svg`. Resolve them by keeping the branch's
version of the four SVG files and deleting `assets/github/snake.svg`; `assets/github/stats.json` can take either side (use the newer one).
The next Pulse run redraws every panel anyway.

### Why the order matters

* The branch deletes the old `.github/workflows/summon.yml` and the whole `forge/` directory. Merging the branch removes them in the same
  commit, so the old build script can never run against the new page.
* The old workflow only ever triggered on pushes to `main` or `master`. Pushing the backup branch or the tag does not trigger it.

### Do not copy files by hand over the old repository

If you copy the new files on top of an old checkout and leave `.github/workflows/summon.yml` and `forge/` in place, the next push to
`main` runs the old vampire builder. It leaves the new `README.md` alone (it sees a hand-edited README and writes `forge/README.generated.md`
instead), but it does overwrite several new images in `assets/` (hero, nav buttons, footer, divider, loader and the four GitHub panels)
with vampire-themed ones. Delete both before the first push if you take the manual route.

## 3. Repository settings

1. **Settings → Actions → General → Workflow permissions**: choose *Read and write permissions* if it is not already selected.
   The Pulse and Builder workflows commit regenerated files. Each workflow also declares the smallest permission it needs.
2. **Secrets (optional)**: add `PULSE_TOKEN` (a classic personal access token with `read:user` and `repo`) only if you want private
   contributions counted. Without it the workflow uses the built-in `GITHUB_TOKEN` and shows public data. Never put a token in a file.
3. Make sure Actions are enabled for the repository.

## 4. First run after merging

1. **Actions → GitHub Pulse → Run workflow.** This writes `assets/github/stats.json`, `calendar.json` and the four SVG panels from real
   API data. Until it runs once, the contribution calendar shows an honest "awaiting first Pulse run" placeholder, and the other panels show
   the numbers saved during the build (taken from the previous nightly run).
2. Open your profile page and check the hero, the navigation buttons, the FlashDrop section and the animation library.
3. Open the three live demos in a browser. They could not be reached from the build sandbox.

## 5. Everyday use

| I want to… | Do this |
| :--- | :--- |
| Mark a FlashDrop module as in progress or built | Edit the first lines of `README.md` on GitHub: `FLASHDROP_IN_PROGRESS=FlashHub, FlashSend` or `FLASHDROP_BUILT=FlashHub`. Names are case-insensitive and comma separated. Commit. The Builder workflow redraws the module board. |
| Add my own note at the bottom of the README | Write between `<!-- CUSTOM:START -->` and `<!-- CUSTOM:END -->`. It survives regeneration. |
| Change a skill, project, role or link | Edit `data/portfolio.json`, then run **Himalayan Arcade Builder** (or run the scripts locally). Keep it consistent with the resume; the validator compares them. |
| Rebuild images after editing art code | **Actions → Himalayan Arcade Builder → Run workflow**, keep *rebuild_assets* on. |
| Rebuild the WebP animations | Same workflow with *rebuild_animations* on. Optionally list animation keys such as `08-mission-challenge`. This is deliberately manual because it takes minutes. |
| Check everything | **Arcade Asset Validator** runs on every push and pull request. Locally: `python scripts/validate_assets.py`. |

Editing the README body by hand is allowed. The generator then refuses to overwrite it and writes `README.generated.md` instead; use
`python scripts/generate_readme.py --force` only when you want the generated version back.

## 6. Local setup

```bash
git clone https://github.com/thedenilsonpinto/thedenilsonpinto.git
cd thedenilsonpinto
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pyyaml
python scripts/validate_assets.py
python scripts/generate_readme.py --check
```

The Pulse script (`scripts/update_github_stats.py`) and the README generator use only the Python standard library. NumPy, OpenCV and
Pillow are needed only to redraw images and animations.

To refresh statistics locally, export a token first (do not commit it):

```bash
export PULSE_TOKEN=...            # read:user is enough for public data
python scripts/update_github_stats.py
```

## 7. Roll back

* **Before merging:** close the pull request. Nothing changed on `main`.
* **After merging:** run `git revert -m 1 <merge-commit>` and push, or restore the old edition from the tag:
  `git checkout vampire-edition-final -- .` on a new branch, then commit and open a pull request. The tag and the `backup/…` branch hold the
  exact previous state. Remember to delete `forge/` and `summon.yml` again if you want to keep the new automation only.
* The archive `vampire-edition-backup-2026-12-13.tar.gz` is a last resort that does not depend on Git.

## 8. Workflow summary

| Workflow | Triggers | Permissions | What it touches |
| :--- | :--- | :--- | :--- |
| GitHub Pulse | Daily at 18:17 UTC and manual | `contents: write` | Only `assets/github/` |
| Himalayan Arcade Builder | Manual, and pushes that change the README, the data file or the README generator | `contents: write` | `README.md`, `docs/`, light parts of `assets/` |
| Arcade Asset Validator | Pushes, pull requests, manual | `contents: read` | Nothing (uploads a report) |

Both workflows that write to the repository run only on the default branch, commit with `[skip ci]`, and share one concurrency group (`profile-commits`),
so they cannot overlap. The Builder also ignores runs started by `github-actions[bot]`, so it cannot trigger itself. Because of the default-branch
guard, the two writing workflows do nothing on the pull request branch; only the validator runs there.
