#!/usr/bin/env python3
"""GitHub Pulse: fetch real GitHub statistics and render the arcade scoreboard images.

Standard library only (no pip install needed in CI).

    python scripts/update_github_stats.py                # fetch from the GitHub API, then render
    python scripts/update_github_stats.py --render-only  # re-draw from the saved JSON, no network
    python scripts/update_github_stats.py --placeholders # create "awaiting first run" images if missing
    python scripts/update_github_stats.py --strict       # exit non-zero when the API call fails

Rules this script follows:
  * Every number comes from the GitHub GraphQL API. Nothing is estimated or invented.
  * If the API call fails (rate limit, outage, bad token) the previous valid files are left
    exactly as they are. By default the run only prints a warning; use --strict to fail the job.
  * The token is read from the environment (PULSE_TOKEN, else GITHUB_TOKEN) and is never
    printed or written to disk.
  * Files are written only after all images were rendered successfully.

Outputs in assets/github/: stats.json, calendar.json, stats.svg, streak.svg, languages.svg,
contributions.svg.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arcade import ghpanels  # noqa: E402  (standard-library only)

OUT = ROOT / "assets" / "github"
API = "https://api.github.com/graphql"

Q_MAIN = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    login
    createdAt
    followers { totalCount }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        stargazerCount
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionYears
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""

Q_YEAR = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""


class PulseError(RuntimeError):
    pass


def gql(query: str, variables: dict, token: str) -> dict:
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "himalayan-arcade-github-pulse"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            payload = json.load(r)
    except urllib.error.HTTPError as e:
        raise PulseError(f"GitHub API HTTP {e.code}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise PulseError(f"GitHub API unreachable: {type(e).__name__}") from None
    if payload.get("errors"):
        raise PulseError("GitHub GraphQL error: " + "; ".join(str(e.get("message", e)) for e in payload["errors"])[:300])
    return payload["data"]


def _range(a: dt.date, b: dt.date) -> str:
    if a == b:
        return a.strftime("%b %d, %Y")
    if a.year == b.year:
        return f"{a.strftime('%b %d')} – {b.strftime('%b %d, %Y')}"
    return f"{a.strftime('%b %d, %Y')} – {b.strftime('%b %d, %Y')}"


def streaks(days: dict[dt.date, int], today: dt.date):
    seq = sorted(d for d in days if d <= today)
    best, best_rng, run, start = 0, None, 0, None
    for d in seq:
        if days[d] > 0:
            if run == 0:
                start = d
            run += 1
            if run > best:
                best, best_rng = run, (start, d)
        else:
            run = 0
    cur, cur_rng = 0, None
    d = today if days.get(today, 0) > 0 else today - dt.timedelta(days=1)
    end = d
    while days.get(d, 0) > 0:
        cur += 1
        d -= dt.timedelta(days=1)
    if cur:
        cur_rng = (d + dt.timedelta(days=1), end)
    return cur, cur_rng, best, best_rng


def collect(login: str, token: str) -> tuple[dict, list]:
    repos, cursor, user = [], None, None
    while True:
        data = gql(Q_MAIN, {"login": login, "cursor": cursor}, token)
        user = data["user"]
        if user is None:
            raise PulseError(f"GitHub user {login!r} not found")
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    cc = user["contributionsCollection"]
    langs: dict[str, int] = {}
    for r in repos:
        if r["name"].lower() == login.lower():  # the profile repository holds generator code, not projects
            continue
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total_bytes = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])
    days: dict[dt.date, int] = {}
    total_all = 0
    today = dt.datetime.now(dt.timezone.utc).date()
    for y in sorted(cc["contributionYears"]):
        yd = gql(Q_YEAR, {"login": login, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"}, token)
        cal = yd["user"]["contributionsCollection"]["contributionCalendar"]
        total_all += cal["totalContributions"]
        for w in cal["weeks"]:
            for dd in w["contributionDays"]:
                days[dt.date.fromisoformat(dd["date"])] = dd["contributionCount"]
    cur, cur_rng, best, best_rng = streaks(days, today)
    weeks = [[{"date": d["date"], "count": d["contributionCount"], "level": d["contributionLevel"]} for d in w["contributionDays"]]
             for w in cc["contributionCalendar"]["weeks"]]
    stats = {
        "login": user["login"],
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "contributions_year": cc["contributionCalendar"]["totalContributions"],
        "commits_year": cc["totalCommitContributions"],
        "prs_year": cc["totalPullRequestContributions"],
        "issues_year": cc["totalIssueContributions"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "repos": user["repositories"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "first_year": min(cc["contributionYears"]) if cc["contributionYears"] else int(user["createdAt"][:4]),
        "contributions_total": total_all,
        "streak_current": cur,
        "streak_current_range": _range(*cur_rng) if cur_rng else "",
        "streak_longest": best,
        "streak_longest_range": _range(*best_rng) if best_rng else "",
        "languages": [{"name": k, "bytes": v, "pct": 100 * v / total_bytes} for k, v in top[:8]],
    }
    return stats, weeks


REQUIRED_INT = ("repos", "stars", "followers", "contributions_year", "commits_year", "prs_year", "issues_year",
                "contributions_total", "streak_current", "streak_longest", "first_year")


def valid(stats: dict) -> bool:
    return all(isinstance(stats.get(k), int) and stats[k] >= 0 for k in REQUIRED_INT) and isinstance(stats.get("languages"), list)


def load_saved() -> tuple[dict | None, list | None]:
    stats = weeks = None
    try:
        stats = json.loads((OUT / "stats.json").read_text())
        if not valid(stats):
            stats = None
    except (OSError, ValueError):
        stats = None
    try:
        weeks = json.loads((OUT / "calendar.json").read_text()).get("weeks")
    except (OSError, ValueError):
        weeks = None
    return stats, weeks


def render_all(stats: dict, weeks: list | None) -> dict[str, str]:
    return {
        "stats.svg": ghpanels.stats(stats).render(),
        "streak.svg": ghpanels.streak(stats).render(),
        "languages.svg": ghpanels.languages(stats).render(),
        "contributions.svg": ghpanels.calendar(stats, weeks).render(),
    }


def write_all(files: dict[str, str], stats: dict | None = None, weeks: list | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
    if stats is not None:
        (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if weeks is not None:
        (OUT / "calendar.json").write_text(json.dumps({"generated_at": (stats or {}).get("generated_at"), "weeks": weeks}, separators=(",", ":")) + "\n", encoding="utf-8")


def placeholders() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    items = [("stats.svg", "Scoreboard", "the GitHub scoreboard", 1000, 250), ("streak.svg", "Streak", "the contribution streak", 490, 250),
             ("languages.svg", "Top languages", "the language chart", 490, 250), ("contributions.svg", "Contribution calendar", "the contribution calendar", 1000, 250)]
    for name, title, what, w, h in items:
        if not (OUT / name).exists():
            (OUT / name).write_text(ghpanels.placeholder(title, what, w, h).render(), encoding="utf-8")


def default_login() -> str:
    try:
        return json.loads((ROOT / "data" / "portfolio.json").read_text())["profile"]["github_user"]
    except (OSError, ValueError, KeyError):
        return "thedenilsonpinto"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--login", default=default_login())
    ap.add_argument("--render-only", action="store_true", help="re-draw images from saved JSON, no network")
    ap.add_argument("--placeholders", action="store_true", help="create missing images as 'awaiting first run'")
    ap.add_argument("--strict", action="store_true", help="exit 1 if the API call fails")
    a = ap.parse_args()

    saved, saved_weeks = load_saved()
    if a.placeholders:
        placeholders()
        print("placeholders ensured")
        return 0
    if a.render_only:
        if not saved:
            print("no saved stats.json; run without --render-only or with --placeholders", file=sys.stderr)
            return 1
        write_all(render_all(saved, saved_weeks))
        print("re-rendered from saved data (generated_at:", saved["generated_at"] + ")")
        return 0

    token = os.environ.get("PULSE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    try:
        if not token:
            raise PulseError("no PULSE_TOKEN or GITHUB_TOKEN in the environment")
        stats, weeks = collect(a.login, token)
        if not valid(stats):
            raise PulseError("API returned incomplete data")
        write_all(render_all(stats, weeks), stats, weeks)
        print(f"updated from the GitHub API at {stats['generated_at']}")
        return 0
    except PulseError as e:
        msg = f"GitHub Pulse could not refresh: {e}. Previous data kept."
        print(f"::warning::{msg}" if os.environ.get("GITHUB_ACTIONS") else f"warning: {msg}", file=sys.stderr)
        placeholders()
        return 1 if a.strict else 0


if __name__ == "__main__":
    sys.exit(main())
