"""Calm, theme-aware system-design profile README.

Every section is drawn once with colour tokens (@fg, @ac, ...) and written twice: *-light.svg and
*-dark.svg. The README swaps them with <picture> + prefers-color-scheme, which GitHub supports.

Run from the repo root (needs the gh CLI, logged in or with GH_TOKEN set):
  python scripts/build.py                        # every SVG in assets/
  python scripts/build.py --only=status,upstream # just the live sections (what the daily workflow runs)
  python scripts/build.py --readme --preview     # also rewrite README.md and write preview.html
"""
import base64, html, json, os, re, subprocess, sys, urllib.parse, urllib.request
from datetime import date

ARGS = sys.argv[1:]
ONLY = next((a.split("=", 1)[1].split(",") for a in ARGS if a.startswith("--only=")), None)
D = os.getcwd()
A = os.path.join(D, "assets"); os.makedirs(A, exist_ok=True)
GH = "https://github.com/utkarshdotxd"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
THEMES = {  # GitHub's own canvas, border and text colours, plus one soft accent
    "light": dict(bg="#ffffff", bd="#d1d9e0", ln="#d8dee4", fg="#1f2328", fg2="#59636e", fg3="#818b98", ac="#4f63d2", zero="#eff2f5"),
    "dark":  dict(bg="#0d1117", bd="#30363d", ln="#30363d", fg="#e6edf3", fg2="#9198a1", fg3="#6e7681", ac="#8fa2f5", zero="#1c2128"),
}
MONO = 0.6  # IBM Plex Mono advance width in em; only mono text is ever measured

def esc(s): return html.escape(s, quote=False)
def mw(s, size): return len(s) * size * MONO
def PH(s): return f'<tspan fill="@ac">‹{esc(s)}›</tspan>'  # blank the user still has to fill

def T(x, y, s, size=14, fam="s", w=400, c="fg", anchor="start", raw=False, extra=""):
    return (f'<text class="{fam}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" fill="@{c}" '
            f'text-anchor="{anchor}">{s if raw else esc(s)}{extra}</text>')

def rect(x, y, w, h, rx=8, stroke="@ln", fill="@bg", dash=False, sw=1):
    d = ' stroke-dasharray="3 3"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'

def node(x, y, w, h, label, rx=6, size=11, dash=False, ai=False):
    """ai=True draws the box in the accent colour: every LLM component reads the same way across the diagrams."""
    return (rect(x, y, w, h, rx, "@ac" if ai else "@ln", dash=dash)
            + T(x + w / 2, y + h / 2 + size * .36, label, size, "m", c="ac" if ai else "fg2", anchor="middle"))

def line(d, arrow=True, dash=False):
    return (f'<path d="{d}" fill="none" stroke="@ln" stroke-width="1.2"'
            f'{" stroke-dasharray=" + chr(34) + "3 3" + chr(34) if dash else ""}{" marker-end=" + chr(34) + "url(#ar)" + chr(34) if arrow else ""}/>')

def packet(path, dur, r=3):
    return (f'<circle r="{r}" fill="@ac"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{path}"/></circle>')

def packets_in_turn(paths, period, r=3):
    """One packet per path, taking turns, so only one is ever moving."""
    n, out = len(paths), ""
    for i, p in enumerate(paths):
        a, b = i / n, (i + 1) / n
        kt = sorted({0, a, b, 1})
        kp = ["0" if k <= a else "1" for k in kt]
        op_kt = sorted({0, a, min(a + .001, 1), max(b - .001, 0), b, 1})
        op_v = ["1" if a + .0005 < k < b - .0005 or (a == 0 and k == 0) else "0" for k in op_kt]
        out += (f'<circle r="{r}" fill="@ac" opacity="0">'
                f'<animateMotion dur="{period}s" repeatCount="indefinite" path="{p}" calcMode="linear" '
                f'keyPoints="{";".join(kp)}" keyTimes="{";".join(f"{k:.4f}" for k in kt)}"/>'
                f'<animate attributeName="opacity" dur="{period}s" repeatCount="indefinite" '
                f'values="{";".join(op_v)}" keyTimes="{";".join(f"{k:.4f}" for k in op_kt)}"/></circle>')
    return out

