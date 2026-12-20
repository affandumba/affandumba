"""Collect the public numbers the dashboard shows and write them to a JSON file.

Usage: GITHUB_TOKEN=... python fetch.py <login> data.json

Runs daily in GitHub Actions with the workflow's own token, which can read
public data; no personal token is needed. Totals are all-time, summed one
year at a time from the day the account was made (GitHub's limit per query).
Open source pull requests are the ones opened in other people's repositories
with at least MIN_STARS stars; ones closed without merging are left out.
"""

import datetime as dt
import json
import os
import sys
import urllib.request

MIN_STARS = 1000
TZ = dt.timezone(dt.timedelta(hours=5, minutes=30))  # the owner's time zone (India)

PROFILE = """
query($login: String!, $search: String!) {
  user(login: $login) {
    createdAt
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) { totalCount }
  }
  search(query: $search, type: ISSUE, first: 50) {
    nodes {
      ... on PullRequest {
        number title url state merged createdAt mergedAt additions deletions changedFiles
        repository { nameWithOwner stargazerCount isPrivate primaryLanguage { name } }
      }
    }
  }
}
"""

YEAR = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
      commitContributionsByRepository(maxRepositories: 100) {
        contributions(first: 100) { nodes { occurredAt commitCount } }
      }
      pullRequestContributions(first: 100) {
        nodes { pullRequest { state merged repository { nameWithOwner } } }
      }
    }
  }
}
"""


def graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-dashboard"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]


def local_day(stamp):
    """An API timestamp as a date in the owner's time zone, or "" if there is none."""
    return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(TZ).date().isoformat() if stamp else ""


def windows(start, end):
    """One-year windows from start to end; GitHub allows at most a year per query."""
    while start < end:
        stop = min(start + dt.timedelta(days=365), end)
        yield start, stop
        start = stop


def main(login, out):
    data = graphql(PROFILE, {"login": login, "search": f"is:pr author:{login} -user:{login} sort:created-desc"})
    user = data["user"]
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    joined = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))

    total = commits = prs = 0
    per_day = {}
    by_day = [0] * 7  # Monday first
    states = {"merged": 0, "open": 0, "closed": 0}
    pr_repos = set()
    for a, b in windows(joined, now + dt.timedelta(days=1)):  # GitHub files commits under the author's local date
        c = graphql(YEAR, {"login": login, "from": a.isoformat(), "to": b.isoformat()})["user"]["contributionsCollection"]
        total += c["contributionCalendar"]["totalContributions"]
        commits += c["totalCommitContributions"]
        prs += c["totalPullRequestContributions"]
        for w in c["contributionCalendar"]["weeks"]:
            for x in w["contributionDays"]:  # a day on a window's edge comes in two parts
                per_day[x["date"]] = per_day.get(x["date"], 0) + x["contributionCount"]
        for repo in c["commitContributionsByRepository"]:
            for n in repo["contributions"]["nodes"]:
                by_day[dt.date.fromisoformat(n["occurredAt"][:10]).weekday()] += n["commitCount"]
        for n in c["pullRequestContributions"]["nodes"]:
            p = n["pullRequest"]
            states["merged" if p["merged"] else p["state"].lower()] += 1
            pr_repos.add(p["repository"]["nameWithOwner"])

    oss = []
    for pr in data["search"]["nodes"]:
        repo = pr.get("repository")
        if not repo or repo["isPrivate"] or repo["stargazerCount"] < MIN_STARS:
            continue
        if pr["state"] == "CLOSED" and not pr["merged"]:
            continue
        oss.append({
            "repo": repo["nameWithOwner"], "stars": repo["stargazerCount"],
            "language": (repo["primaryLanguage"] or {}).get("name", ""),
            "number": pr["number"], "title": pr["title"], "url": pr["url"],
            "status": "MERGED" if pr["merged"] else "REVIEW",
            "opened": local_day(pr["createdAt"]), "merged": local_day(pr["mergedAt"]),
            "additions": pr["additions"], "deletions": pr["deletions"], "files": pr["changedFiles"],
        })

    today = now.astimezone(TZ).date()
    best_date = max(per_day, key=lambda k: (per_day[k], k))
    result = {
        "login": login,
        "as_of": now.astimezone(TZ).date().isoformat(),
        "joined": joined.date().isoformat(),
        "contributions": total,
        "commits": commits,
        "prs": prs,
        "repos": user["repositories"]["totalCount"],
        # 12 rolling weeks; the last one is the 7 days up to today
        "weeks": [sum(per_day.get((today - dt.timedelta(days=7 * (11 - i) + k)).isoformat(), 0) for k in range(7)) for i in range(12)],
        "best_day": {"date": best_date, "count": per_day[best_date]},
        "commit_days": by_day,
        "pr_states": states,
        "pr_repos": len(pr_repos),
        "open_source": oss,
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    print(json.dumps({k: v for k, v in result.items() if k != "open_source"}),
          [f"{p['repo']}#{p['number']} {p['status']}" for p in oss])


if __name__ == "__main__":
    main(*sys.argv[1:])
