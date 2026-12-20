# Test report

Build date: 2026-12-18. Environment: Linux cloud sandbox, Python 3.13, Pillow 13.0, NumPy 2.5, Chromium with Playwright, PyYAML 6.0.
Branch tested: `himalayan-arcade-2.0` (local, not pushed).

This report lists what was actually run and what it returned. **Section 9 lists everything that could not be tested in the sandbox.** Read it
before trusting the rest: a green result here is not a guarantee about how GitHub itself renders or runs the files.

## 1. Summary

| Area | Result |
| :--- | :--- |
| Repository validator (`scripts/validate_assets.py`, offline) | **31 passed, 0 warnings, 0 failed** |
| Same validator with `--online` | 30 passed, 1 failed: five external URLs could not be reached from the sandbox (network policy, not a finding about the sites) |
| SVG rendering in Chromium | 58 of 58 render as `<img>`; 44 are animated; 0 keep moving under `prefers-reduced-motion` |
| Animated WebP | 13 of 13 decode, all multi-frame, all loop forever, all under 1 MB, all have a poster |
| README rendering (approximation, not GitHub) | Desktop light, desktop dark and 390 px mobile all rendered and inspected |
| Resume accuracy | Every skill, organisation, role, degree, year, certification and the summary matches the resume text |
| Old vampire workflow versus the new README | The old build script left the new README unchanged; it would overwrite some new images if `forge/` were left in place (section 7) |
| GitHub Actions on GitHub | **Not run** (cannot be run from here) |
| Real GitHub rendering of the README | **Not checked** |

## 2. Repository validator

Command: `python3 scripts/validate_assets.py` (full output saved by CI as a report artifact). Checks that passed:

| Check | Detail |
| :--- | :--- |
| SVG files | 58 files: well-formed XML, `viewBox`, `<title>`, no `<script>`, no external references, only palette colours, expected sizes |
| Raster files | 13 animated WebP decoded and multi-frame, 47 still images decoded |
| Animation size budget | Every animation under 1 MB (largest 961 KB) |
| README local references | 87 distinct local targets exist; every `#anchor` has a matching id |
| Docs references | Relative links in `docs/*.md` all exist |
| README config block and fingerprint | Config keys present; body hash matches; generator reports "up to date" |
| README HTML safety | No `<script>`, `<style>`, `<canvas>` or `<iframe>` |
| README legacy theme | No vampire-edition wording (checked by pattern) |
| README privacy | The phone number from the resume is not published anywhere |
| README image alt text | All 86 asset references carry `alt` |
| Resume facts | Skills, roles, organisations, education, certifications, name and summary found in `data/resume_extract.txt` |
| No skill levels | No percentages or "expert/advanced" fields exist for skills |
| Workflows | Three files: valid YAML, explicit permissions, concurrency group, loop guards, no legacy references |
| No duplicate generator workflows | Each generator script is run by exactly one workflow |
| Scheduled runs | Only GitHub Pulse is scheduled |
| README write access | Only the Builder workflow stages `README.md` |
| Legacy paths | `forge/`, `assets/vampire/`, `summon.yml`, `SETUP_GUIDE.md` are absent |
| Required files | README, data, docs, manifest, plan and this report are present |
| Python | 28 scripts compile |
| Dependency discipline | Pulse, README generator and validator use only the standard library |

Offline results are deterministic. The `--online` run adds a request to each of the 13 external URLs. Eight answered. Five did not:
the two Streamlit demos, the TechNova GitHub Pages site, LinkedIn and the third-party profile-views counter. The sandbox's proxy
refuses those hosts, so this is "not tested", not "broken". See section 9.

## 3. Repository links and demos

* All six project repositories exist on GitHub (checked with `git ls-remote`, each returned a `main` branch head): Smart-AI-Resume-Analyzer-Pro,
  AI-Cyber-Detective, AI-Smart-Interview-Guide, AI-Vision-Pro, CodeOrbit-Rule-Based-Chatbot, iste.csice.edu.in.