def pulse(cx, cy, r=3.5, dur=3):
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="@ac"><animate attributeName="opacity" values="1;.35;1" dur="{dur}s" repeatCount="indefinite"/></circle>'

DEFS = ('<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M0 1.5L8.5 5L0 8.5z" fill="@fg3"/></marker></defs>')

def panel(w, h, label=None, note=None):
    r = DEFS + rect(.5, .5, w - 1, h - 1, 12, "@bd", "@bg")
    if label: r += T(32, 40, label, 12, "m", c="fg3")
    if note: r += T(w - 32, 40, note, 11, "m", c="fg3", anchor="end")
    return r

SVGS = {}
def save(name, w, h, body): SVGS[name] = (w, h, body)

# ---------- hero ----------
h = panel(840, 290)
h += T(32, 40, "~/utkarsh", 12, "m", c="fg3")
st = "all systems operational"
h += T(808, 40, st, 12, "m", c="fg3", anchor="end") + pulse(808 - mw(st, 12) - 12, 36)
h += T(32, 104, "Utkarsh Patel", 34, "s", 600, extra=(
    '<tspan class="m" fill="@ac" font-weight="400">_<animate attributeName="fill-opacity" values="1;1;0;0" '
    'keyTimes="0;.5;.5;1" dur="1.2s" repeatCount="indefinite"/></tspan>'))
h += T(32, 136, "I ship fast with AI, and keep systems reliable and secure.", 15, c="fg2")
# request trace: you -> GET /about -> utkarsh -> 200 OK
h += line("M636 91 H700") + packet("M636 91 H700", 2.4)
h += rect(580, 78, 52, 26, 13) + T(606, 95, "you", 12, "m", c="fg2", anchor="middle")
h += T(668, 82, "GET /about", 10, "m", c="fg3", anchor="middle")
h += rect(704, 74, 104, 34, 8, "@fg3") + T(756, 96, "utkarsh", 13, "m", anchor="middle")
h += T(580, 130, "you are the client", 11, "m", c="fg3") + T(808, 130, "200 OK", 11, "m", 600, c="ac", anchor="end")
h += f'<line x1="32" y1="166" x2="808" y2="166" stroke="@ln"/>'
grid = [[("now", "Data & Automation Engineer, Cruxhub"), ("location", "Bengaluru, India")],
        [("focus", "AI-native backend and infrastructure"), ("open to", "SDE roles")],
        [("building", "nm, an email platform in Rust"), ("into", "Music, hardware, software")]]
for r_, row in enumerate(grid):
    for c_, (k, v) in enumerate(row):
        x, y = 32 + c_ * 408, 204 + r_ * 30
        h += T(x, y, k, 12, "m", c="fg3") + T(x + 96, y, v, 14, w=600 if k == "open to" else 400, c="ac" if k == "open to" else "fg")
save("hero", 840, 290, h)

# ---------- 01 experience: a deploy history, newest first ----------
JOBS = [("Data & Automation Engineer", "Cruxhub", "aug 2026 – now · bengaluru",
         "Run Kubernetes on Azure with Terraform, GitHub Actions CI/CD and Prometheus/Grafana monitoring.",
         ("250M+ records through a 7-stage data pipeline · 30M/day peak · email batches 88% faster", "ac")),
        ("Software Engineer Intern", "Secure E Solutions", "oct 2025 – may 2026 · noida",
         "Docker on AWS, cloud migrations, Node/Express REST APIs and a RAG pipeline on OpenAI and Claude.", None),
        ("Systems Intern", "SAIL", "may – jun 2025 · rourkela",
         "Automated file sync between engineering systems, cutting manual work by ~15%.", None),
        ("B.Tech, Computer Science", "VIT Bhopal", "2022 – 2026", "Cyber security and digital forensics track.",
         ("AWS Certified Cloud Practitioner · MongoDB Certified DBA Associate · Codeforces Specialist (1492)", "fg2"))]
ys, y = [], 84
for _, _, _, _, extra in JOBS:
    ys.append(y); y += 62 + (20 if extra else 0)
