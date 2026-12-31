"""Auto-update all profile README panels (hero, about, links, featured projects, tools)
and README.md directly from live GitHub data + profile.json.

Standard library only (Python 3.9+). Uses bundled SIL OFL fonts in scripts/fonts/.

Usage:
    GITHUB_TOKEN=... python3 scripts/update_profile.py <github-user> [profile-repo-dir]
"""
import base64
import datetime as dt
import html
import json
import math
import os
import pathlib
import re
import sys
import textwrap
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
FONTS_DIR = HERE / "fonts"


def esc(s):
    return html.escape(str(s), quote=True)


def load_font(name):
    return base64.b64encode((FONTS_DIR / name).read_bytes()).decode()


FONTS = f"""<style>
@font-face{{font-family:SG;font-weight:700;src:url(data:font/woff2;base64,{load_font("space-grotesk-latin-700-normal.woff2")}) format('woff2')}}
@font-face{{font-family:SG;font-weight:500;src:url(data:font/woff2;base64,{load_font("space-grotesk-latin-500-normal.woff2")}) format('woff2')}}
@font-face{{font-family:IN;font-weight:500;src:url(data:font/woff2;base64,{load_font("inter-latin-500-normal.woff2")}) format('woff2')}}
.sg{{font-family:SG,'Segoe UI',sans-serif;font-weight:700}}
.sg5{{font-family:SG,'Segoe UI',sans-serif;font-weight:500}}
.in{{font-family:IN,'Segoe UI',sans-serif;font-weight:500}}
</style>"""
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-weight="600"'
BG = ('<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#161c4e"/>'
      '<stop offset=".55" stop-color="#0b1030"/><stop offset="1" stop-color="#060a16"/></linearGradient>')
CYAN, VIOLET, ORANGE = "#3de0ff", "#8b6cff", "#ff7a45"
BLUR = '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>'
LINK_COLORS = {
    "instagram": "#ff5c8a",
    "youtube": "#ff4444",
    "linkedin": "#4ea3ff",
    "x": "#e8e8ef",
    "website": CYAN,
    "github": "#e8e8ef",
}

# Ordered category layout for skillicons.dev IDs (every ID below verified valid on skillicons.dev)
ORDERED_TOOLS = [
    # Languages
    "py", "ts", "js", "dart", "html", "css", "cpp", "c", "java", "go", "rust",
    "kotlin", "swift", "ruby", "php", "cs", "bash",
    # Frontend, styling & mobile
    "react", "nextjs", "angular", "vue", "svelte", "astro",
    "tailwind", "bootstrap", "sass", "vite", "webpack", "threejs", "redux",
    "flutter", "androidstudio", "electron",
    # Backend & APIs
    "nodejs", "express", "nestjs", "django", "flask", "fastapi", "spring",
    "laravel", "graphql", "prisma", "rabbitmq", "kafka",
    # Databases & Cloud / BaaS
    "mongodb", "mysql", "postgres", "sqlite", "redis", "elasticsearch",
    "supabase", "firebase", "aws", "gcp", "azure", "cloudflare",
    # AI / ML & Computer Vision
    "tensorflow", "pytorch", "opencv", "sklearn",
    # DevOps, Deployment, Testing & Tooling
    "docker", "kubernetes", "terraform", "nginx", "vercel", "netlify",
    "vitest", "jest", "cypress", "sentry", "postman",
    "git", "github", "githubactions", "linux",
]

# GitHub Linguist language -> skillicons.dev ID
LANG_TO_ICON = {
    "python": "py",
    "typescript": "ts",
    "javascript": "js",
    "dart": "dart",
    "html": "html",
    "css": "css",
    "scss": "sass",
    "sass": "sass",
    "c++": "cpp",
    "c": "c",
    "java": "java",
    "go": "go",
    "rust": "rust",
    "kotlin": "kotlin",
    "swift": "swift",
    "ruby": "ruby",
    "php": "php",
    "c#": "cs",
    "shell": "bash",
    "bash": "bash",
    "dockerfile": "docker",
    "plpgsql": "postgres",
}

