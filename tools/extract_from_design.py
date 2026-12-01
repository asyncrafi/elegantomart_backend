"""
Reads the Settle design canvas (.dc.html files) and writes seed/seed_data.json.
Usage: python tools/extract_from_design.py <path-to-canvas>/project
Heuristic text parser: review the output, then polish in the admin dashboard.
"""
import json, re, sys, glob, os
from bs4 import BeautifulSoup

SRC = sys.argv[1] if len(sys.argv) > 1 else "project"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "seed", "seed_data.json")


def soup(n):
    return BeautifulSoup(open(os.path.join(SRC, n + ".dc.html"), encoding="utf-8").read(), "html.parser")


def lines_of(s):
    s = BeautifulSoup(str(s), "html.parser")
    for x in s(["style", "script", "svg", "head"]):
        x.decompose()
    out = []
    for l in s.get_text("\n").split("\n"):
        l = re.sub(r"\s+", " ", l.replace("\u00a0", " ")).strip()
        if l:
            out.append(l)
    return out


def kebab(n):
    n = re.sub(r"^(Task|Stage|Place|Event|Pass|Offer|Pathway|Pre|Wait|Var)", "", n)
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", n).lower() or n.lower()


NAV = {"Home", "Journey", "Explore", "Help", "Me"}
GLANCE = {"Cost", "Where", "How", "Unlocks", "Timing", "Waiting period", "When", "Who", "Time", "Needs", "Distance",
          "Transit", "Good for", "Covers", "Loan", "Plan", "Contract", "Credit check", "Terms", "Skates", "Ends",
          "Fee", "Cost to you"}
ACTIONS = {"Mark as done", "Remind me later", "Not for me", "Ask a settlement worker", "Report outdated info",
           "Add to calendar", "Save", "Directions", "Go to partner site", "Save offer", "Report this offer",
           "How we choose partners"}
HEADINGS = ("Why you're seeing this", "Steps", "What to bring", "What to have ready", "Official source", "How to get it",
            "Nearby", "Care near you", "Your pathway", "Certificates you need", "Free help", "Good to know", "Why go",
            "Before you go")


def numbered(L, i):
    items = []
    while i + 1 < len(L) and re.fullmatch(r"\d{1,2}", L[i]):
        items.append(L[i + 1])
        i += 2
    return items, i


def parse_detail(name):
    s = soup(name)
    L = lines_of(s.body or s)
    h1 = s.find("h1")
    title = h1.get_text(" ", strip=True) if h1 else L[0]
    d = dict(title=title, eyebrow=L[1] if len(L) > 1 else "", why=[], glance=[], steps=[], checklist=[],
             checklist_title="", nearby=None, source=None, lists={}, notes=[])
    i = 0
    while i < len(L):
        l = L[i]
        if l == "Why you're seeing this":
            i += 1
            while i < len(L) and not (L[i] in GLANCE or L[i] == "Steps" or L[i].startswith("Something wrong")):
                d["why"].append(L[i])
                i += 1
            continue
        if l in GLANCE and i + 1 < len(L) and L[i + 1] not in GLANCE and L[i + 1] not in HEADINGS:
            d["glance"].append({"label": l, "value": L[i + 1]})
            i += 2
            continue
        if l in ("Steps", "How to get it", "Your pathway"):
            items, i = numbered(L, i + 1)
            d["steps"] += items
            continue
        if l.startswith("What to bring") or l == "What to have ready":
            d["checklist_title"] = l
            i += 1
            while i < len(L) and L[i] != "All checklists" and not L[i].startswith(
                    ("Nearby", "Care near", "Official source", "Each family", "Originals", "Mark as")):
                d["checklist"].append(L[i])
                i += 1
            continue
        if l.startswith(("Nearby", "Care near you", "Near you")) and d["nearby"] is None:
            i += 1
            items, j = numbered(L, i)
            d["nearby"] = {"title": l, "items": items}
            i = j
            continue
        if l.startswith("Official source"):
            d["source"] = {"publisher": l.split("·", 1)[1].strip() if "·" in l else "",
                           "title": re.sub(r"\s*·\s*(Last )?verified.*$", "", (L[i + 1] if i + 1 < len(L) else ""), flags=re.I).strip()}
            i += 2
            continue
        if l in ("Why go", "Before you go", "Good to know"):
            i += 1
            buf = []
            while i < len(L) and L[i] not in HEADINGS and L[i] not in ACTIONS and not L[i].startswith(
                    "Official source") and L[i] not in NAV:
                buf.append(L[i])
                i += 1
            d["lists"][l] = buf
            continue
        i += 1
    d["notes"] = [x for x in L if re.match(
        r"^(General information|Settle gives|Not immigration|Settle is paid|Compare first|Lane swims)", x)]
    return d