ex = panel(840, ys[-1] + 76, "02 · experience", "deploy history")
ex += f'<line x1="44" y1="{ys[0] - 5}" x2="44" y2="{ys[-1] - 5}" stroke="@ln" stroke-width="1.2"/>'
for i, ((role, org, when, desc, extra), y) in enumerate(zip(JOBS, ys)):
    if i == 0:  # current role: a filled dot with a slow ripple
        ex += (f'<circle cx="44" cy="{y - 5}" r="5" fill="@ac" opacity=".5"><animate attributeName="r" values="5;11" dur="2.4s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values=".5;0" dur="2.4s" repeatCount="indefinite"/></circle>'
               f'<circle cx="44" cy="{y - 5}" r="5" fill="@ac"/>')
    else:
        ex += f'<circle cx="44" cy="{y - 5}" r="4.5" fill="@bg" stroke="@fg3" stroke-width="1.2"/>'
    ex += T(68, y, f'<tspan font-weight="600">{esc(role)}</tspan><tspan fill="@fg2"> · {esc(org)}</tspan>', 15, raw=True)
    ex += T(808, y, when, 11, "m", c="fg3", anchor="end") + T(68, y + 22, desc, 13, c="fg2")
    if extra: ex += T(68, y + 42, extra[0], 11, "m", c=extra[1])
save("experience", 840, ys[-1] + 76, ex)

# ---------- 01 how i ship: AI for speed, guardrails for safety ----------
steps = [("Understand", "ask why first"), ("Design", "sketch before code"), ("Build", "with ai agents"),
         ("Verify", "tests + scans"), ("Ship", "ci/cd + terraform"), ("Observe", "slos + alerts")]
f = panel(840, 150, "01 · how i ship", "ai for speed · guardrails for safety")
xs = [92 + i * 131.2 for i in range(len(steps))]
last = len(steps) - 1
f += f'<line x1="{xs[0]}" y1="76" x2="{xs[-1]}" y2="76" stroke="@ln" stroke-width="1.2"/>'
period = 8
for i, (word, cap) in enumerate(steps):
    t = i / last
    kt = sorted({0, max(t - .04, 0), t, min(t + .1, 1), 1})
    vals = ["1" if abs(k - t) < 1e-9 else ("1" if (t == 0 and k == 0) else "0") for k in kt]
    f += f'<circle cx="{xs[i]:.1f}" cy="76" r="5" fill="@bg" stroke="@fg3" stroke-width="1.2"/>'
    f += (f'<circle cx="{xs[i]:.1f}" cy="76" r="5" fill="@ac" opacity="0"><animate attributeName="opacity" dur="{period}s" '
          f'repeatCount="indefinite" values="{";".join(vals)}" keyTimes="{";".join(f"{k:.3f}" for k in kt)}"/></circle>')
    f += T(xs[i], 108, word, 15, anchor="middle") + T(xs[i], 128, cap, 11, "m", c="fg3", anchor="middle")
f += packet(f"M{xs[0]:.1f} 76 H{xs[-1]:.1f}", period, 3.5)
save("flow", 840, 150, f)

# ---------- section dividers ----------
for name, label in [("label-services", "03 · services"), ("label-endpoints", "07 · endpoints")]:
    save(name, 840, 40, T(32, 26, label, 12, "m", c="fg3") +
         f'<line x1="{32 + mw(label, 12) + 14:.0f}" y1="22" x2="808" y2="22" stroke="@ln"/>')

# ---------- 02 four service cards ----------
def card(name, tags, desc, diagram):
    return (panel(410, 196) + T(28, 44, name, 18, "s", 600) + T(382, 43, tags, 11, "m", c="fg3", anchor="end")
            + T(28, 70, desc, 14, c="fg2") + diagram)

# draw order everywhere: lines, then packets, then filled nodes, so a packet "enters" each node
nm = "".join(line(f"M{28 + i * 94 - 21} 132 H{28 + i * 94 - 2}") for i in range(1, 4))
nm += packet("M100 132 H310", 3.6)
for i, l in enumerate(["web ui", "api", "queue", "smtp"]):
    nm += node(28 + i * 94, 116, 72, 32, l)