# npm package -> skillicons.dev ID
NPM_TO_ICON = {
    "react": "react",
    "react-dom": "react",
    "next": "nextjs",
    "@angular/core": "angular",
    "vue": "vue",
    "svelte": "svelte",
    "astro": "astro",
    "tailwindcss": "tailwind",
    "@tailwindcss/vite": "tailwind",
    "@tailwindcss/postcss": "tailwind",
    "bootstrap": "bootstrap",
    "sass": "sass",
    "vite": "vite",
    "webpack": "webpack",
    "three": "threejs",
    "@react-three/fiber": "threejs",
    "@react-three/drei": "threejs",
    "redux": "redux",
    "@reduxjs/toolkit": "redux",
    "express": "express",
    "@nestjs/core": "nestjs",
    "graphql": "graphql",
    "@apollo/client": "graphql",
    "prisma": "prisma",
    "@prisma/client": "prisma",
    "mongoose": "mongodb",
    "mongodb": "mongodb",
    "pg": "postgres",
    "mysql2": "mysql",
    "redis": "redis",
    "ioredis": "redis",
    "sqlite3": "sqlite",
    "@supabase/supabase-js": "supabase",
    "@supabase/ssr": "supabase",
    "firebase": "firebase",
    "firebase-admin": "firebase",
    "electron": "electron",
    "typescript": "ts",
    "vitest": "vitest",
    "jest": "jest",
    "cypress": "cypress",
    "@sentry/react": "sentry",
    "@sentry/nextjs": "sentry",
    "@sentry/node": "sentry",
}

# Python package prefix -> skillicons.dev ID
PY_TO_ICON = {
    "django": "django",
    "djangorestframework": "django",
    "flask": "flask",
    "fastapi": "fastapi",
    "tensorflow": "tensorflow",
    "torch": "pytorch",
    "pytorch": "pytorch",
    "opencv": "opencv",
    "cv2": "opencv",
    "scikit-learn": "sklearn",
    "sklearn": "sklearn",
    "psycopg2": "postgres",
    "psycopg": "postgres",
    "asyncpg": "postgres",
    "mysqlclient": "mysql",
    "mysql-connector": "mysql",
    "pymysql": "mysql",
    "pymongo": "mongodb",
    "motor": "mongodb",
    "redis": "redis",
    "sentry-sdk": "sentry",
    "firebase-admin": "firebase",
    "supabase": "supabase",
    "boto3": "aws",
    "google-cloud": "gcp",
    "azure": "azure",
    "elasticsearch": "elasticsearch",
    "graphene": "graphql",
    "strawberry": "graphql",
}

# Docker Compose image keyword -> skillicons.dev ID
IMAGE_TO_ICON = {
    "postgres": "postgres",
    "mysql": "mysql",
    "mariadb": "mysql",
    "mongo": "mongodb",
    "redis": "redis",
    "nginx": "nginx",
    "rabbitmq": "rabbitmq",
    "kafka": "kafka",
    "elasticsearch": "elasticsearch",
}

# Repo-wide boilerplate files from Flutter cross-platform scaffolds shouldn't flood skills
FLUTTER_SCAFFOLD_LANGS = {"kotlin", "swift", "ruby", "objective-c", "cmake"}

GRAPHQL_QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    name
    login
    bio
    blog: websiteUrl
    company
    location
    pinnedItems(first: 4, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          isFork
          isPrivate
        }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        description
        url
        defaultBranchRef { name }
        stargazerCount
        forkCount
        pushedAt
        isArchived
        primaryLanguage { name color }
        languages(first: 15, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def gh_request(url, token, data=None):
    headers = {
        "User-Agent": "github-profile-alive-auto",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.load(resp)


def fetch_graphql(login, token):
    repos, after, user = [], None, None
    while True:
        payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login, "after": after}}).encode()
        res = gh_request("https://api.github.com/graphql", token, data=payload)
        if res.get("errors"):
            raise SystemExit(f"GitHub GraphQL error: {res['errors']}")
        user = res["data"]["user"]
        page = user["repositories"]
        repos.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    pinned = [n["name"] for n in user["pinnedItems"]["nodes"] if n and not n.get("isFork") and not n.get("isPrivate")]
    return user, repos, pinned


def safe_gh_json(path, token):
    try:
        return gh_request(f"https://api.github.com{path}", token)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def fetch_file_text(login, repo, path, token):
    obj = safe_gh_json(f"/repos/{login}/{repo}/contents/{path}", token)
    if not obj or not obj.get("content"):
        return ""
    try:
        return base64.b64decode(obj["content"]).decode("utf-8", "ignore")
    except Exception:
        return ""


def clean_readme_summary(md_text):
    """Extract the first clean descriptive sentence from a repository README."""
    if not md_text:
        return ""
    text = re.sub(r"```.*?```", " ", md_text, flags=re.S)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    lines = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            if lines:
                break
            continue
        if s.startswith(("#", "![", "[![", "---", "***", "|", ">", "```")):
            continue
        if re.match(r"^(live\s+demo|demo|github|website|screenshot|note)\b[:\*]*", s, re.I):
            continue
        if s.startswith(("- ", "* ", "+ ", "1.")):
            continue
        # Strip inline markdown links, bold/italic, inline code, URLs
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        s = re.sub(r"https?://\S+", "", s)
        s = re.sub(r"[*_`~]", "", s)
        s = re.sub(r"\s+", " ", s).strip()
        if len(s) >= 24:
            lines.append(s)
    if not lines:
        return ""
    joined = " ".join(lines)
    # Remove leading decorative symbols/emojis
    joined = re.sub(r"^[^\w]+", "", joined).strip()
    m = re.match(r"(.{30,96}?[.!?])(?:\s|$)", joined)
    if m:
        return m.group(1)
    return textwrap.shorten(joined, 90, placeholder="...")


