"""Fetch public GitHub data for the profile's live panels (run by a GitHub Action).
Writes data.json in the same shape the renderers expect. Uses only public information:
public, non-fork repositories you own, their languages, and your contribution calendar
(the last 12 months, plus one calendar per calendar year since the account was created)."""
import datetime as dt, json, os, sys, urllib.request

LOGIN = os.environ.get("PROFILE_LOGIN", "jeanclaudegeagea")
TOKEN = os.environ["GITHUB_TOKEN"]
QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      nodes { name stargazerCount pushedAt primaryLanguage { name }
              languages(first: 12, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
    contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount } } } }
  }
}"""


def gql(query=QUERY):
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
                                 headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if "errors" in out:
        sys.exit(f"GraphQL error: {out['errors']}")
    return out["data"]["user"]


def year_calendars(first_year):
    """One contributionsCollection per calendar year (the API allows at most one year per collection)."""
    now = dt.datetime.now(dt.timezone.utc)
    parts = []
    for y in range(first_year, now.year + 1):
        to = now.strftime("%Y-%m-%dT%H:%M:%SZ") if y == now.year else f"{y}-12-31T23:59:59Z"
        parts.append(f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{to}") '
                     "{ contributionCalendar { weeks { contributionDays { date contributionCount } } } }")
    user = gql("query($login: String!) { user(login: $login) { " + " ".join(parts) + " } }")
    years = {}
    for key, coll in user.items():
        y = key[1:]
        days = [d for w in coll["contributionCalendar"]["weeks"] for d in w["contributionDays"] if d["date"][:4] == y]
        if days:
            years[y] = {"start": days[0]["date"], "counts": [d["contributionCount"] for d in days]}
    return years


u = gql()
repos, langs = [], {}
for n in u["repositories"]["nodes"]:
    if n["name"].lower() == LOGIN.lower():          # skip the profile repo itself
        continue
    repos.append({"name": n["name"], "lang": (n["primaryLanguage"] or {}).get("name"), "stars": n["stargazerCount"],
                  "fork": False, "pushed": n["pushedAt"][:10]})
    for e in n["languages"]["edges"]:
        langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
data = {"login": LOGIN, "created": u["createdAt"][:10], "followers": u["followers"]["totalCount"], "repos": repos,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])), "calendar_start": days[0]["date"],
        "counts": [d["contributionCount"] for d in days], "years": year_calendars(int(u["createdAt"][:4]))}
json.dump(data, open(sys.argv[1] if len(sys.argv) > 1 else "data.json", "w"), indent=1)
print(f"{len(repos)} repos, {sum(data['counts'])} contributions, years {', '.join(data['years'])}")