# repo-heal: an agent that scans a repo, lets Gemini propose fixes, gates them behind checks, then opens a PR
rh, nw, ng = "", 58, 16
for i in range(1, 5): rh += line(f"M{28 + i * (nw + ng) - ng + 1} 134 H{28 + i * (nw + ng) - 2}")
rh += packet(f"M{28 + nw} 134 H{28 + 4 * (nw + ng)}", 4.2)
for i, l in enumerate(["repo", "scan", "gemini", "checks", "pr"]):
    rh += node(28 + i * (nw + ng), 118, nw, 32, l, size=10, ai=(l == "gemini"))
rh += T(28, 180, "rule checks + llm fixes · opens a pull request", 10, "m", c="fg3")

# dodge-ai: plain-English question -> Gemini writes Cypher -> answered from an order-to-cash graph in Neo4j
da = rect(28, 118, 104, 32, 16) + T(80, 138, "unpaid orders?", 10, "m", c="fg2", anchor="middle")
da += line("M134 134 H156") + line("M224 134 H276") + T(250, 126, "cypher", 9, "m", c="fg3", anchor="middle")
gp = {"o": (288, 134), "d": (330, 108), "i": (330, 160), "p": (372, 134)}  # order, delivery, invoice, payment
for a, b in [("o", "d"), ("o", "i"), ("d", "p"), ("i", "p")]:
    da += f'<line x1="{gp[a][0]}" y1="{gp[a][1]}" x2="{gp[b][0]}" y2="{gp[b][1]}" stroke="@ln" stroke-width="1.2"/>'
da += packets_in_turn(["M288 134 L330 108 L372 134", "M288 134 L330 160 L372 134"], 4)
for x, y in gp.values(): da += f'<circle cx="{x}" cy="{y}" r="8" fill="@bg" stroke="@fg3" stroke-width="1.2"/>'
da += node(160, 118, 62, 32, "gemini", size=10, ai=True)
da += T(28, 180, "plain english → cypher → neo4j", 10, "m", c="fg3")

no = ""
chans = []
for i, s in enumerate(["email", "sms", "push"]):
    yc = 110 + i * 24
    chans.append((s, yc))
no += line("M86 132 H98") + line("M166 132 H178")
for _, yc in chans: no += line(f"M250 132 C272 132 272 {yc} 292 {yc}")
no += line("M214 150 V162", arrow=False, dash=True)
no += packets_in_turn([f"M86 132 H250 C272 132 272 {yc} 292 {yc}" for _, yc in chans], 4.8)
no += node(28, 116, 56, 32, "api") + node(100, 116, 64, 32, "queue") + node(180, 116, 68, 32, "worker")
for s, yc in chans: no += node(296, yc - 10, 60, 20, s, rx=10, size=10)
no += node(180, 164, 68, 20, "dlq", rx=5, size=10, dash=True)
no += T(28, 180, "10 workers · 4 retries", 10, "m", c="fg3")

CARDS = [("repo-heal", "repo-heal", "next.js · fastapi · gemini", "AI agent that fixes repos and opens PRs", rh),
         ("dodge-ai", "Dodge-AI", "gemini · neo4j · node", "Ask business data questions in plain English", da),
         ("nm", "nm", "rust · postgres", "Self-hosted email marketing platform", nm),
         ("notify", "Notify-EventDrivenNotificationService", "ts · bullmq · redis", "Event-driven notifications with retries", no)]
for key, _, tags, desc, dia in CARDS: save(f"card-{key}", 410, 196, card(key, tags, desc, dia))
ALSO = [("graph-db", "Distributed-Graph-Database"), ("fretwise", "fretwise"), ("codecollab", "CodeCollab"),
        ("dcache", "DCache"), ("system-design-playground", "System-Design-Playground"), ("realme-buds-control", "realme-buds-control")]

