#!/usr/bin/env python3
"""Makes the wiki's pages (docs/, which GitHub Pages serves) out of content/ and data/. Needs nothing but Python.

    python3 tools/build.py
"""
import html
import json
import os
import re
import shutil
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT, DATA, OUT = (os.path.join(ROOT, d) for d in ("content", "data", "docs"))
NAME = "Island? I Hardly Know Her Wiki"
GAME = json.load(open(os.path.join(DATA, "game.json"), encoding="utf-8"))
ITEMS = {i["Id"]: i for i in GAME["Items"]}
problems = []

# ------------------------------------------------------------------------------------------------ which things share an article

STYLES = {
    "tshirt": "T-shirt", "aloha": "Holiday shirt", "vest": "Vest", "sweater": "Sweater", "raincoat": "Raincoat", "jacket": "Captain's jacket", "shorts": "Shorts", "trunks": "Swimming trunks",
    "trousers": "Trousers", "trainers": "Trainers", "shoes": "Shoes", "wellies": "Wellies", "flipflops": "Flip-flops", "straw": "Straw hat", "cap": "Baseball cap", "nurse": "Nurse's cap",
    "captain": "Captain's hat", "beanie": "Beanie", "palebrew": "Pale ale", "darkbrew": "Dark ale", "cocobrew": "Coconut beer", "berrybrew": "Berry beer", "goods": "Trade goods",
}
SAME = {
    "rawwater": "Bottle of water", "seawater": "Bottle of water", "rawtin": "Tin of water", "seatin": "Tin of water", "rawcup": "Cup of water", "seacup": "Cup of water", "airtankempty": "Tank of air",
    "parrotmended": "Animatronic parrot", "parrot": "Animatronic parrot", "jerrycan": "Canister of fuel", "match": "Box of matches", "wetcigarette": "Cigarette", "butt": "Cigarette", "rowboat": "Rowboat", "deed": "Deed to a bar",
}


def article_of(item):
    style = item.split("-")[0]
    if item.endswith("-up"):
        return ITEMS[item[:-3]]["Name"]
    return SAME.get(item) or STYLES.get(style) or ITEMS[item]["Name"]


MEMBERS = defaultdict(list)
for _id in ITEMS:
    MEMBERS[article_of(_id)].append(_id)


def slug(text):
    return re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9.-]+", "_", text.replace("'", ""))).strip("_")


def money(cents):
    return f"${cents / 100:,.2f}"


def number(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


# ------------------------------------------------------------------------------------------------ articles


class Page:
    def __init__(self, title, source, text):
        self.title, self.source = title, source
        self.categories, self.redirect, self.lead = [], None, ""
        match = re.match(r"#REDIRECT \[\[(.+?)\]\]", text)
        if match:
            self.redirect = match.group(1)
        self.text = text

    @property
    def file(self):
        return slug(self.title) + ".html"


pages = {}


def add(page):
    if page.title in pages:
        problems.append(f"two articles are called {page.title}")
    pages[page.title] = page


for folder, _, names in os.walk(CONTENT):
    for name in sorted(names):
        if name.endswith(".wiki"):
            path = os.path.join(folder, name)
            text = open(path, encoding="utf-8").read()
            first, _, rest = text.partition("\n")
            if not first.startswith("# "):
                problems.append(f"{os.path.relpath(path, ROOT)}: the first line has to be '# Title'")
                continue
            add(Page(first[2:].strip(), path, rest))

for line in open(os.path.join(CONTENT, "redirects.txt"), encoding="utf-8"):
    if "->" in line:
        for old in line.split("->")[0].split(","):
            add(Page(old.strip(), "", f"#REDIRECT [[{line.split('->')[1].strip()}]]"))

for title, members in MEMBERS.items():
    if title not in pages:
        problems.append(f"nobody has written an article about {title}")

NAVBOXES = {}
for block in open(os.path.join(CONTENT, "navboxes.txt"), encoding="utf-8").read().split("\n\n"):
    lines = [l for l in block.split("\n") if l.strip()]
    if lines:
        NAVBOXES[lines[0].strip()] = [(l.split(":", 1)[0].strip(), [x.strip() for x in l.split(":", 1)[1].split(";") if x.strip()]) for l in lines[1:]]


def resolve(title):
    title = title.split("#")[0].strip()
    for candidate in (title, title[:1].upper() + title[1:]):
        if candidate in pages:
            page = pages[candidate]
            return pages.get(page.redirect) if page.redirect else page
    return None


# ------------------------------------------------------------------------------------------------ pictures

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, "w"))
os.makedirs(os.path.join(OUT, "assets", "items"))
os.makedirs(os.path.join(OUT, "assets", "pictures"))
open(os.path.join(OUT, ".nojekyll"), "w").close()
for item, kind in ITEMS.items():
    for suffix in ("", "-large"):
        shutil.copy(os.path.join(DATA, "items", item + suffix + ".png"), os.path.join(OUT, "assets", "items", slug(kind["Name"]) + suffix + ".png"))
PICTURES = {}
for kind in ("scenes", "models"):
    for name in sorted(os.listdir(os.path.join(DATA, kind))):
        PICTURES[name[:-4]] = kind
        shutil.copy(os.path.join(DATA, kind, name), os.path.join(OUT, "assets", "pictures", name.replace("_", "-")))
for name in ("style.css", "wiki.js", "icon.png"):
    shutil.copy(os.path.join(ROOT, "theme", name), os.path.join(OUT, "assets", name))


def icon(item, large=False):
    kind = ITEMS[item]
    size = 160 if large else 32
    return f'<img class="pixel" src="../assets/items/{slug(kind["Name"])}{"-large" if large else ""}.png" alt="{html.escape(kind["Name"])}" width="{size}" height="{size}" loading="lazy">'


def picture(name, caption="", cls="thumb"):
    if name not in PICTURES:
        problems.append(f"there is no picture called {name}")
        return ""
    body = f'<img class="pixel" src="../assets/pictures/{name.replace("_", "-")}.png" alt="{html.escape(re.sub("<.*?>", "", caption)) or name}" loading="lazy">'
    return f'<figure class="{cls}">{body}{f"<figcaption>{caption}</figcaption>" if caption else ""}</figure>'