def location_mode(d):
    if d["nearby"]:
        return "nearby"
    return "online" if "online" in " ".join(d["steps"]).lower() else "none"


def blocks_for(d):
    b = []
    if d["glance"]:
        b.append({"type": "glance", "data": {"rows": d["glance"]}})
    if d["steps"]:
        b.append({"type": "steps", "data": {"items": d["steps"]}})
    for k, v in d["lists"].items():
        b.append({"type": "text", "data": {"heading": k, "bullets": v}})
    if d["nearby"]:
        b.append({"type": "nearby", "data": {"heading": d["nearby"]["title"], "sample": d["nearby"]["items"]}})
    if d["source"]:
        b.append({"type": "official_source", "data": d["source"]})
    if d["notes"]:
        b.append({"type": "warning", "data": {"text": " ".join(d["notes"])}})
    return b


CITY_RE = re.compile(r"·\s*([A-Z][A-Za-z\. ]+)$")


def place_from_line(line):
    m = CITY_RE.search(line)
    return {"name": line, "city": m.group(1).strip() if m else ""}


data = dict(stages=[], tasks=[], places=[], events=[], passes=[], offers=[], pathways=[], guides=[])
files = sorted(os.path.basename(f)[:-8] for f in glob.glob(os.path.join(SRC, "*.dc.html")))

STAGE_ORDER = ["StageStatus", "StagePaperwork", "StageHousing", "StageSchools", "StageCar", "StageInsurance",
               "StageHealth", "StageMoney", "StageWork", "StageCommunity", "StageUniversity"]
stage_of, order_of = {}, {}
for idx, sn in enumerate(STAGE_ORDER, 1):
    s = soup(sn)
    L = lines_of(s.body or s)
    h1 = s.find("h1")
    title = h1.get_text(" ", strip=True) if h1 else sn
    key = kebab(sn)
    data["stages"].append(dict(key=key, title=title, description=L[3] if len(L) > 3 else "",
                               stream="university" if sn == "StageUniversity" else "settling", sort_order=idx))
    n = 0
    for a in s.find_all("a", href=True):
        t = a["href"].replace(".dc.html", "")
        if t.startswith("Task") and t not in stage_of:
            n += 1
            stage_of[t] = key
            order_of[t] = n
data["stages"] += [
    dict(key="before-you-move", title="Before you move", description="Things to do before you arrive in Canada.",
         stream="pre_arrival", sort_order=20),
    dict(key="while-you-wait", title="While you wait",
         description="Things to do while your application is processed.", stream="pre_arrival", sort_order=21),
]
seen = set()
for a in soup("JourneyApproved").find_all("a", href=True):
    t = a["href"].replace(".dc.html", "")
    if t.startswith(("Pre", "Wait")) and t != "PreArrivalDay" and t not in seen and t not in stage_of:
        seen.add(t)
        stage_of[t] = "while-you-wait" if t.startswith("Wait") else "before-you-move"
        order_of[t] = len(seen)
for t in ("WaitTrack", "WaitDocs", "WaitWellbeing"):
    if t not in stage_of and t in files:
        stage_of[t] = "while-you-wait"
        order_of[t] = 50

PLACE_CATS = {}


def cat_for(d):
    items = d["nearby"]["items"] if d["nearby"] else []
    base = items[0].split("·")[0].strip() if items else "Services"
    return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-") or "services", base


VAR_MAP = {"VarBCHealth": ("health-card", "BC", "paperwork"), "VarBCHealthGap": ("health-gap", "BC", "health"),
           "VarBCICBC": ("licence", "BC", "car"), "VarMBNotEligible": ("health-card", "MB", "paperwork"),
           "VarQCHealth": ("health-card", "QC", "paperwork"), "VarQCLease": ("lease", "QC", "housing"),
           "VarQCSchool": ("school", "QC", "schools")}

for name in files:
    is_var = name in VAR_MAP
    if not (name in stage_of or is_var):
        continue
    d = parse_detail(name)
    if is_var:
        key, prov, stage = VAR_MAP[name]
    else:
        key, prov, stage = kebab(name), "", stage_of[name]
    cat_key = ""
    if d["nearby"]:
        cat_key, cat_title = cat_for(d)
        PLACE_CATS[cat_key] = cat_title
    gm = {g["label"]: g["value"] for g in d["glance"]}
    data["tasks"].append(dict(
        key=key, province=prov, stage=stage, title=d["title"], summary=gm.get("Where", ""),
        location_mode=location_mode(d), place_category=cat_key, why=d["why"], sort_order=order_of.get(name, 0),
        source=d["source"], blocks=blocks_for(d), design_screen=name,
        checklist=[dict(text=c, per_person=("per person" in d["checklist_title"] or "—" in c)) for c in d["checklist"]],
        sample_places=[place_from_line(x) for x in (d["nearby"] or {}).get("items", []) if "·" in x and "km" not in x]))