* The profile repository itself exists with a `main` branch.
* Demo URLs (two Streamlit apps, one GitHub Pages site) were requested with `curl`; the proxy answered HTTP 403 for the host, so **their status is unknown**.
  Only links that existed in the previous README or the owner's repositories are used; none were invented.

## 4. Assets and animation

* **SVG playback.** Each of the 58 SVGs was loaded in Chromium both directly and inside an `<img>`. All 58 render. 44 contain CSS animation
  (about 200 running animations on the hero alone). With `prefers-reduced-motion: reduce` emulated, no animation keeps running in any file.
* **Typed text.** An earlier defect (some letters stuck at half opacity in Chromium) was found by reading computed opacity and fixed. After the fix
  every glyph of the hero and of levels 2 to 9 reports full opacity.
* **WebP.** Frame counts 59 to 80, infinite loop flag set in all 13, sizes 101 KB to 961 KB (6.3 MB in total), 10 to 15 fps.
  `assets/animations/manifest.json` now records the real frame rate (a bug that wrote `null` was fixed).
* **Loop seam.** The change between the last frame and the first is comparable to an ordinary frame step in most loops
  (for example Running 14.6 against 13.5 mean difference, Rifle 5.5 against 2.6). In the slow scenes the seam is a little larger than a step
  (Idle: 2.1 % of pixels change by more than 40 levels at the seam against 1.2 % for a normal step, mostly falling snow). I did not find a visible jump
  in the frames I compared, but I did not watch every loop in a real player.
* **Idempotence.** Running `generate_assets.py` a second time writes 0 files; running `generate_readme.py` a second time reports "already up to date".
* **Page weight.** The README references 62 distinct images totalling about 1.2 MB (960 KB SVG, 231 KB PNG thumbnails). The heaviest single image is the hero at 99 KB.
  The WebP files are loaded only when a visitor clicks a thumbnail.

## 5. README

* **Structure.** 315 lines, 20 KB. Nine levels, navigation row, FlashDrop section, six project cards, skills, experience, education, certifications,
  statistics, optional animation library, contact. All essential information is native Markdown text; the images repeat it.
* **Local preview.** Rendered with a CommonMark renderer plus GitHub-like styling and loaded in Chromium. Viewed at 1012 px light, 1012 px dark and 390 px.
  * Desktop: banners, title text, tables, project cards, statistics and footer lay out as intended in both themes. The dark panels sit well on both a white and a dark page.
  * Mobile: the navigation buttons wrap into five rows, banners scale down, tables stay readable. The module board and skills board images become small
    (their content is repeated in native tables below them). Project cards stay readable but narrow.
  * The profile-views counter image is blank in the preview because the sandbox blocks that host.
* **Static fallbacks.** Every animation has a poster and a 400 px thumbnail; the README shows thumbnails only.
* **Honesty markers.** FlashDrop shows every module as PLANNED by default and its transfer animation is labelled "concept animation, not a measured transfer".
  The QR code is labelled illustrative. The soldier is described as a fictional avatar and the experience section as civilian internships.

## 6. Scripts and generators

| Test | Result |
| :--- | :--- |
| `generate_readme.py --check` | Exit 0 ("up to date") |
| Config block edit (`FLASHDROP_IN_PROGRESS=FlashHub`) | README still treated as generated (not a hand edit) |
| CUSTOM block edit | Still treated as generated |
| Body edit | Detected as a hand edit; generator writes `README.generated.md` instead of overwriting |
| Unknown FlashDrop module name | Warning printed, module list unchanged |
| FlashDrop status mapping | `flashhub` (any case) becomes IN PROGRESS; unlisted modules stay PLANNED |
| `update_github_stats.py --render-only` | Re-draws the four panels from saved data, exit 0 |
| `update_github_stats.py` with no token | Prints a warning, keeps previous files, exit 0 |
| `update_github_stats.py` with the sandbox's blocked API | Prints "HTTP 403. Previous data kept.", exit 0; with `--strict`, exit 1 |

The saved statistics (8 repositories, 5 stars, 1 follower, 42 contributions in the last 12 months, longest streak 4 days) are the real values from the
last nightly run of the previous workflow found on `main` (2026-12-17 22:11 UTC, merged into this branch). They were not edited. The contribution calendar shows a placeholder until the first Pulse run, because
no calendar data had been saved before.