def scan_repo_tools(login, repos, token, base_tools=(), extra_tools=()):
    """Inspect all non-fork owner repos (languages, manifests, Dockerfiles, workflows)."""
    found = set(base_tools) | set(extra_tools)
    for r in repos:
        name = r["name"]
        lang_names = {e["node"]["name"].lower() for e in r["languages"]["edges"] if e["size"] > 0}
        is_flutter = False
        branch = (r.get("defaultBranchRef") or {}).get("name")
        paths = []
        if branch:
            tree = safe_gh_json(f"/repos/{login}/{name}/git/trees/{branch}?recursive=1", token)
            if tree and isinstance(tree.get("tree"), list):
                paths = [t["path"] for t in tree["tree"] if t.get("type") == "blob" and "node_modules/" not in t["path"]]

        low_paths = {p.lower(): p for p in paths}
        if "pubspec.yaml" in low_paths or any(p.endswith("/pubspec.yaml") for p in low_paths):
            is_flutter = True
            found.add("flutter")

        for ln in lang_names:
            if is_flutter and ln in FLUTTER_SCAFFOLD_LANGS:
                continue
            if ln in LANG_TO_ICON:
                found.add(LANG_TO_ICON[ln])

        for lp, orig in low_paths.items():
            if lp.startswith(".github/workflows/") and lp.endswith((".yml", ".yaml")):
                found.add("githubactions")
            base = lp.rsplit("/", 1)[-1]
            if base == "dockerfile":
                found.add("docker")
            elif base == "vercel.json":
                found.add("vercel")
            elif base == "netlify.toml":
                found.add("netlify")
            elif base in ("wrangler.toml", "wrangler.jsonc"):
                found.add("cloudflare")
            elif base == "go.mod":
                found.add("go")
            elif base == "cargo.toml":
                found.add("rust")
            elif base == "firebase.json":
                found.add("firebase")
            elif lp.endswith("supabase/config.toml"):
                found.add("supabase")
            elif base in ("next.config.js", "next.config.mjs", "next.config.ts"):
                found.add("nextjs")
            elif base in ("vite.config.js", "vite.config.ts", "vite.config.mjs"):
                found.add("vite")
            elif base in ("tailwind.config.js", "tailwind.config.ts", "tailwind.config.cjs"):
                found.add("tailwind")
            elif base == "angular.json":
                found.add("angular")
            elif base == "manage.py":
                found.add("django")
            elif base == "tsconfig.json":
                found.add("ts")

        # Parse manifest files (limit depth/count per repo so Action runs stay fast)
        manifests = [
            orig for lp, orig in low_paths.items()
            if lp.rsplit("/", 1)[-1] in ("package.json", "requirements.txt", "pubspec.yaml", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")
            and orig.count("/") <= 2
        ][:12]

        for path in manifests:
            fname = path.lower().rsplit("/", 1)[-1]
            txt = fetch_file_text(login, name, path, token)
            if not txt:
                continue
            if fname == "package.json":
                try:
                    pj = json.loads(txt)
                except json.JSONDecodeError:
                    continue
                deps = set((pj.get("dependencies") or {}).keys()) | set((pj.get("devDependencies") or {}).keys())
                if deps:
                    found.add("nodejs")
                for dep in deps:
                    dl = dep.lower()
                    if dl in NPM_TO_ICON:
                        found.add(NPM_TO_ICON[dl])
            elif fname == "requirements.txt":
                found.add("py")
                for raw in txt.splitlines():
                    line = raw.split("#", 1)[0].strip().lower()
                    if not line:
                        continue
                    pkg = re.split(r"[=<>!~\[;\s]", line, maxsplit=1)[0]
                    for prefix, icon_id in PY_TO_ICON.items():
                        if pkg == prefix or pkg.startswith(prefix + "-") or pkg.startswith(prefix + "_"):
                            found.add(icon_id)
            elif fname == "pubspec.yaml":
                low_txt = txt.lower()
                found.add("flutter")
                found.add("dart")
                if any(k in low_txt for k in ("firebase_core", "firebase_auth", "cloud_firestore", "firebase_storage")):
                    found.add("firebase")
                if "supabase_flutter" in low_txt:
                    found.add("supabase")
                if "graphql_flutter" in low_txt:
                    found.add("graphql")
            elif fname in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
                found.add("docker")
                for raw in txt.splitlines():
                    if "image:" in raw.lower():
                        img = raw.lower()
                        for kw, icon_id in IMAGE_TO_ICON.items():
                            if kw in img:
                                found.add(icon_id)

    # Order deterministically by category list, keeping any unknown custom IDs at the end
    ordered = [t for t in ORDERED_TOOLS if t in found]
    return ordered


def humanize_repo(name, display_map):
    if name in display_map:
        return display_map[name]
    return name.replace("_", " ").replace("-", " ")


def select_featured(login, repos, pinned, cfg, token):
    exclude = {login.lower(), *(r.lower() for r in cfg.get("exclude_repos", []))}
    by_name = {r["name"]: r for r in repos}
    overrides = cfg.get("featured_overrides", [])
    chosen = []
    seen = set()

    for nm in list(overrides) + list(pinned):
        if nm in by_name and nm.lower() not in exclude and nm not in seen and not by_name[nm].get("isArchived"):
            chosen.append(by_name[nm])
            seen.add(nm)
            if len(chosen) == 4:
                break

    now = dt.datetime.now(dt.timezone.utc)

    def score(r):
        pushed = dt.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))
        age_days = max(0, (now - pushed).days)
        s = r["stargazerCount"] * 100 + r["forkCount"] * 40
        if r.get("description"):
            s += 30
        if r.get("primaryLanguage"):
            s += 20
        if r["languages"]["edges"]:
            s += 15
        if age_days <= 30:
            s += 25
        elif age_days <= 90:
            s += 15
        elif age_days <= 180:
            s += 5
        return (s, r["pushedAt"])

    remaining = [r for r in repos if r["name"] not in seen and r["name"].lower() not in exclude and not r.get("isArchived")]
    remaining.sort(key=score, reverse=True)
    for r in remaining:
        if len(chosen) == 4:
            break
        chosen.append(r)
        seen.add(r["name"])

    manual_descs = cfg.get("project_descriptions", {})
    projects = []
    for r in chosen:
        nm = r["name"]
        desc = manual_descs.get(nm) or (r.get("description") or "").strip()
        if not desc:
            rd = safe_gh_json(f"/repos/{login}/{nm}/readme", token)
            if rd and rd.get("content"):
                try:
                    desc = clean_readme_summary(base64.b64decode(rd["content"]).decode("utf-8", "ignore"))
                except Exception:
                    desc = ""
        pl = r.get("primaryLanguage") or {}
        lang = pl.get("name") or ""
        color = pl.get("color") or "#8a8a99"
        if not desc:
            desc = f"{lang} project." if lang else "Open-source project."
        projects.append({
            "repo": nm,
            "description": desc,
            "language": lang,
            "language_color": color,
            "url": r["url"],
        })
    return projects