# ---------- 03 upstream ----------
# live states from GitHub (open -> merged changes on its own); tidier display titles for the PRs I know
NICE = {"apache/echarts": "feat: overflow 'fit' for text labels", "ecomfe/zrender": "fix(text): improve overflow fit",
        "RocketChat/Rocket.Chat": "fix: remove @std/io from the deno runtime",
        "Rekhansh-deshmukh/Malicious-URL-Detector": "remove lightgbm and xgboost"}
found = json.loads(subprocess.run(["gh", "search", "prs", "--author", "utkarshdotxd", "--limit", "100", "--json",
                                   "repository,state,title,updatedAt"], capture_output=True, text=True, check=True).stdout)
best = {}
for p in sorted(found, key=lambda p: p["updatedAt"], reverse=True):  # newest first; merged beats open per repo
    repo = p["repository"]["nameWithOwner"]
    if repo.lower().startswith("utkarshdotxd/") or p["state"] not in ("open", "merged"): continue
    if repo not in best or (p["state"] == "merged" and best[repo][1] != "merged"): best[repo] = (p["title"], p["state"])
order = list(NICE) + sorted(r for r in best if r not in NICE)
prs = [(r, NICE.get(r, best[r][0])[:58], "merged" if best[r][1] == "merged" else "in review") for r in order if r in best][:5]
assert prs, "no upstream PRs found"
uh = 80 + len(prs) * 52
u = panel(840, uh, "04 · upstream", "open-source patches")
centers = [94 + i * 52 for i in range(len(prs))]
mid = (centers[0] + centers[-1]) / 2
paths = [f"M146 {mid} C196 {mid} 196 {c} 238 {c}" for c in centers]
for p in paths: u += line(p, arrow=False)
u += packets_in_turn(paths, 6, 2.5)
u += rect(32, mid - 18, 112, 36, 8, "@fg3") + T(88, mid + 5, "utkarsh", 13, "m", anchor="middle")
for i, (repo, title, state) in enumerate(prs):
    c = centers[i]
    u += f'<circle cx="240" cy="{c}" r="2.5" fill="@fg3"/>'
    u += T(256, c - 4, repo, 13, "m", 600) + T(256, c + 15, title, 13, c="fg2")
    if i: u += f'<line x1="256" y1="{c - 26}" x2="808" y2="{c - 26}" stroke="@ln"/>'
    pw = mw(state, 11) + 20
    merged = state == "merged"
    u += (rect(f"{808 - pw:.1f}", c - 11, f"{pw:.1f}", 22, 11, "@ac", "@ac" if merged else "none")
          + T(808 - pw / 2, c + 4, state, 11, "m", 600, c="bg" if merged else "ac", anchor="middle"))
save("upstream", 840, uh, u)

# ---------- 05 stack: in-demand skills, limited to ones the resume or public repos back up ----------
layers = [("languages", ["Python", "TypeScript", "JavaScript", "Go", "SQL", "Bash"]),
          ("ai tooling", ["Claude Code", "OpenCode", "agentic workflows", "MCP"]),
          ("llm apps", ["OpenAI, Claude, Gemini, DeepSeek APIs", "RAG", "pgvector", "AI agents"]),
          ("backend + web", ["Node.js", "NestJS", "FastAPI", "Express", "React", "Next.js"]),
          ("cloud + devops", ["AWS", "Azure", "Kubernetes", "Docker", "Terraform", "GitHub Actions"]),
          ("data", ["PostgreSQL", "Redis", "MongoDB", "Neo4j", "BullMQ", "ETL pipelines"]),
          ("observability", ["Prometheus", "Grafana", "SLOs", "incident response"])]
s = panel(840, 76 + len(layers) * 32, "05 · stack")
for i, (k, items) in enumerate(layers):
    y = 84 + i * 32
    if i: s += f'<line x1="32" y1="{y - 20}" x2="808" y2="{y - 20}" stroke="@ln"/>'
    joined = '<tspan fill="@fg3"> · </tspan>'.join(esc(t) for t in items)
    s += T(32, y, k, 12, "m", c="fg3") + T(160, y, joined, 15, raw=True)
save("stack", 840, 76 + len(layers) * 32, s)