for name in files:
    if name.startswith("Place"):
        d = parse_detail(name)
        data["places"].append(dict(key=kebab(name), name=d["title"], kind="explore", category="explore-places",
                                   details=dict({g["label"]: g["value"] for g in d["glance"]}, **d["lists"]),
                                   source=d["source"], design_screen=name))
    elif name.startswith("Event"):
        d = parse_detail(name)
        data["events"].append(dict(key=kebab(name), title=d["title"], when_text=next((x for x in lines_of(soup(name).body) if x.startswith("Event")), ""),
                                   details=dict({g["label"]: g["value"] for g in d["glance"]}, **d["lists"]),
                                   source=d["source"], design_screen=name))
    elif name.startswith("Pass"):
        d = parse_detail(name)
        data["passes"].append(dict(key=kebab(name), title=d["title"], blocks=blocks_for(d), source=d["source"],
                                   design_screen=name))
    elif name in ("OfferBank", "OfferFurniture", "OfferPhone"):
        d = parse_detail(name)
        data["offers"].append(dict(key=kebab(name), title=d["title"], category=kebab(name),
                                   blocks=blocks_for(d), design_screen=name))

for name in files:
    if not name.startswith("Pathway"):
        continue
    s = soup(name)
    L = lines_of(s.body or s)
    d = parse_detail(name)
    title = re.sub(r":.*$", "", d["title"]).strip()
    reg = next((re.sub(r"^Regulator: ?(the )?", "", l).split(". Steps")[0].strip(". ") for l in L
                if l.startswith("Regulator:")), "")
    certs = []
    if "Certificates you need" in L:
        i = L.index("Certificates you need") + 1
        buf = []
        while i < len(L) and L[i] != "Your pathway":
            if L[i] in ("Required", "Optional"):
                g = [x for x in buf if x != "Goal"]
                if g:
                    certs.append(dict(name=g[0], note=g[1] if len(g) > 1 else "", level=L[i].lower()))
                buf = []
            else:
                buf.append(L[i])
            i += 1
    fh = []
    if "Free help" in L:
        i = L.index("Free help") + 1
        raw = []
        while i < len(L) and not L[i].startswith("Official source"):
            if L[i] != "Free":
                raw.append(L[i])
            i += 1
        fh = [dict(title=raw[k], body=raw[k + 1] if k + 1 < len(raw) else "") for k in range(0, len(raw), 2)]
    blocks = []
    if certs:
        blocks.append({"type": "certificates", "data": {"items": certs}})
    if d["steps"]:
        blocks.append({"type": "steps", "data": {"items": d["steps"]}})
    if fh:
        blocks.append({"type": "free_help", "data": {"items": fh}})
    if d["source"]:
        blocks.append({"type": "official_source", "data": d["source"]})
    if d["notes"]:
        blocks.append({"type": "warning", "data": {"text": " ".join(d["notes"])}})
    data["pathways"].append(dict(
        key=kebab(name), title=title, category=d["eyebrow"].split("·")[-1].strip() if "·" in d["eyebrow"] else "",
        regulator=reg, regulated=not any("no licence needed" in x.lower() for x in L[:12]), province="ON",
        source=d["source"], blocks=blocks, design_screen=name))

for name in ["Crisis", "LegalHelp", "CommunityGroups", "ConversationGuide", "HowGuidance", "HowPartners",
             "PrivacyPolicy", "Help"]:
    if name not in files:
        continue
    s = soup(name)
    L = [x for x in lines_of(s.body or s) if x not in NAV]
    h1 = s.find("h1")
    data["guides"].append(dict(key=kebab(name) if name != "Help" else "help",
                               title=h1.get_text(" ", strip=True) if h1 else name,
                               blocks=[{"type": "text", "data": {"heading": "", "bullets": L[2:]}}],
                               design_screen=name))

data["place_categories"] = [dict(key=k, title=v) for k, v in sorted(PLACE_CATS.items())] + [
    dict(key="explore-places", title="Explore places")]
json.dump(data, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print({k: len(v) for k, v in data.items()})