def fit(text, size, max_w, em=0.56):
    return round(min(size, max_w / max(1, len(text) * em)), 1)


def blob(cx, cy, r, color, dx, dy, dur):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity=".55" filter="url(#blur)">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} {dy};0 0" dur="{dur}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/></circle>')


def panel(W, H, title, body, label, A, sub=""):
    head = f'<text x="34" y="44" {MONO} font-size="15" fill="{A}">{esc(title)}</text>' if title else ""
    right = f'<text x="{W - 34}" y="44" class="in" font-size="15" fill="#9aa0c4" text-anchor="end">{esc(sub)}</text>' if sub else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(label)}">'
            f'{FONTS}<defs>{BG}{BLUR}<clipPath id="pc"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
            f'<pattern id="pd" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#ffffff" fill-opacity=".06"/></pattern></defs>'
            f'<g clip-path="url(#pc)"><rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#pd)"/>{head}{right}{body}</g>'
            f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>')


def hero(p, A):
    W, H = 1200, 400
    name = p["name"]
    ns = fit(name, 92, 800, 0.58)
    roles = " / ".join(p["roles"])
    rs = fit(roles, 29, 860, 0.5)
    role_svg = f' <tspan fill="{A}">/</tspan> '.join(esc(r) for r in p["roles"])
    rings = ""
    for i, (r, dur, c) in enumerate([(70, 14, A), (112, 22, CYAN), (154, 30, VIOLET), (196, 40, ORANGE)]):
        dash = ' stroke-dasharray="3 9"' if i % 2 else ""
        rings += (f'<g><circle r="{r}" fill="none" stroke="#ffffff" stroke-opacity=".14" stroke-width="1.4"{dash}/>'
                  f'<circle cx="{r}" cy="0" r="{7 - i}" fill="{c}"><animate attributeName="opacity" values="1;.45;1" dur="2.4s" repeatCount="indefinite" begin="{i * .4}s"/></circle>'
                  f'<animateTransform attributeName="transform" type="rotate" from="{i * 70} 0 0" to="{i * 70 + (360 if i % 2 == 0 else -360)} 0 0" dur="{dur}s" repeatCount="indefinite"/></g>')
    chips, x = "", 64
    for k, chip in enumerate(p.get("chips", [])[:2]):
        w = round(len(chip) * 10.6 + (44 if k == 0 else 66))
        if k == 0:
            chips += (f'<rect x="{x}" y="300" width="{w}" height="44" rx="22" fill="{A}"/>'
                      f'<text x="{x + w / 2}" y="328" text-anchor="middle" fill="#111" font-weight="700">{esc(chip)}</text>')
        else:
            chips += (f'<rect x="{x}" y="300" width="{w}" height="44" rx="22" fill="none" stroke="#ffffff" stroke-opacity=".28"/>'
                      f'<circle cx="{x + 24}" cy="322" r="6" fill="#3ddc84"><animate attributeName="r" values="6;9;6" dur="1.6s" repeatCount="indefinite"/></circle>'
                      f'<text x="{x + 40}" y="328" fill="#e8e8ef">{esc(chip)}</text>')
        x += w + 14
    cmd = "whoami"
    cw = len(cmd) * 15.4
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(name)}. {esc(roles)}.">
{FONTS}<defs>{BG}{BLUR}<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#ffffff" fill-opacity=".09"/></pattern>
<linearGradient id="name" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset=".45" stop-color="#ffffff"/>
<stop offset=".55" stop-color="{A}"><animate attributeName="offset" values="-.2;1.2" dur="4.5s" repeatCount="indefinite"/></stop>
<stop offset=".65" stop-color="#ffffff"><animate attributeName="offset" values="-.1;1.3" dur="4.5s" repeatCount="indefinite"/></stop><stop offset="1" stop-color="#ffffff"/></linearGradient>
<clipPath id="typed"><rect x="122" y="70" height="40" width="0"><animate attributeName="width" values="0;0;{cw};{cw};0" keyTimes="0;.08;.3;.9;1" dur="7s" repeatCount="indefinite"/></rect></clipPath></defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>
{blob(180, 60, 170, VIOLET, 60, 40, 11)}{blob(980, 330, 190, "#1aa6c4", -70, -30, 13)}{blob(620, 420, 150, A, 50, -50, 9)}
<rect width="{W}" height="{H}" fill="url(#dots)"/>
<g {MONO} font-size="25"><text x="64" y="98" fill="{A}">~ $</text><text x="124" y="98" fill="#e8e8ef" clip-path="url(#typed)">{cmd}</text>
<rect x="124" y="76" width="13" height="28" fill="{A}"><animate attributeName="x" values="124;124;{126 + cw};{126 + cw};124" keyTimes="0;.08;.3;.9;1" dur="7s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect></g>
<text x="60" y="208" class="sg" font-size="{ns}" letter-spacing="-2" fill="url(#name)">{esc(name)}</text>
<text x="64" y="262" class="sg5" font-size="{rs}" fill="#c9c9d3">{role_svg}</text>
<g class="in" font-size="19">{chips}</g>
<g transform="translate(985 205)">{rings}<circle r="26" fill="{A}"/><text y="8" text-anchor="middle" {MONO} font-size="20" fill="#111">&lt;/&gt;</text></g></g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="22" fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>"""


def about(p, A):
    W = 1200
    lines = textwrap.wrap(p["about"], 84)[:5]
    H = 172 + len(lines) * 30 + (60 if p.get("now") else 20)
    heads = p.get("headlines") or [p["roles"][0]]
    step, T = 3.2, 3.2 * len(heads)
    rot = ""
    for i, line in enumerate(heads):
        a, b = i * step / T, (i + 1) * step / T
        kt = f"0;{a:.4f};{a + .03:.4f};{max(b - .03, a + .04):.4f};{b:.4f};1"
        rot += (f'<text x="34" y="100" class="sg" font-size="{fit(line, 34, 1120, .55)}" fill="#ffffff" opacity="{1 if len(heads) == 1 else 0}">{esc(line)}'
                + ("" if len(heads) == 1 else
                   f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'
                   f'<animateTransform attributeName="transform" type="translate" values="0 18;0 18;0 0;0 0;0 -14;0 -14" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>')
                + "</text>")
    bar = f'<rect x="34" y="122" width="64" height="4" rx="2" fill="{A}"><animate attributeName="width" values="64;180;64" dur="{step}s" repeatCount="indefinite"/></rect>'
    text = "".join(f'<text x="34" y="{172 + i * 30}" class="in" font-size="20" fill="#c9cde6">{esc(t)}</text>' for i, t in enumerate(lines))
    now = ""
    if p.get("now"):
        now_txt = p["now"]
        ns = fit("Right now: " + now_txt, 19, 1100, 0.52)
        now = (f'<rect x="34" y="{H - 52}" width="12" height="12" rx="6" fill="#3ddc84"><animate attributeName="opacity" values="1;.35;1" dur="1.6s" repeatCount="indefinite"/></rect>'
               f'<text x="56" y="{H - 41}" class="in" font-size="{ns}" fill="#ffffff"><tspan font-weight="700">Right now:</tspan> {esc(now_txt)}</text>')
    body = blob(1060, 40, 160, VIOLET, -40, 30, 12) + blob(1150, H, 140, "#1aa6c4", -30, -20, 10) + rot + bar + text + now
    label = " ".join(heads) + " " + p["about"] + (f" Right now: {p['now']}" if p.get("now") else "")
    return panel(W, H, "~/about", body, label, A), label


def icon(kind, c):
    if kind == "instagram":
        return f'<rect x="-13" y="-13" width="26" height="26" rx="8" fill="none" stroke="{c}" stroke-width="2.6"/><circle r="6" fill="none" stroke="{c}" stroke-width="2.6"/><circle cx="7.5" cy="-7.5" r="1.8" fill="{c}"/>'
    if kind == "youtube":
        return f'<rect x="-15" y="-11" width="30" height="22" rx="7" fill="{c}"/><polygon points="-4,-6 7,0 -4,6" fill="#0b1030"/>'
    if kind == "linkedin":
        return f'<rect x="-13" y="-13" width="26" height="26" rx="5" fill="{c}"/><text y="7" text-anchor="middle" class="sg" font-size="17" fill="#0b1030">in</text>'
    if kind == "x":
        return f'<path d="M-10 -11 L10 11 M10 -11 L-10 11" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
    if kind == "website":
        return f'<circle r="13" fill="none" stroke="{c}" stroke-width="2.4"/><ellipse rx="6" ry="13" fill="none" stroke="{c}" stroke-width="2"/><path d="M-13 0 H13" stroke="{c}" stroke-width="2"/>'
    if kind == "guides":
        return f'<path d="M-13 -11 h10 q3 0 3 3 v20 q0 -3 -3 -3 h-10 Z M13 -11 h-10 q-3 0 -3 3 v20 q0 -3 3 -3 h10 Z" fill="none" stroke="{c}" stroke-width="2.4" stroke-linejoin="round"/>'
    return f'<text y="8" text-anchor="middle" {MONO} font-size="20" fill="{c}">&lt;/&gt;</text>'


def link_button(link, A):
    W, H = 390, 84
    c = LINK_COLORS.get(link["kind"], A)
    handle = link["handle"]
    body = (f'<circle cx="52" cy="{H / 2}" r="26" fill="{c}" fill-opacity=".14"><animate attributeName="r" values="24;28;24" dur="2.4s" repeatCount="indefinite"/></circle>'
            f'<g transform="translate(52 {H / 2})">{icon(link["kind"], c)}</g>'
            f'<text x="94" y="36" class="in" font-size="15" fill="#9aa0c4">{esc(link["label"])}</text>'
            f'<text x="94" y="62" class="sg" font-size="{fit(handle, 22, 240, .56)}" fill="#ffffff">{esc(handle)}</text>'
            f'<text x="{W - 26}" y="{H / 2 + 7}" {MONO} font-size="20" fill="{c}" text-anchor="end">-&gt;</text>')
    return panel(W, H, "", body, f'{link["label"]} {handle}', A)


def header(title, sub, A):
    W, H = 1200, 64
    body = (f'<text x="34" y="40" {MONO} font-size="17" fill="{A}">{esc(title)}</text>'
            f'<text x="{W - 34}" y="40" class="in" font-size="15" fill="#9aa0c4" text-anchor="end">{esc(sub)}</text>'
            f'<rect y="{H - 3}" width="260" height="3" fill="{A}" opacity=".7"><animate attributeName="x" values="-260;{W}" dur="5s" repeatCount="indefinite"/></rect>')
    return panel(W, H, "", body, f"{title}: {sub}", A)


def card(pr, acc):
    W, H = 580, 190
    name = pr["repo"]
    lines = textwrap.wrap(pr.get("description", ""), 46)
    if len(lines) > 2:
        lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), 46, placeholder="...")]
    lang, lc = pr.get("language", ""), pr.get("language_color", "#8a8a99")
    desc = "".join(f'<text x="30" y="{98 + i * 26}" class="in" font-size="17.5" fill="#b4b4c0">{esc(t)}</text>' for i, t in enumerate(lines))
    lang_svg = f'<circle cx="38" cy="160" r="7" fill="{lc}"/><text x="54" y="166" class="in" font-size="16" fill="#d0d0da">{esc(lang)}</text>' if lang else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(name)}: {esc(pr.get("description", ""))}">'
            f'{FONTS}<defs>{BG}<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
            f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{acc}" stop-opacity="0"/><stop offset=".5" stop-color="{acc}" stop-opacity=".9"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></linearGradient></defs>'
            f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#bg)"/><circle cx="{W - 40}" cy="-10" r="120" fill="{acc}" opacity=".13"/>'
            f'<rect y="0" width="220" height="3" fill="url(#g)"><animate attributeName="x" values="-220;{W}" dur="3.2s" repeatCount="indefinite"/></rect>'
            f'<text x="30" y="58" class="sg" font-size="{fit(name, 30, 520, .56)}" letter-spacing="-.5" fill="#fff">{esc(name)}</text>{desc}{lang_svg}'
            f'<text x="{W - 30}" y="166" text-anchor="end" {MONO} font-size="16" fill="{acc}">open repo -&gt;</text></g>'
            f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/></svg>')


def best_perline(n):
    if n <= 12:
        return n
    return min(range(10, 15), key=lambda p: ((-n) % p, abs(p - 12)))


def tools_panel(ids, A, sub):
    W = 1200
    n = len(ids)
    per = best_perline(n)
    req = urllib.request.Request(
        f"https://skillicons.dev/icons?i={','.join(ids)}&perline={per}",
        headers={"User-Agent": "github-profile-alive"},
    )
    raw_svg = urllib.request.urlopen(req, timeout=30).read().decode()
    m = re.search(r'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"', raw_svg)
    iw = min(per * 75, 1080)
    if m:
        vb_w, vb_h = float(m.group(1)), float(m.group(2))
        ih = round(iw * vb_h / vb_w, 1)
    else:
        rows = math.ceil(n / per)
        ih = rows * (iw / per)
    H = round(76 + ih + 34)
    icons = base64.b64encode(raw_svg.encode()).decode()
    body = f'<image x="{(W - iw) / 2:.1f}" y="72" width="{iw:.1f}" height="{ih:.1f}" href="data:image/svg+xml;base64,{icons}"/>'
    return panel(W, H, "~/tools", body, "Tools I use: " + ", ".join(ids), A, sub=sub)


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit("Usage: GITHUB_TOKEN=... python3 scripts/update_profile.py <github-user> [profile-repo-dir]")
    login = args[0]
    out = pathlib.Path(args[1]) if len(args) > 1 else HERE.parent
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")

    cfg_path = out / "profile.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {"username": login}
    A = cfg.get("accent", "#d7ff3c")

    user, repos, pinned = fetch_graphql(login, token)
    active_repos = [r for r in repos if r["name"].lower() != login.lower() and not r.get("isArchived")]

    # Aggregate top languages across all owned non-fork repos
    lang_totals = {}
    for r in active_repos:
        for e in r["languages"]["edges"]:
            nm = e["node"]["name"]
            lang_totals[nm] = lang_totals.get(nm, 0) + e["size"]
    top_langs = [nm for nm, _ in sorted(lang_totals.items(), key=lambda kv: -kv[1])]

    display_map = cfg.get("repo_display_names", {})

    # 1. Hero
    hero_cfg = dict(cfg)
    if cfg.get("auto_hero", True) and user.get("name"):
        hero_cfg["name"] = user["name"]
    hero_cfg.setdefault("name", login)
    hero_cfg.setdefault("roles", ["Software Developer"])

    # 2. Featured projects
    if cfg.get("auto_projects", True):
        projects = select_featured(login, repos, pinned, cfg, token)
    else:
        projects = cfg.get("projects", [])[:4]

    # 3. About (rotating headlines + right now)
    about_cfg = dict(cfg)
    if cfg.get("auto_about", True) and active_repos:
        base_heads = list(cfg.get("headlines") or [])
        lead = base_heads[0] if base_heads else f"I build {', '.join(top_langs[:3])} software."
        shipped_names = [humanize_repo(pr["repo"], display_map) for pr in projects[:3]]
        shipped_line = (
            f"Shipped {', '.join(shipped_names[:-1])} & {shipped_names[-1]}."
            if len(shipped_names) > 1
            else f"Shipped {shipped_names[0]}." if shipped_names else ""
        )
        lang_line = f"{len(active_repos)} public repos across {', '.join(top_langs[:3])}." if top_langs else f"{len(active_repos)} public repositories on GitHub."
        about_cfg["headlines"] = [h for h in (lead, shipped_line, lang_line) if h]

        latest = active_repos[0]
        latest_name = humanize_repo(latest["name"], display_map)
        latest_lang = (latest.get("primaryLanguage") or {}).get("name") or ""
        suffix = cfg.get("now_suffix", "and deepening full-stack & AI/ML skills.")
        about_cfg["now"] = (
            f"building {latest_name} ({latest_lang}) {suffix}" if latest_lang else f"building {latest_name} {suffix}"
        )

    # 4. Links
    links = list(cfg.get("links", []))[:4]
    if user.get("blog") and len(links) < 4 and not any(l.get("kind") == "website" for l in links):
        blog_url = user["blog"] if user["blog"].startswith(("http://", "https://")) else "https://" + user["blog"]
        links.append({"kind": "website", "label": "Website", "handle": re.sub(r"^https?://", "", blog_url).rstrip("/"), "url": blog_url})

    # 5. Tools across ALL non-fork repos
    if cfg.get("auto_tools", True):
        tool_ids = scan_repo_tools(
            login,
            repos,
            token,
            base_tools=cfg.get("base_tools", []),
            extra_tools=cfg.get("extra_tools", []),
        )
        tools_sub = f"{len(tool_ids)} tools across {len(active_repos)} repos · auto-detected"
    else:
        tool_ids = cfg.get("tools", [])
        tools_sub = "what I build with"

    # Write SVGs
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for stale in list(assets.glob("link-*.svg")) + list(assets.glob("project-*.svg")):
        stale.unlink()

    (assets / "hero.svg").write_text(hero(hero_cfg, A))
    about_svg, about_label = about(about_cfg, A)
    (assets / "about.svg").write_text(about_svg)
    for i, l in enumerate(links):
        (assets / f"link-{i + 1}.svg").write_text(link_button(l, A))
    accents = [A, CYAN, VIOLET, ORANGE]
    for i, pr in enumerate(projects):
        (assets / f"project-{i + 1}.svg").write_text(card(pr, accents[i % 4]))
    if projects:
        work_sub = f"top {len(projects)} of {len(active_repos)} repos · updated daily"
        (assets / "header-work.svg").write_text(header("~/featured-work", work_sub, A))
    if tool_ids:
        (assets / "tools.svg").write_text(tools_panel(tool_ids, A, tools_sub))

    # Write README.md
    md = [
        f'<p align="center">\n  <img src="assets/hero.svg" width="100%" alt="{esc(hero_cfg["name"])}. {esc(" / ".join(hero_cfg["roles"]))}.">\n</p>',
        f'<p align="center">\n  <img src="assets/about.svg" width="100%" alt="{esc(about_label)}">\n</p>',
    ]
    if links:
        w = 96 // len(links)
        md.append('<p align="center">\n' + "\n".join(
            f'  <a href="{esc(l["url"])}"><img src="assets/link-{i + 1}.svg" width="{w}%" alt="{esc(l["label"])} {esc(l["handle"])}"></a>'
            for i, l in enumerate(links)
        ) + "\n</p>")
    if projects:
        md.append('<p align="center">\n  <img src="assets/header-work.svg" width="100%" alt="Featured work">\n</p>')
        md.append('<p align="center">\n' + "\n".join(
            f'  <a href="{esc(pr.get("url") or f"https://github.com/{login}/{pr["repo"]}")}"><img src="assets/project-{i + 1}.svg" width="49%" alt="{esc(pr["repo"])}: {esc(pr.get("description", ""))}"></a>'
            for i, pr in enumerate(projects)
        ) + "\n</p>")
    if tool_ids:
        md.append(f'<p align="center">\n  <img src="assets/tools.svg" width="100%" alt="Tools I use: {esc(", ".join(tool_ids))}">\n</p>')
    md.append(f'<p align="center">\n  <img src="profile/city-3d.svg" width="100%" alt="{esc(login)}\'s last 12 months of contributions as an animated 3D city, one building per day, with commits, pull requests, stars, forks, repos, best streak and top languages. Updated daily.">\n</p>')
    md.append(f'<p align="center">\n  <img src="profile/fish.svg" width="100%" alt="Fish tank: a fish swims through the empty days of {esc(login)}\'s contribution graph and eats the food in them, while every day with contributions stays. Updated daily.">\n</p>')
    (out / "README.md").write_text("\n\n".join(md) + "\n")

    print(json.dumps({
        "active_repos": len(active_repos),
        "featured": [pr["repo"] for pr in projects],
        "headlines": about_cfg.get("headlines"),
        "now": about_cfg.get("now"),
        "tools_count": len(tool_ids),
        "tools": tool_ids,
    }, indent=2))


if __name__ == "__main__":
    main()