# ---------- 05 status (real GitHub data) ----------
q = ('{user(login:"utkarshdotxd"){repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount} pullRequests{totalCount} '
     'contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}')
gu = json.loads(subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True, text=True, check=True).stdout)["data"]["user"]
cc = gu["contributionsCollection"]
days = [d["contributionCount"] for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]][-90:]
stats = [(cc["contributionCalendar"]["totalContributions"], "contributions · 1y"), (cc["totalCommitContributions"], "commits · 1y"),
         (gu["pullRequests"]["totalCount"], "pull requests"), (gu["repositories"]["totalCount"], "public repos")]
sv = panel(840, 236, "06 · status",f"live from github · updated {date.today():%d %b %Y}".lower())
for i, (v, l) in enumerate(stats):
    sv += T(32 + i * 196, 104, str(v), 28, "s", 600) + T(32 + i * 196, 126, l, 11, "m", c="fg3")
top, base, bw = max(1, max(days)), 200, 776 / 90
for i, c in enumerate(days):
    x = 32 + i * bw
    if c == 0:
        sv += f'<rect x="{x:.1f}" y="{base - 4}" width="{bw - 2.4:.1f}" height="4" rx="1.5" fill="@zero"/>'
        continue
    hh = 10 + 40 * c / top
    op = (.4, .6, .8, 1)[min(3, int(4 * c / (top + 1)))]
    # grows in left to right on load; the static attributes are the final bar, so it still shows if animation never runs
    dur, k = .5 + i * .006, (i * .006) / (.5 + i * .006)
    sv += (f'<rect x="{x:.1f}" y="{base - hh:.1f}" width="{bw - 2.4:.1f}" height="{hh:.1f}" rx="1.5" fill="@ac" opacity="{op}">'
           f'<animate attributeName="height" values="0;0;{hh:.1f}" keyTimes="0;{k:.3f};1" dur="{dur:.3f}s" fill="freeze"/>'
           f'<animate attributeName="y" values="{base};{base};{base - hh:.1f}" keyTimes="0;{k:.3f};1" dur="{dur:.3f}s" fill="freeze"/></rect>')
sv += T(32, 222, "90 days ago", 10, "m", c="fg3") + T(808, 222, "today", 10, "m", c="fg3", anchor="end")
save("status", 840, 236, sv)

# ---------- 06 endpoints: three small clickable tiles ----------
EPS = [("ep-linkedin", "GET", "/linkedin", esc("linkedin.com/in/utkarshpatel-in"), "200 · let's connect",
        "https://www.linkedin.com/in/utkarshpatel-in/"),
       ("ep-email", "POST", "/email", esc("utkarshxxd@gmail.com"), "201 · lands in my inbox", "mailto:utkarshxxd@gmail.com"),
       ("ep-github", "GET", "/github", esc("github.com/utkarshdotxd"), "200 · you're already here", GH)]
for name, m, path, hint, resp, _ in EPS:
    e = panel(270, 104)
    e += T(24, 40, m, 11, "m", 600, c="ac") + T(24 + mw(m, 11) + 10, 40, path, 15, "m", 600)
    e += T(246, 40, "→", 14, "m", c="fg3", anchor="end")
    e += T(24, 66, hint, 13, c="fg2", raw=True) + T(24, 86, resp, 11, "m", c="fg3")
    save(name, 270, 104, e)

