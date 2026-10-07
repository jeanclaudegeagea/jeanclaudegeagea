"""Fetch public GitHub data for the profile's live panels (run by a GitHub Action).
Writes data.json in the same shape the renderers expect. Uses only public information:
public, non-fork repositories you own, their languages, and your contribution calendar."""
import json, os, sys, urllib.request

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


def gql():
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
                                 headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if "errors" in out:
        sys.exit(f"GraphQL error: {out['errors']}")
    return out["data"]["user"]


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
        "counts": [d["contributionCount"] for d in days]}
json.dump(data, open(sys.argv[1] if len(sys.argv) > 1 else "data.json", "w"), indent=1)
print(f"{len(repos)} repos, {sum(data['counts'])} contributions")
