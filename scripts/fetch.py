"""Everything that comes from the network. GitHub is required; LeetCode and images are optional."""
import base64
import json
import os
import re
import urllib.request

UA = "profile-readme-sync"


def http(url, body=None, headers=None, timeout=30):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode() if body is not None else None,
        headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


QUERY = """query($u:String!,$after:String){user(login:$u){
 login name
 followers{totalCount}
 pullRequests{totalCount}
 pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{...repo}}}
 repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100,after:$after,orderBy:{field:PUSHED_AT,direction:DESC}){
  totalCount pageInfo{hasNextPage endCursor} nodes{isFork isArchived ...repo}}
 contributionsCollection{totalCommitContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount contributionLevel weekday date}}}}
}}
fragment repo on Repository{
 name nameWithOwner url description stargazerCount isPrivate
 usesCustomOpenGraphImage openGraphImageUrl
 languages(first:4,orderBy:{field:SIZE,direction:DESC}){nodes{name}}
 repositoryTopics(first:6){nodes{topic{name}}}
 readme:object(expression:"HEAD:README.md"){...on Blob{text}}
}"""


def graphql(token, variables):
    raw = http("https://api.github.com/graphql", {"query": QUERY, "variables": variables},
               {"Authorization": f"Bearer {token}"})
    out = json.loads(raw)
    if out.get("errors") or not (out.get("data") or {}).get("user"):
        raise RuntimeError(f"GitHub GraphQL failed: {out.get('errors')}")
    return out["data"]["user"]


def streaks(days):
    """(current, longest). An empty *today* does not break the current streak."""
    best = run = 0
    for d in days:
        run = run + 1 if d["count"] else 0
        best = max(best, run)
    tail = days[:-1] if days and not days[-1]["count"] else days
    cur = 0
    for d in reversed(tail):
        if not d["count"]:
            break
        cur += 1
    return cur, best


def first_paragraph(readme):
    """A description for repos that have none: the first real sentence of their README."""
    for block in re.split(r"\n\s*\n", (readme or "").replace("\r", "")):
        b = block.strip()
        if not b or b[0] in "#<![|`>-*=":
            continue
        b = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", b)
        b = re.sub(r"[*_`]", "", " ".join(b.split()))
        if len(b) > 30:
            return b
    return ""


def data_uri(raw):
    kinds = {b"\x89PNG": "image/png", b"\xff\xd8\xff": "image/jpeg", b"GIF8": "image/gif", b"RIFF": "image/webp"}
    for magic, mime in kinds.items():
        if raw.startswith(magic):
            return f"data:{mime};base64,{base64.b64encode(raw).decode()}"
    raise ValueError("not an image")


def project(node, preview=None):
    langs = [n["name"] for n in node["languages"]["nodes"]]
    topics = [n["topic"]["name"] for n in node["repositoryTopics"]["nodes"]]
    stack = langs + [t for t in topics if t.lower() not in {l.lower() for l in langs}]
    return {"name": node["name"], "url": node["url"], "stars": node["stargazerCount"],
            "description": node["description"] or first_paragraph((node.get("readme") or {}).get("text")),
            "stack": stack[:6], "preview": preview}


def github(cfg, token):
    login = cfg["username"]
    user = graphql(token, {"u": login, "after": None})
    repos, page = list(user["repositories"]["nodes"]), user["repositories"]["pageInfo"]
    while page["hasNextPage"]:
        more = graphql(token, {"u": login, "after": page["endCursor"]})["repositories"]
        repos += more["nodes"]
        page = more["pageInfo"]

    pinned = [n for n in user["pinnedItems"]["nodes"] if n and not n.get("isPrivate")]
    source = "pinned"
    if not pinned:
        hidden = [h.lower() for h in cfg["hide_repos"]]
        pinned = [r for r in repos if not r["isFork"] and not r["isArchived"]
                  and r["name"].lower() != login.lower() and not any(h in r["name"].lower() for h in hidden)][:4]
        source = "recent"
    projects = []
    for node in pinned:
        preview = None
        if node["usesCustomOpenGraphImage"]:
            try:
                raw = http(node["openGraphImageUrl"])
                preview = data_uri(raw) if len(raw) < 900_000 else None
            except Exception as e:
                print(f"warning: no preview for {node['name']}: {e}")
        projects.append(project(node, preview))

    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = [[{"count": d["contributionCount"], "level": d["contributionLevel"],
               "weekday": d["weekday"], "date": d["date"]} for d in w["contributionDays"]] for w in cal["weeks"]]
    cur, best = streaks([d for w in weeks for d in w])
    return {
        "followers": user["followers"]["totalCount"],
        "public_repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos if not r["isFork"]),
        "prs": user["pullRequests"]["totalCount"],
        "contributions": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "current_streak": cur, "longest_streak": best,
        "weeks": weeks, "projects": projects, "projects_source": source,
    }


def avatar(cfg, cache):
    """Live avatar from github.com/<user>.png; falls back to the last good copy."""
    try:
        uri = data_uri(http(f"https://github.com/{cfg['username']}.png?size=460"))
    except Exception as e:
        print(f"warning: avatar not refreshed: {e}")
        return cache.read_text() if cache.exists() else None
    return uri


LEETCODE_QUERY = """query($u:String!){matchedUser(username:$u){
 profile{ranking} submitStatsGlobal{acSubmissionNum{difficulty count}}
 userCalendar{streak totalActiveDays} badges{displayName creationDate}}}"""


def parse_leetcode(payload):
    u = payload["data"]["matchedUser"]
    solved = {r["difficulty"]: r["count"] for r in u["submitStatsGlobal"]["acSubmissionNum"]}
    badge = next((b for b in u["badges"] if re.search(r"\b50\b.*days", b["displayName"], re.I)), None)
    return {"solved": solved.get("All"), "easy": solved.get("Easy"), "medium": solved.get("Medium"),
            "hard": solved.get("Hard"), "ranking": u["profile"]["ranking"],
            "active_days": u["userCalendar"]["totalActiveDays"], "streak": u["userCalendar"]["streak"],
            "badge": badge and {"name": badge["displayName"], "date": badge["creationDate"]}}


def leetcode(cfg, cache):
    """Unofficial endpoint: it can block or change at any time, so keep the last good answer."""
    name = cfg.get("leetcode_username")
    if not name:
        return None
    try:
        raw = http("https://leetcode.com/graphql", {"query": LEETCODE_QUERY, "variables": {"u": name}},
                   {"Content-Type": "application/json", "Referer": "https://leetcode.com"})
        return parse_leetcode(json.loads(raw))
    except Exception as e:
        print(f"warning: LeetCode not refreshed: {e}")
        return json.loads(cache.read_text()) if cache.exists() else None


def token():
    t = os.environ.get("GH_TOKEN")
    if not t:
        raise SystemExit("GH_TOKEN is not set")
    return t