# ---------- fonts: per-SVG subsets of IBM Plex Sans / Mono, embedded so every OS renders the same ----------
FAM = {"s": "IBM+Plex+Sans", "m": "IBM+Plex+Mono"}
_cache = {}
def faces_for(body):
    out = ""
    for cls, fam in FAM.items():
        chars, weights = set(), set()
        for attrs, inner in re.findall(r'<text class="' + cls + r'"([^>]*)>(.*?)</text>', body, re.S):
            own = re.sub(r'<tspan class="[ms]"[^>]*>.*?</tspan>', "", inner)  # drop tspans that switch font family
            weights.add(re.search(r'font-weight="(\d+)"', attrs).group(1))
            weights |= set(re.findall(r'font-weight="(\d+)"', own))  # bold tspans inside the same family
            chars |= set(html.unescape(re.sub(r"<[^>]+>", "", own)))
        for attrs, inner in re.findall(r'<tspan class="' + cls + r'"([^>]*)>(.*?)<', body, re.S):  # mixed-font tspans
            weights.add(re.search(r'font-weight="(\d+)"', attrs).group(1)); chars |= set(html.unescape(inner))
        if not chars: continue
        key = (fam, tuple(sorted(weights)), "".join(sorted(chars)))
        if key not in _cache:
            url = (f"https://fonts.googleapis.com/css2?family={fam}:wght@{';'.join(sorted(weights))}"
                   f"&text={urllib.parse.quote(key[2])}")
            css = urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read().decode()
            got = ""
            for blk in re.findall(r"@font-face\s*{[^}]*}", css):
                wt = re.search(r"font-weight:\s*(\d+)", blk).group(1)
                src = re.search(r"url\((https://[^)]+)\)", blk).group(1)
                b64 = base64.b64encode(urllib.request.urlopen(urllib.request.Request(src, headers=UA)).read()).decode()
                got += f"@font-face{{font-family:{cls.upper()};font-weight:{wt};src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
            assert got.count("@font-face") == len(weights), (fam, weights)
            _cache[key] = got
        out += _cache[key]
    return out

TOKEN = re.compile(r"@(bg|bd|ln|fg2|fg3|fg|ac|zero)\b")
for name, (w, hgt, body) in SVGS.items():
    if ONLY and name not in ONLY: continue
    style = faces_for(body) + ".m{font-family:M,ui-monospace,monospace}.s{font-family:S,system-ui,sans-serif}text{white-space:pre}"
    for theme, pal in THEMES.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{hgt}" viewBox="0 0 {w} {hgt}">'
               f"<style>{style}</style>{TOKEN.sub(lambda m: pal[m.group(1)], body)}</svg>")
        assert '="@' not in svg, f"unreplaced colour token in {name}"
        open(f"{A}/{name}-{theme}.svg", "w", encoding="utf-8").write(svg)

# ---------- README.md ----------
def pic(name, width="100%", alt=""):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" width="{width}" alt="{alt}"></picture>')

V = "https://komarev.com/ghpvc/?username=utkarshhxd&style=flat-square&color=4f63d2&label=requests+served"
cards_md = "\n".join(
    f'<p>\n<a href="{GH}/{CARDS[i][1]}">{pic("card-" + CARDS[i][0], "49.4%", CARDS[i][0])}</a>\n'
    f'<a href="{GH}/{CARDS[i+1][1]}">{pic("card-" + CARDS[i+1][0], "49.4%", CARDS[i+1][0])}</a>\n</p>' for i in (0, 2))
also = " · ".join(f'<a href="{GH}/{r}">{n}</a>' for n, r in ALSO)
eps_md = "\n".join(f'<a href="{href}">{pic(name, "32.8%", path.strip("/"))}</a>' for name, _, path, _, _, href in EPS)
readme = f"""{pic("hero", alt="Utkarsh Patel, AI-native software engineer in Bengaluru, open to SDE roles")}

{pic("flow", alt="How I ship: understand, design, build with AI agents, verify, ship, observe")}

{pic("experience", alt="Experience: Cruxhub, Secure E Solutions, SAIL; B.Tech at VIT Bhopal")}

{pic("label-services", alt="Services")}
{cards_md}
<p align="center"><sub>also built · {also}</sub></p>

<a href="https://github.com/pulls?q=is%3Apr+author%3Autkarshdotxd+-user%3Autkarshdotxd">{pic("upstream", alt="Open-source pull requests")}</a>

{pic("stack", alt="Stack: Python, TypeScript, Go, LLM APIs, RAG, Node.js, NestJS, FastAPI, AWS, Kubernetes, Terraform, PostgreSQL")}

{pic("status", alt="GitHub activity")}

{pic("label-endpoints", alt="Contact")}
<p>
{eps_md}
</p>

<p align="right"><img src="{V}" alt="profile views"></p>
"""
if "--readme" in ARGS:  # opt-in, so the daily workflow never overwrites hand edits to README.md
    open(f"{D}/README.md", "w", encoding="utf-8").write(readme)
