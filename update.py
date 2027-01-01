import json, os, re, urllib.request

USER = "Nidhi0247"

# Custom title and fallback description (used when a repo has no description)
OVERRIDES = {
    "Dynamic-Effort-Estimator": ("Dynamic Effort Estimator", "Exploring intelligent approaches to software effort estimation."),
    "Reverse-Reality": ("Prompt Breaker", "A JavaScript-based project exploring prompt engineering."),
    "Snitch-Sales-Insights": ("Snitch Sales Insights", "Python-based sales data analysis and insights."),
    "Langgraph-Playground": ("LangGraph Playground", "Exploring LLMs, LangGraph and AI workflows."),
    "DSA": ("DSA in C++", "Practising data structures and algorithms through problem-solving."),
}
ICONS = {"Python": "python", "C++": "cpp", "JavaScript": "js", "HTML": "html", "CSS": "css",
         "TypeScript": "ts", "Java": "java", "C": "c", "Go": "go", "Rust": "rust"}
BASE_ICONS = ["python", "cpp", "js", "html", "css"]

QUERY = """query($login: String!) { user(login: $login) {
  bio
  pinnedItems(first: 6, types: REPOSITORY) { nodes { ... on Repository {
    name url description isPrivate } } }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false,
               orderBy: {field: PUSHED_AT, direction: DESC}) {
    nodes { name url description primaryLanguage { name } } }
} }"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


def replace(text, name, content):
    pattern = rf"(<!-- {name}:START -->\n).*?(\n<!-- {name}:END -->)"
    new, count = re.subn(pattern, lambda m: m[1] + content + m[2], text, flags=re.S)
    if not count:
        raise SystemExit(f"Markers for {name} not found in README.md")
    return new


def clean(s):
    return " ".join(s.split()).replace("|", "\\|")


def render(readme, user):
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != USER.lower()]

    if user.get("bio"):
        readme = replace(readme, "BIO", user["bio"].strip())

    icons = BASE_ICONS[:]
    for r in repos:
        icon = ICONS.get((r.get("primaryLanguage") or {}).get("name"))
        if icon and icon not in icons:
            icons.append(icon)
    readme = replace(readme, "LANGS",
                     f'<p>\n  <img src="https://skillicons.dev/icons?i={",".join(icons)}" />\n</p>')

    pinned = [r for r in user["pinnedItems"]["nodes"]
              if not r.get("isPrivate") and r["name"].lower() != USER.lower()]
    projects = pinned or repos[:5]
    if projects:
        rows = ["| Project | Description |", "| --- | --- |"]
        for r in projects:
            title, fallback = OVERRIDES.get(r["name"], (r["name"].replace("-", " "), "-"))
            rows.append(f"| [{title}]({r['url']}) | {clean(r['description'] or fallback)} |")
        readme = replace(readme, "PROJECTS", "\n".join(rows))
    return readme


if __name__ == "__main__":
    with open("README.md", encoding="utf-8") as f:
        old = f.read()
    new = render(old, fetch())
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(new)