## 7. Old vampire workflow versus the new edition

Test: the previous commit (`822db72`) was exported to a scratch folder, the new `README.md` was copied over its README, and the old build script
(`forge/summon.py`, what `summon.yml` runs) was executed with its pinned dependencies.

| Observation | Result |
| :--- | :--- |
| README after the run | **Unchanged** (same SHA-256). The old script saw a hand-edited README, wrote `forge/README.generated.md` and left `README.md` alone. |
| Other files | It rewrote 16 images that also exist in the new edition (hero, footer, divider, loader, eight nav buttons, four GitHub panels) with vampire-themed versions. |
| Conclusion | The old script cannot restore the old README, but it can damage the new images. This is only possible if `forge/` and `summon.yml` are left in the repository. |

Mitigations in place: this branch deletes `summon.yml`, `forge/`, `SETUP_GUIDE.md` and `assets/vampire/`; the validator fails if any of them returns;
the old workflow triggered only on pushes to `main`/`master` (and manual runs), so pushing the backup branch or tag does not run it;
`docs/DEPLOYMENT.md` warns against copying files over the old checkout and gives a pull-request route that removes the old files in one merge.
Residual risk: a manual copy that forgets to delete `forge/` and `summon.yml`.

## 8. Workflows

* All three files parse as YAML (PyYAML) and satisfy the validator's rules: explicit minimal `permissions`, concurrency groups, default-branch guard on the two writing workflows,
  `[skip ci]` commits, no run triggered by `github-actions[bot]`, no tokens echoed, one scheduled workflow only (GitHub Pulse, once a day), no scheduled animation regeneration.
* The action versions (`checkout`, `setup-python`, `upload-artifact` at v7) were confirmed to exist with `git ls-remote --tags` on each action's repository.
* The commands each workflow runs were executed locally in the same order (generate assets, generate README, validate). They passed.
* No linter such as `actionlint` was available, and the workflows were **not executed by GitHub**.

## 9. Not tested, and why

| Item | Why it could not be tested | What to do |
| :--- | :--- | :--- |
| How GitHub renders the README (sanitiser, image proxy, light and dark themes, mobile app) | Only a local approximation is possible | Open the pull request's "Files changed" view or the profile page after merging |
| Whether GitHub keeps CSS animations inside `<img>` SVGs on every device | Depends on the viewer's browser | Check the hero on desktop and phone after merging |
| Real animated-WebP playback in GitHub's image proxy | Only decoding and frame counts were verified | Click a thumbnail after merging |
| The three workflows running on GitHub Actions (permissions, secrets, pushes by the bot) | Sandbox has read-only access and no Actions runner | Open the pull request (validator runs) and start GitHub Pulse manually once |
| Live GitHub API statistics | GitHub's API answered 403 through the sandbox proxy | First Pulse run on GitHub; it fills `calendar.json` |
| Streamlit demos, TechNova site, LinkedIn, profile-views counter | Blocked hosts in the sandbox | Open each link once in a browser |
| Playback of each loop in a real media player at normal speed | Only frame statistics and still frames were inspected | Watch the thumbnails' WebP files once |
| Real device readability (phones, tablets, high-DPI screens) | Only a 390 px and a 1012 px emulation | Look at the profile on your own phone |
| Screen-reader behaviour | Not tested with assistive technology; alt text and native Markdown text are present | Optional |
| Contribution calendar drawing with real data | No calendar data available offline | Check after the first Pulse run |
| Whether the diploma institution and certificate issuers are on the real certificates | Not on the resume | Owner to confirm (see `docs/RESUME_VERIFICATION.md`) |

## 10. Known limitations

* The soldier is one illustration moved by a 2D rig. Poses are limited by that image: no true hand salute, no pose that shows the back or the other side.
* The animation library's rifle loop (04) has a taller frame than the others because it is reused from the first phase of this project.
* On narrow phones the decorative boards are small; the same content is available as text.
* The profile-views counter depends on a third-party service and is the only external image in the README.