# ------------------------------------------------------------------------------------------------ text


def link(title, text=None):
    page = resolve(title)
    shown = html.escape(text or title.replace('Tutorial:', ''))
    if page is None:
        problems.append(f"{current.title}: link to {title}, which is not there")
        return f'<span class="missing">{shown}</span>'
    anchor = "#" + slug(title.split("#")[1]) if "#" in title else ""
    if page is current and not anchor:
        return f"<b>{shown}</b>"
    return f'<a href="{page.file}{anchor}">{shown}</a>'


def item_link(title, text=None):
    """An item with its picture, by the name of its article or its own."""
    page = resolve(title)
    name = page.title if page else title
    own = next((i for i in ITEMS if ITEMS[i]["Name"].lower() == title.lower()), None) or next(iter(MEMBERS.get(name, [])), None)
    if own is None:
        problems.append(f"{current.title}: there is no item {title}")
        return link(title, text)
    return f'<span class="item">{icon(own)}{link(title, text)}</span>'


def stack(item, count=1, size="slot"):
    kind = ITEMS[item]
    page = pages.get(article_of(item))
    number_ = f'<span class="count">{count}</span>' if count > 1 else ""
    return f'<a class="{size}" href="{page.file if page else "#"}" title="{html.escape(kind["Name"])}{f" × {count}" if count > 1 else ""}">{icon(item)}{number_}</a>'