if "--preview" not in ARGS:
    print("ok", len(ONLY or SVGS), "sections x 2 themes written to", A); sys.exit(0)

# ---------- render through GitHub's own markdown API: exact sanitised structure, then point images back at local files ----------
gh_html = subprocess.run(["gh", "api", "markdown", "-f", "mode=gfm", "-f", "context=utkarshdotxd/utkarshdotxd",
                          "-F", f"text=@{D}/README.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
print("github kept", gh_html.count("<picture>"), "of", readme.count("<picture>"), "<picture> tags and",
      gh_html.count("prefers-color-scheme"), "dark sources")
gh_html = re.sub(r'[^"\s,]*?/assets/([\w.-]+\.svg)', r"assets/\1", gh_html)
# preview only: a static stand-in badge, so previewing does not bump the real view counter
gh_html = re.sub(r'<img src="[^"]*komarev[^"]*"[^>]*>|<img[^>]*data-canonical-src="[^"]*komarev[^"]*"[^>]*>',
                 '<img alt="profile views" src="https://img.shields.io/badge/requests_served-preview-4f63d2?style=flat-square">', gh_html)
assert "komarev" not in gh_html, "view badge still live in preview"

# ---------- preview harness (theme toggle flips the <source> media like GitHub's theme would) ----------
open(f"{D}/preview.html", "w", encoding="utf-8").write(f"""<!doctype html><html><head><meta charset="utf-8"><title>README preview</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/github-markdown-css@5.8.1/github-markdown.css">
<style>body{{margin:0;font:14px -apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg)}}
body.light{{--bg:#fff;--fg:#1f2328;--bd:#d1d9e0;--btn:#f6f8fa;color-scheme:light}} body.dark{{--bg:#0d1117;--fg:#f0f6fc;--bd:#3d444d;--btn:#212830;color-scheme:dark}}
.bar{{display:flex;gap:8px;padding:12px 24px;border-bottom:1px solid var(--bd);align-items:center;position:sticky;top:0;background:var(--bg);z-index:2}}
button{{font:inherit;padding:6px 14px;border:1px solid var(--bd);border-radius:6px;background:var(--btn);color:var(--fg);cursor:pointer}}
.wrap{{display:flex;gap:24px;max-width:1280px;margin:24px auto;padding:0 24px}} .side{{width:296px;flex:none}}
.side img{{width:296px;border-radius:50%;border:1px solid var(--bd)}} .side h1{{margin:12px 0 0;font-size:24px}} .side p{{margin:0;opacity:.7;font-size:20px}}
.box{{flex:1;min-width:0;border:1px solid var(--bd);border-radius:6px;padding:24px;max-width:880px}}
.hd{{font-size:12px;opacity:.7;margin-bottom:16px;font-family:ui-monospace,Consolas,monospace}} .markdown-body{{background:transparent!important;color:inherit!important}}
body.mobile .side{{display:none}} body.mobile .box{{max-width:360px;margin:0 auto}}</style></head><body class="dark">
<div class="bar"><b>Profile README preview</b><span style="flex:1"></span>
<button onclick="document.body.classList.toggle('mobile')">Phone width</button>
<button onclick="flip()">Dark / light</button><button onclick="location.reload()">Replay</button></div>
<div class="wrap"><div class="side"><img src="https://github.com/utkarshdotxd.png"><h1>Utkarsh Patel</h1><p>utkarshdotxd</p></div>
<div class="box"><div class="hd">utkarshdotxd / README.md</div><article class="markdown-body">{gh_html}</article></div></div>
<script>function apply(){{const d=document.body.classList.contains('dark');document.querySelectorAll('picture source').forEach(s=>s.media=d?'all':'not all')}}
function flip(){{document.body.classList.toggle('dark');document.body.classList.toggle('light');apply()}}apply();</script></body></html>""")
total = sum(os.path.getsize(os.path.join(A, f)) for f in os.listdir(A))
print("ok", len(SVGS), "sections x 2 themes,", total // 1024, "KB total")