def named(item, text=None):
    return f'<span class="item">{icon(item)}{link(article_of(item), text or ITEMS[item]["Name"])}</span>'


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\[(https://[^\s\]]+) ([^\]]+)\]", r'<a class="external" href="\1" rel="noopener">\2</a>', text)
    text = re.sub(r"\{\{i\|([^}|]+)(?:\|([^}]+))?\}\}", lambda m: item_link(html.unescape(m[1]), html.unescape(m[2]) if m[2] else None), text)
    text = re.sub(r"\{\{key\|([^}]+)\}\}", r"<kbd>\1</kbd>", text)
    text = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", lambda m: link(html.unescape(m[1]), html.unescape(m[2])), text)
    text = re.sub(r"\[\[([^\]]+)\]\]([a-z]*)", lambda m: link(html.unescape(m[1]), html.unescape(m[1].split("#")[0] + m[2])), text)
    text = re.sub(r"'''(.+?)'''", r"<b>\1</b>", text)
    return re.sub(r"''(.+?)''", r"<i>\1</i>", text)


def table(head, rows, cls=""):
    if not rows:
        return ""
    return f'<div class="scroll"><table class="data {cls}"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>' + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows) + "</tbody></table></div>"


AT = {"Hand": "by hand", "Bench": "at a [[workbench]]", "Fire": "at a burning [[campfire]]"}


def recipe_box(recipe):
    needs = "".join(stack(n["Item"], n["Count"]) for n in recipe["Needs"])
    if recipe["Any"]:
        needs += '<span class="any">one of' + "".join(stack(a) for a in recipe["Any"]) + "</span>"
    return f'<div class="recipe"><span class="needs">{needs}</span><span class="arrow">→</span>{stack(recipe["Makes"], recipe["Count"])}<span class="how">{inline(AT[recipe["At"]])}, {number(recipe["Seconds"])} s</span></div>'


KINDS = {"Home": "Home island", "Wild": "Wild island", "Reef": "Reef", "Village": "Village", "Jungle": "Jungle", "Abandoned": "Abandoned islands"}
WHERE = {
    "wheelhouse": "Wreck", "locker": ["Wreck", "Fish farm", "Airstrip"], "hold": "Wreck", "crates": "Wreck", "engine": "Wreck", "ferry": "Reef", "reception": "Dead resort", "room": "Dead resort", "poolbar": "Dead resort", "kitchen": "Dead resort",
    "fountain": "Dead resort", "parrot": "Dead resort", "armory": "Outpost", "desk": ["Outpost", "Lighthouse", "Airstrip"], "stores": "Outpost", "radio": "Outpost", "lamp": "Lighthouse", "keeper": "Lighthouse", "shed": ["Fish farm", "Airstrip"], "pens": "Fish farm",
    "servers": "Waive HQ", "standing": "Waive HQ", "founder": "Waive HQ", "cave": "Jungle",
}
WHERE = {what: where if isinstance(where, list) else [where] for what, where in WHERE.items()}
NET = {"sardine": 62, "mackerel": 27, "snapper": 8, "seaweed": 8, "boot": 2, "grouper": 1}
WANTED = {
    "sardine": (8, 16, "for the cats"), "mackerel": (5, 10, "for the cafe"), "crab": (4, 8, "for a wedding"), "clam": (8, 16, "for soup night"), "berries": (10, 20, "for jam"), "seaweed": (8, 14, "for the spa"), "coconut": (6, 12, "for a tourist"),
    "plank": (8, 16, "for the dock"), "rope": (3, 6, "for the fleet"), "salt": (3, 8, "for the kitchen"), "scrap": (4, 8, "for art"), "driftwood": (4, 8, "for atmosphere"), "smokedmackerel": (3, 6, "for the hotel"),
    "smokedsardine": (6, 12, "for breakfast"), "grilledmackerel": (3, 5, "for the mayor"), "driedfish": (5, 10, "for a long trip"), "boiledcrab": (3, 6, "for the council"), "stone": (8, 14, "for a wall"),
}
WATERS = {"Anywhere": "", "Reef": " around [[Reef|reefs]]", "Flats": " in the shallows of [[Wild island|wild islands]]", "Wreck": " within 45 m of a [[wreck]]", "OpenSea": " on the open sea, away from every island",
          "Abandoned": " around [[Abandoned islands|abandoned islands]]", "FishFarm": " at the [[fish farm]]", "Jungle": " around the [[jungle]]"}
WHEN = {"Always": "", "Day": ", by day", "Night": ", at night"}


def fish_habits():
    """What bites where, from the game: (fish, from, to, how common, how strong, waters, when) for each."""
    out = {}
    for row in GAME["Fish"]:
        item, low, high, _, _, where, when = [x.strip() for x in row.strip("()").split(",")]
        deep = f"{number(float(low))}–{number(float(high))} m" if float(high) < 100 else f"{number(float(low))} m and more"
        out.setdefault(item, []).append(f"in water {deep} deep{WATERS[where]}{WHEN[when]}")
    return out


def obtaining(members):
    out = []

    def part(head, body):
        out.append(f'<h3 id="{slug(head)}">{head}</h3>{body}')

    sold = [m for m in members if ITEMS[m]["InShop"] and not ITEMS[m]["Goods"]]
    if sold:
        rows = [[named(m), "towns only" if ITEMS[m]["TownOnly"] else "villages and towns", f'about {money(round(ITEMS[m]["Price"] * 1.15))}'] for m in sold]
        part("Shops", table(["Item", "Sold in", inline("[[Trading|Usual price]]")], rows))
    clinic = [m for m in members if ITEMS[m]["AtClinic"]]
    if clinic:
        part("Clinics", table(["Item", "Price"], [[named(m), money(ITEMS[m]["Price"] * 5 // 4 // 5 * 5)] for m in clinic]))
    made = [r for r in GAME["Recipes"] if r["Makes"] in members]
    if made:
        part("Crafting", "".join(recipe_box(r) for r in made))
    for m in members:
        for source, target in GAME["Smoked"].items():
            if target == m:
                part("Smoking", f"<p>{named(source)} hung in a {link('Smoker', 'smoker')} becomes {named(m)} after three hours.</p>")
        for source, target in GAME["Dried"].items():
            if target["Item"] == m:
                part("Drying", f"<p>{named(source)} on a {link('Drying rack', 'drying rack')} becomes {named(m)} after ten hours of sun" + (f", with one {named('salt')} for every six" if target["Salted"] else "") + ".</p>")
    grown = [f for f in GAME["Forage"] if f["Item"] in members]
    if grown:
        season = lambda f: "as many" if f["Storms"] == 1 else "more" if f["Storms"] > 1 else "fewer"
        part("Foraging", table(["Place", "At most", "Per day", "In the storm season"], [[link(KINDS[f["On"]]), f["Most"], number(f["PerDay"]), season(f)] for f in grown]))
    whole = sum(b["Weight"] for b in GAME["Beach"])
    for b in GAME["Beach"]:
        if b["Item"] in members:
            part("Beachcombing", f'<p>{number(100 * b["Weight"] / whole)}% of everything that {link("Beachcombing", "washes up")} on beaches. Storms bring more of it.</p>')
    if "coconut" in members:
        part("Palms", f"<p>About eleven a day fall from the palms of every island that has some, until eight are lying there.</p>")
    for c in GAME["Crates"]:
        if c["Item"] in members:
            part("Washed-up crates", f'<p>One in seven {link("Washed-up crate", "washed-up crates")} holds {"one" if c["Most"] == 1 else "one to " + str(c["Most"])} of it.</p>')
    habits = fish_habits()
    hooked = [m for m in members if m in habits]
    if hooked:
        part("Fishing", "".join(f"<p>Bites on a {link('Handline', 'handline')} or {link('Fishing rod', 'rod')} " + inline(", and ".join(habits[m])) + ".</p>" for m in hooked))
    for m in members:
        if m in NET:
            part("Nets", f'<p>{number(100 * NET[m] / sum(NET.values()))}% of what a {link("Fishing net", "fishing net")} catches.</p>')
    if "crab" in members:
        part("Crab pots", f'<p>The main catch of {link("Crab pot", "crab pots")}.</p>')
    found = [(l, t) for l in GAME["Loot"] for t in l["Table"] if t["Item"] in members]
    if found:
        rows = []
        for l, t in found:
            rows.append([", ".join(link(w) for w in WHERE[l["What"]]), l["Name"], named(t["Item"]), f'{number(100 * t["Weight"] / sum(x["Weight"] for x in l["Table"]))}%', f'1–{t["Most"]}' if t["Most"] > 1 else "1", named(l["Tool"]) if l["Tool"] else "—"])
        part("Searching", table(["Where", "What is searched", "Item", "Chance per find", "Number", "Tool"], rows))
    left = [i for i in ITEMS if ITEMS[i]["Leaves"] in members and article_of(i) != article_of(members[0])]
    if left:
        part("Left over", "<p>Left over from " + ", ".join(named(i) for i in left) + ".</p>")
    return "".join(out)


def usage(members):
    out = []

    def part(head, body):
        out.append(f'<h3 id="{slug(head)}">{head}</h3>{body}')

    eaten = [m for m in members if (ITEMS[m]["Kcal"] > 0 or ITEMS[m]["Litres"] > 0)]
    if eaten:
        rows = []
        for m in eaten:
            k = ITEMS[m]
            macros = "–".join(str(round(100 * x)) for x in k["Macros"]) if k["Kcal"] > 0 else "—"
            rows.append([named(m), number(k["Kcal"]) if k["Kcal"] else "—", f'{number(k["Litres"])} L' if k["Litres"] else "—", k["Bites"], macros, hours(k["KeepsHours"]), hours(k["OpenHours"]) if k["OpenHours"] else "—", "risky" if k["Raw"] else "yes"])
        part("Eating and drinking", table(["Item", inline("[[Food|kcal]]"), inline("[[Water]]"), "Bites", "Protein–fat–carbs %", inline("[[Freshness|Keeps]]"), "Keeps opened", "Safe as it is"], rows))
    using = [r for r in GAME["Recipes"] if any(n["Item"] in members for n in r["Needs"]) or any(a in members for a in r["Any"])]
    if using:
        part("Crafting ingredient", "".join(recipe_box(r) for r in using))
    pieces = [(p, n["Count"]) for p in GAME["Pieces"] for n in p["Needs"] if n["Item"] in members]
    if pieces:
        part("Building", table(["Piece", "Needs of it"], [[link("Building#" + p["Name"], p["Name"]), c] for p, c in pieces]))
    for m in members:
        if m in GAME["Smoked"]:
            part("Smoking", f"<p>Becomes {named(GAME['Smoked'][m])} in a {link('Smoker', 'smoker')}.</p>")
        if m in GAME["Dried"]:
            part("Drying", f"<p>Becomes {named(GAME['Dried'][m]['Item'])} on a {link('Drying rack', 'drying rack')}.</p>")
    brewed = [(b, n["Count"]) for b in GAME["Brews"] for n in b["Needs"] if n["Item"] in members]
    if brewed:
        part("Brewing", table(["Beer", "Needs of it for a batch"], [[link(article_of(b["Id"] + "-3")), c] for b, c in brewed]))
    wanted = [m for m in members if m in WANTED]
    if wanted:
        part("Jobs", table(["Item", "Number asked for", "Why"], [[named(m), f"{WANTED[m][0]}–{WANTED[m][1]}", WANTED[m][2]] for m in wanted]) + f'<p>Village and town {link("Job board", "boards")} ask for it and pay about a third more than it is worth.</p>')
    sold = [m for m in members if ITEMS[m]["AtMarket"]]
    if sold:
        part("Selling", table(["Item", "Bought by markets in", inline("[[Trading|Usual price]]")], [[named(m), "towns only" if ITEMS[m]["TownOnly"] else "villages and towns", f'about {money(round(ITEMS[m]["Price"] * (0.8 * (1.12 if ITEMS[m]["TownOnly"] else 1))))}'] for m in sold]))
    return "".join(out)


def hours(h):
    return "for ever" if h == 0 else f"{number(h)} h" if h < 48 else f"{number(round(h / 24, 1))} days"


def item_infobox(title):
    members = MEMBERS[title]
    k = ITEMS[members[0]]
    rows = []

    def row(name, value):
        rows.append((name, value))

    spread = lambda key, show: show(ITEMS[members[0]][key]) if len({ITEMS[m][key] for m in members}) == 1 else f"{show(min(ITEMS[m][key] for m in members))} – {show(max(ITEMS[m][key] for m in members))}"
    row("[[Carrying|Weight]]", spread("Kilos", lambda x: f"{number(x)} kg"))
    if k["InShop"] or k["AtMarket"] or k["Price"]:
        row("Worth", spread("Price", money))
    if k["InShop"]:
        row("Sold in", "Towns" if all(ITEMS[m]["TownOnly"] for m in members) else "Villages and towns")
    if k["AtMarket"]:
        row("Bought in", "Towns" if all(ITEMS[m]["TownOnly"] for m in members) else "Villages and towns")
    if k["Kcal"]:
        row("[[Food|Energy]]", spread("Kcal", lambda x: f"{number(x)} kcal"))
    if k["Litres"]:
        row("[[Water]]", spread("Litres", lambda x: f"{number(x)} L"))
    if k["Bites"] > 1 and (k["Kcal"] or k["Litres"]):
        row("Bites", str(k["Bites"]))
    if k["KeepsHours"]:
        row("[[Freshness|Keeps]]", hours(k["KeepsHours"]))
    if k["Alcohol"]:
        row("[[Drinking|Alcohol]]", spread("Alcohol", lambda x: f"{number(x)} beers"))
    if k["Wear"] != "Nowhere":
        row("[[Clothing|Worn]]", {"Hat": "on the head", "Eyes": "on the eyes", "Top": "top", "Bottom": "bottom", "Shoes": "on the feet"}[k["Wear"]])
        row("[[Temperature|Warmth]]", number(k["Warm"]))
        row("Rain protection", f"{round(100 * k['Dry'])}%")
        row("[[Sunburn|Sun protection]]", f"{round(100 * k['Shade'])}%")
    if k["Cast"]:
        row("Cast", f"{number(k['Cast'])} m")
    if k["Holds"]:
        row("Holds", f"{number(k['Holds'])} kg")
    if k["Places"]:
        row("Put up", "in shallow water" if k["PlacesInWater"] else "on land")
    if k["Sleeps"]:
        row("[[Sleep]]", f"{round(100 * k['Sleeps'])}% of a bed")
    if k["Cure"] != "None":
        row("Kind", "[[Medicine]]")
    if any(ITEMS[m]["Contraband"] for m in members):
        row("[[Customs]]", "contraband")
    if any(ITEMS[m]["Heavy"] for m in members):
        row("Heavy", "too heavy for a bag")
    icons = "".join(icon(m, len(members) == 1) if len(members) == 1 else f'<span title="{html.escape(ITEMS[m]["Name"])}">{icon(m)}</span>' for m in members[:24])
    return box(title, f'<div class="icons{" many" if len(members) > 1 else ""}">{icons}</div>', rows)


def box(title, top, rows):
    body = "".join(f"<tr><th>{inline(a)}</th><td>{inline(b)}</td></tr>" for a, b in rows)
    return f'<aside class="infobox"><h2>{html.escape(title)}</h2>{top}<table>{body}</table></aside>'


def navbox(name):
    if name not in NAVBOXES:
        problems.append(f"there is no navigation box {name}")
        return ""
    rows = []
    for group, titles in NAVBOXES[name]:
        rows.append(f"<tr><th>{html.escape(group)}</th><td>" + " · ".join(link(*[t.strip() for t in entry.split("|")]) for entry in titles) + "</td></tr>")
    return f'<details class="navbox" open><summary>{html.escape(name)}</summary><table>{"".join(rows)}</table></details>'


def render(page):
    """Its text as HTML, what stands in the box at its right, and its headings."""
    out, aside, heads, navs = [], [], [], []
    lines = page.text.split("\n")
    i, lists = 0, []
    para = []

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def close(depth=0):
        while len(lists) > depth:
            out.append("</li></" + lists.pop() + ">")

    while i < len(lines):
        line = lines[i].rstrip()
        i += 1
        marker = re.match(r"^([*#]+) (.*)", line)
        if not marker:
            close()
        if not line:
            flush()
        elif marker:
            flush()
            depth, kind = len(marker[1]), "ul" if marker[1][-1] == "*" else "ol"
            if len(lists) > depth:
                close(depth)
            if len(lists) == depth:
                out.append("</li><li>")
            while len(lists) < depth:
                lists.append(kind)
                out.append(f"<{kind}><li>")
            out.append(inline(marker[2]))
        elif re.match(r"^==+ .+ ==+$", line):
            flush()
            level = len(line.split(" ")[0])
            head = line.strip("= ")
            heads.append((level, head))
            out.append(f'<h{level} id="{slug(head)}">{inline(head)}</h{level}>')
        elif line.startswith("{|"):
            flush()
            rows, head = [], []
            while i < len(lines) and not lines[i].startswith("|}"):
                cells = lines[i].strip()
                if cells.startswith("!"):
                    head = [inline(c.strip()) for c in cells[1:].split("!!")]
                elif cells.startswith("|"):
                    rows.append([inline(c.strip()) for c in cells[1:].split("||")])
                i += 1
            i += 1
            out.append(table(head, rows))
        elif line.startswith("{{infobox"):
            flush()
            rows, top, name = [], "", page.title
            while i < len(lines) and lines[i].strip() != "}}":
                key, _, value = lines[i].strip().lstrip("|").partition("=")
                key, value = key.strip(), value.strip()
                if key == "picture":
                    top += picture(value, "", "boxpicture")
                elif key == "title":
                    name = value
                elif key:
                    rows.append((key, value))
                i += 1
            i += 1
            aside.append(box(name, top, rows))
        elif re.match(r"\{\{(item|obtaining|usage|main|about|note|spoiler|picture|gallery|nav|recipes|auto|raw-html-home)\b", line):
            flush()
            what, *args = line.strip("{}").split("|")
            if what == "item":
                aside.append(item_infobox(page.title))
            elif what == "obtaining":
                body = obtaining(MEMBERS[page.title])
                if body:
                    heads.append((2, "Obtaining"))
                    heads += [(3, html.unescape(h)) for h in re.findall(r"<h3[^>]*>(.*?)</h3>", body)]
                    out.append('<h2 id="Obtaining">Obtaining</h2>' + body)
            elif what == "usage":
                body = usage(MEMBERS[page.title])
                if body:
                    if not any(h == "Usage" for _, h in heads):
                        heads.append((2, "Usage"))
                        out.append('<h2 id="Usage">Usage</h2>')
                    heads += [(3, html.unescape(h)) for h in re.findall(r"<h3[^>]*>(.*?)</h3>", body)]
                    out.append(body)
            elif what == "main":
                out.append('<p class="hatnote">Main article: ' + ", ".join(link(a) for a in args) + "</p>")
            elif what == "about":
                out.append(f'<p class="hatnote">{inline("|".join(args))}</p>')
            elif what == "note":
                out.append(f'<div class="note">{inline("|".join(args))}</div>')
            elif what == "spoiler":
                out.append('<div class="note spoiler"><b>Spoilers.</b> This article tells what is better found out by playing.</div>')
            elif what == "picture":
                out.append(picture(args[0], inline(args[1]) if len(args) > 1 else ""))
            elif what == "gallery":
                out.append('<div class="gallery">' + "".join(picture(a.split("=")[0], inline(a.split("=")[1]), "") for a in args) + "</div>")
            elif what == "nav":
                navs += args
            elif what == "recipes":
                out.append("".join(recipe_box(r) for r in GAME["Recipes"] if r["At"] == args[0]))
            elif what == "auto":
                out.append(AUTO[args[0]]())
            elif what == "raw-html-home":
                out.append(home())
            else:
                problems.append(f"{page.title}: nobody knows {{{{{what}}}}}")
        elif line.startswith("[[Category:"):
            flush()
            page.categories += re.findall(r"\[\[Category:(.+?)\]\]", line)
        else:
            para.append(line)
    flush()
    close()
    return "".join(out), "".join(aside), heads, navs


# ------------------------------------------------------------------------------------------------ what is worked out of the game's tables


def all_items():
    rows = []
    for title in sorted(MEMBERS, key=str.lower):
        k = ITEMS[MEMBERS[title][0]]
        rows.append([f'<span class="item">{icon(MEMBERS[title][0])}{link(title)}</span>', f'{number(k["Kilos"])} kg', money(k["Price"]) if k["Price"] else "—", "yes" if k["InShop"] else "—", "yes" if k["AtMarket"] else "—"])
    return table(["Item", "Weight", "Worth", "Sold in shops", "Bought by markets"], rows, "sortable")


def foods():
    rows = []
    for i, k in ITEMS.items():
        if k["Kcal"] > 0 and not k["Alcohol"]:
            rows.append([named(i), f'{number(k["Kcal"])}', f'{number(k["Litres"])} L' if k["Litres"] else "—", number(k["Kilos"]), round(k["Kcal"] / k["Kilos"]), hours(k["KeepsHours"]), "risky" if k["Raw"] else "yes"])
    return table(["Food", "kcal", "Water", "kg", "kcal per kg", "Keeps", "Safe as it is"], sorted(rows, key=lambda r: -r[4]), "sortable")


def boats():
    rows = []
    for b in GAME["Boats"]:
        rows.append([link(BOATS[b["Name"]]), f'{number(b["TopSpeed"])} m/s', f'{number(b["Holds"])} kg', f'{number(b["Length"])} × {number(b["Beam"])} m', f'{number(b["FuelLitres"])} L' if b["FuelLitres"] else "—", f'{number(b["FuelPerMinute"])} L/min' if b["FuelPerMinute"] else "—", f'{number(b["SinksAt"])} L'])
    return table(["Boat", "Top speed", "Cargo", "Length × beam", "Tank", "Uses at full power", "Sinks with"], rows, "sortable")


BOATS = {"Leaky rowboat": "Rowboat", "Small outboard": "Outboard", "Motorboat": "Motorboat", "Cargo skiff": "Cargo skiff", "Doug's taxi": "Doug's Taxi", "Ferry": "Ferry", "Trawler": "Trawler", "Jet ski": "Jet ski", "Seaplane": "Seaplane", "Cargo ship": "Cargo ship"}


def clothes():
    rows = []
    for title, members in MEMBERS.items():
        k = ITEMS[members[0]]
        if k["Wear"] != "Nowhere":
            rows.append([f'<span class="item">{icon(members[0])}{link(title)}</span>', k["Wear"].lower(), number(k["Warm"]), f'{round(100 * k["Dry"])}%', f'{round(100 * k["Shade"])}%', money(k["Price"])])
    return table(["Garment", "Place", "Warmth", "Rain", "Sun", "Worth"], rows, "sortable")


def loot(place):
    out = []
    for l in GAME["Loot"]:
        if place in WHERE[l["What"]]:
            whole = sum(t["Weight"] for t in l["Table"])
            out.append(f'<h3 id="{slug(l["Name"])}">{l["Name"][0].upper() + l["Name"][1:]}</h3><p>Takes {number(l["Seconds"])} seconds' + (f' and a {named(l["Tool"])}' if l["Tool"] else "") + f'. Up to {l["Finds"]} different thing{"s" if l["Finds"] > 1 else ""}; there is something in it again after {number(l["Days"])} days.</p>'
                       + table(["Item", "Chance per find", "Number"], [[named(t["Item"]), f'{number(100 * t["Weight"] / whole)}%', f'1–{t["Most"]}' if t["Most"] > 1 else "1"] for t in l["Table"]]))
    return "".join(out)


def pieces():
    out = []
    for p in GAME["Pieces"]:
        out.append(f'<tr id="{slug(p["Name"])}"><td><img class="pixel" src="../assets/pictures/{p["Model"].replace("_", "-")}.png" width="64" height="64" alt=""></td><td><b>{p["Name"]}</b></td><td>{html.escape(p["Tip"])}</td><td>{"".join(stack(n["Item"], n["Count"]) for n in p["Needs"])}</td></tr>')
    return '<div class="scroll"><table class="data"><thead><tr><th></th><th>Piece</th><th>Description</th><th>Materials</th></tr></thead><tbody>' + "".join(out) + "</tbody></table></div>"


def brews():
    words = ["Awful", "Poor", "Decent", "Good", "Lovely"]
    rows = [[link(article_of(b["Id"] + "-3")), number(b["Strong"]), "".join(stack(n["Item"], n["Count"]) for n in b["Needs"]) + stack("water", b["Water"])] + [money(w) for w in b["Worth"]] for b in GAME["Brews"]]
    return table(["Beer", "Alcohol", "Ingredients"] + words, rows)


def forage():
    place = defaultdict(list)
    for f in GAME["Forage"]:
        place[f["On"]].append(f)
    return "".join(f'<h3 id="{slug(KINDS[p])}">{link(KINDS[p])}</h3>' + table(["Item", "At most", "New per day"], [[named(f["Item"]), f["Most"], number(f["PerDay"])] for f in fs]) for p, fs in place.items())


def beach():
    whole = sum(b["Weight"] for b in GAME["Beach"])
    return table(["Item", "Chance"], [[named(b["Item"]), f'{number(100 * b["Weight"] / whole)}%'] for b in GAME["Beach"]])


def crates():
    return table(["Item", "Number"], [[named(c["Item"]), f'1–{c["Most"]}' if c["Most"] > 1 else "1"] for c in GAME["Crates"]])


def trade():
    return table(["Goods", "Weight", "Worth"], [[f'<span class="item">{icon(g["Id"])}{g["Name"]}</span>', f'{number(g["Kilos"])} kg', money(g["Price"])] for g in GAME["Trade"]])


def ventures():
    return table(["Business", "Says the bank", "Needs at least", "Costs a day"], [[link(VENTURES.get(v["Name"], v["Name"]), v["Name"]), html.escape(v["Says"]), ", ".join(v["Needs"]), money(v["Upkeep"])] for v in GAME["Ventures"]])


VENTURES = {"Taxi": "Company#Taxi", "Ferry line": "Company#Ferry line", "Trawler": "Company#Trawler", "Freight": "Company#Freight", "Beach bar": "Beach bar", "Cabins": "Cabin", "Cannery": "Cannery", "Resort": "Dead resort", "Airstrip": "Airstrip"}


def tutorials():
    return '<ul class="columns">' + "".join(f"<li>{link(t)}</li>" for t in sorted(pages) if t.startswith("Tutorial:") and not pages[t].redirect) + "</ul>"


def medicines():
    return table(["Medicine", "In shops", "At clinics"], [[named(i), f'about {money(round(k["Price"] * 1.15))}' if k["InShop"] else "—", money(k["Price"] * 5 // 4 // 5 * 5)] for i, k in ITEMS.items() if k["Cure"] != "None"])


AUTO = {"items": all_items, "foods": foods, "boats": boats, "clothes": clothes, "pieces": pieces, "brews": brews, "forage": forage, "beach": beach, "crates": crates, "trade": trade, "ventures": ventures, "tutorials": tutorials, "medicines": medicines}
for _place in {w for where in WHERE.values() for w in where}:
    AUTO["loot " + _place] = (lambda p: lambda: loot(p))(_place)


def home():
    def tile(title, entries):
        return f'<section class="tile"><h2>{title}</h2><ul>' + "".join(f"<li>{link(*e) if isinstance(e, tuple) else link(e)}</li>" for e in entries) + "</ul></section>"

    def big(title, name, picture_name, text):
        return f'<a class="card" href="{resolve(title).file}"><img class="pixel" src="../assets/pictures/{picture_name}.png" alt=""><span><b>{name}</b>{text}</span></a>'

    facts = [l.strip()[2:] for l in open(os.path.join(CONTENT, "did-you-know.txt"), encoding="utf-8") if l.startswith("* ")]
    return (
        '<div class="hero"><img class="pixel" src="../assets/pictures/island-sandbar.png" alt="A very small island"><div><h1>Welcome to the Island? I Hardly Know Her Wiki</h1>'
        f'<p>Everything about the survival tycoon game with gulls: {len(articles)} articles, about {len(MEMBERS)} kinds of things, and one hurricane with feelings.</p>'
        f'<p><a class="button" href="{resolve("Tutorial:First day").file}">Your first day</a> <a class="button" href="{resolve("Tutorials").file}">All guides</a> <a class="button" href="{resolve("Gameplay").file}">Gameplay</a> <a class="button" href="{resolve("Getting the game").file}">Get the game</a></p></div></div>'
        '<div class="cards">' + big("Item", "Items", "seachest", "from coconuts to golden toilets") + big("Islands", "Islands", "island-village", "eighteen kinds of them") + big("Boats", "Boats", "rowboat", "what floats, and for how long")
        + big("Survival", "Survival", "campfire", "water, food, sleep, warmth") + big("Creatures", "Creatures", "boar", "and what they want from you") + big("People", "People", "people", "Doug, Greta, Merv, Norman") + big("Company", "Business", "ferry", "from handline to cargo ship")
        + big("Events", "Events", "storm", "storms, blimps, elections") + "</div>"
        '<div class="tiles">'
        + tile("Beginners", [("Tutorial:First day", "Your first day"), ("Tutorial:Fishing", "How to fish"), ("Tutorial:Not dying of thirst", "How to find water"), ("Tutorial:Paying the bank", "How to pay the bank"), ("Tutorial:Best things to sell early", "What to sell first"), "Controls"])
        + tile("Gameplay", ["Crafting", "Building", "Cooking", "Fishing", "Trading", "Job board", "Diving", "Brewing", "Company", "Multiplayer"])
        + tile("The body", ["Water", "Food", "Sleep", "Temperature", "Sunburn", "Injuries", "Illness", "Drinking", "Smoking", "Death"])
        + tile("The world", ["Calendar", "Weather", "Hurricane", "Tide", "Wreck", "Phone", "Bank", "Opinion", "The light under the water"])
        + tile("Guides", [("Tutorial:Outboard by day 14", "An outboard by day 14"), ("Tutorial:Building a house", "Building a house"), ("Tutorial:Surviving a hurricane", "Surviving a hurricane"), ("Tutorial:Salvaging a wreck", "Salvaging a wreck"), ("Tutorial:Smuggling cheese", "Smuggling cheese"), ("Tutorial:Brewing beer people like", "Brewing beer people like"), ("Tutorials", "More guides…")])
        + '<section class="tile"><h2>Did you know…</h2><ul>' + "".join(f"<li>{inline(f)}</li>" for f in facts) + "</ul></section>"
        + "</div>"
    )


# ------------------------------------------------------------------------------------------------ pages

current = None
SIDE = [("Wiki", [("Main Page", "Main page"), ("Special:All pages", "All pages"), ("Special:Categories", "Categories"), ("Getting the game", "Get the game")]), ("Guides", [("Tutorials", "All guides"), ("Tutorial:First day", "First day"), ("Controls", "Controls")]),
        ("Game", [("Gameplay", "Gameplay"), ("Item", "Items"), ("Crafting", "Crafting"), ("Islands", "Islands"), ("Boats", "Boats"), ("People", "People"), ("Creatures", "Creatures"), ("Survival", "Survival"), ("Phone", "Phone"), ("Company", "Business"), ("Events", "Events"), ("Multiplayer", "Multiplayer")])]


def frame(title, body, categories=(), shown=None):
    side = "".join(f"<h3>{h}</h3><ul>" + "".join(f"<li>{link(t, n)}</li>" for t, n in entries) + "</ul>" for h, entries in SIDE)
    cats = '<div class="categories">Categories: ' + " · ".join(link("Category:" + c, c) for c in sorted(set(categories))) + "</div>" if categories else ""
    main = "Main Page" == title
    shown = html.escape(shown or title)
    heading = "" if main else f'<h1 class="title">{shown}</h1>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(NAME) if main else shown + " – " + html.escape(NAME)}</title>
<meta name="description" content="{html.escape(current.lead or NAME)}">
<link rel="icon" href="../assets/icon.png">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<a class="skip" href="#content">Skip to the article</a>
<header><button id="menu" aria-label="Menu">☰</button><a class="logo" href="{pages["Main Page"].file}"><img src="../assets/icon.png" alt="" width="36" height="36"><span>Island? I Hardly Know Her <b>Wiki</b></span></a>
<form id="search" role="search" autocomplete="off"><input type="search" placeholder="Search the wiki" aria-label="Search the wiki"><div id="results"></div></form>
<button id="theme" aria-label="Light or dark">◐</button></header>
<div class="layout"><nav class="side">{side}</nav>
<main id="content">{heading}{body}{cats}</main></div>
<footer>Text and pictures belong to the makers of <i>Island? I Hardly Know Her</i>. Prices are the usual ones: every island has its own.</footer>
<script src="../assets/search.js"></script><script src="../assets/wiki.js"></script>
</body>
</html>
"""


def toc(heads):
    if len(heads) < 4:
        return ""
    return '<details class="toc" open><summary>Contents</summary><ol>' + "".join(f'<li class="l{l}"><a href="#{slug(h)}">{inline(h)}</a></li>' for l, h in heads) + "</ol></details>"


# Categories and lists are pages, too: known before the first link to them is written.
found = defaultdict(list)
for page in pages.values():
    if not page.redirect:
        for c in re.findall(r"^\[\[Category:(.+?)\]\]|\]\] ?\[\[Category:(.+?)\]\]", page.text, re.M):
            pass
        for c in re.findall(r"\[\[Category:(.+?)\]\]", page.text):
            found[c].append(page.title)
articles = [p for p in pages.values() if not p.redirect]
for c in found:
    add(Page("Category:" + c, "", ""))
add(Page("Special:All pages", "", ""))
add(Page("Special:Categories", "", ""))

files = defaultdict(list)
for p in pages.values():
    files[p.file.lower()].append(p.title)
problems += [f"these have the same file name: {t}" for t in files.values() if len(t) > 1]


def write(page, content):
    with open(os.path.join(OUT, "w", page.file), "w", encoding="utf-8") as f:
        f.write(content)


search = []
for page in articles:
    current = page
    if not page.text.strip():
        problems.append(f"{page.title} is empty")
    body, aside, heads, navs = render(page)
    plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    lead = re.search(r"<p>(.*?)</p>", body)
    page.lead = html.unescape(re.sub(r"<[^>]+>", "", lead[1]))[:200] if lead else ""
    parts = re.split(r"(?=<h2 )", body, maxsplit=1)
    contents = toc(heads)
    body = aside + parts[0] + contents + (parts[1] if len(parts) > 1 else "") + "".join(navbox(n) for n in navs)
    shown = page.title.replace("Tutorial:", "Guide: ")
    write(page, frame(page.title, body, page.categories, shown))
    search.append([page.title.replace("Tutorial:", "Guide: "), page.file, page.lead[:110], plain[:1800].lower()])

for page in [p for p in pages.values() if p.redirect]:
    target = resolve(page.title)
    current = page
    if target is None or target.redirect:
        problems.append(f"{page.title} leads to {page.redirect}, which is not an article")
        continue
    write(page, f'<!doctype html><meta charset="utf-8"><title>{html.escape(target.title)}</title><meta http-equiv="refresh" content="0; url={target.file}"><link rel="canonical" href="{target.file}"><p><a href="{target.file}">{html.escape(target.title)}</a>')
    search.append([page.title, target.file, "see " + target.title, ""])

for c, titles in found.items():
    current = pages["Category:" + c]
    current.lead = f"Articles about {c}."
    write(current, frame(current.title, f"<p>{len(titles)} articles are in this category.</p><ul class=\"columns\">" + "".join(f"<li>{link(t)}</li>" for t in sorted(titles)) + "</ul>"))
current = pages["Special:All pages"]
letters = defaultdict(list)
for p in sorted(articles, key=lambda p: p.title.lower()):
    letters[p.title[0].upper()].append(p.title)
write(current, frame("All pages", "".join(f'<h2 id="{l}">{l}</h2><ul class="columns">' + "".join(f"<li>{link(t)}</li>" for t in ts) + "</ul>" for l, ts in letters.items())))
current = pages["Special:Categories"]
write(current, frame("Categories", '<ul class="columns">' + "".join(f'<li>{link("Category:" + c, c)} ({len(t)})</li>' for c, t in sorted(found.items())) + "</ul>"))

with open(os.path.join(OUT, "assets", "search.js"), "w", encoding="utf-8") as f:
    f.write("window.PAGES=" + json.dumps(search, ensure_ascii=False, separators=(",", ":")) + ";")
start = pages["Main Page"].file
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
    f.write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{html.escape(NAME)}</title><meta http-equiv="refresh" content="0; url=w/{start}"><link rel="canonical" href="w/{start}"><p><a href="w/{start}">{html.escape(NAME)}</a>')
with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as f:
    f.write('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Not on any map</title><style>body{font:18px/1.5 system-ui;margin:15vh auto;max-width:32em;padding:0 1em;text-align:center;background:#dff3f2;color:#12343b}a{color:#0a6b74}</style>'
            '<h1>Not on any map</h1><p>There is no such page. Doug says he knows the way, but he says that every time.</p><p><a id="home" href="/">To the main page</a></p>'
            "<script>var p=location.pathname.split('/w/')[0];var a=document.getElementById('home');if(location.pathname.indexOf('/w/')>=0)a.href=p+'/index.html';else{var first='/'+location.pathname.split('/')[1];a.href='/index.html';fetch(first+'/assets/icon.png').then(function(r){if(r.ok)a.href=first+'/index.html'}).catch(function(){})}</script>")

# ------------------------------------------------------------------------------------------------ is it right?

there = set()
for folder, _, names in os.walk(OUT):
    there |= {os.path.relpath(os.path.join(folder, n), OUT).replace(os.sep, "/") for n in names}
BANNED = re.compile(r"\.cs\b|\bRules\.|\bpackets?\b|\bM\d{1,2}\b|--[a-z]|\bseed\b|\bJSON\b|\bC#|\bcompil|\bunit test|\bthe host's machine\b|\bsave file|\bsection\b \"|\bnobody has (?:played|checked)|\bId\b|\bAPI\b|\bGPU\b|\bshader|\bsource code\b|\bcodebase\b|/Users/|eos\.|\bSDK\b", re.I)
linked = defaultdict(int)
for name in sorted(there):
    if not name.endswith(".html"):
        continue
    text = open(os.path.join(OUT, name), encoding="utf-8").read()
    for target in re.findall(r'(?:href|src)="([^"#]+)(?:#[^"]*)?"', text):
        if target.startswith(("http", "data:")) or name == "404.html":
            continue
        path = os.path.normpath(os.path.join(os.path.dirname(name), target)).replace(os.sep, "/")
        if path not in there:
            problems.append(f"{name}: {target} is not there (capitals count)")
        linked[path] += 1
    if name.startswith("w/"):
        ids = set(re.findall(r'id="([^"]+)"', text))
        for target, anchor in re.findall(r'href="([^"#]*)#([^"]+)"', text):
            other = text if not target else open(os.path.join(OUT, "w", target), encoding="utf-8").read() if os.path.exists(os.path.join(OUT, "w", target)) else ""
            if f'id="{anchor}"' not in other:
                problems.append(f"{name}: there is no {anchor} in {target or 'it'}")
        body = re.search(r"<main.*?</main>", text, re.S)
        plain = html.unescape(re.sub(r"<[^>]+>", " ", body[0])) if body else ""
        for bad in {m.group(0) for m in BANNED.finditer(plain)}:
            problems.append(f'{name}: "{bad}" is about how the game is made, not about the game')
for page in articles:
    if linked.get("w/" + page.file, 0) <= 1 and page.title != "Main Page":
        problems.append(f"only the list of all pages leads to {page.title}")
    if not page.categories and page.title != "Main Page":
        problems.append(f"{page.title} has no category")

size = sum(os.path.getsize(os.path.join(OUT, n)) for n in there)
words = sum(len(re.sub(r"<[^>]+>", " ", open(os.path.join(OUT, n), encoding="utf-8").read()).split()) for n in there if n.startswith("w/"))
print(f"{len(articles)} articles, {len(pages) - len(articles)} other pages, {words:,} words, {size / 1e6:.1f} MB")
for p in sorted(set(problems)):
    print("WRONG ", p)
sys.exit(1 if problems else 0)
