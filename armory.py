#!/usr/bin/env python3
"""Export a World of Warcraft character from the official armory to JSON.

Usage: python3 armory.py "Firstname Lastname"            (WoW Forever)
       python3 armory.py classic Name Realm
       python3 armory.py <armory character link>
"""
import argparse, html, json, os, re, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

URL = "https://worldofwarcraft.blizzard.com/en-us/{path}/{region}/armory/character/{character}"

# In the order of the armory's "Game Version" menu. Forever has no realm in its addresses.
GAMES = {
    "retail": {"label": "World of Warcraft", "path": "modern", "wowhead": ""},
    "classic": {"label": "World of Warcraft Classic", "path": "classic1x", "wowhead": "/classic"},
    "tbc": {"label": "Burning Crusade Classic", "path": "classicann", "wowhead": "/tbc"},
    "mop": {"label": "Mists of Pandaria Classic", "path": "classic", "wowhead": "/mop-classic"},
    "forever": {"label": "World of Warcraft: Forever", "path": "forever", "wowhead": "/forever"},
}
REGIONS = ["us", "eu", "kr", "tw"]
SAVED = "~/.config/gearscry/default.json"

LINK = re.compile(
    r"worldofwarcraft\.blizzard\.com/[a-z]{2}-[a-z]{2}/"
    r"(?:(?P<path>[a-z0-9]+)/(?P<region>us|eu|kr|tw)/armory/character|character/(?P<retail>us|eu|kr|tw))/"
    r"(?P<character>[^?#\s]+)", re.I)


def parse_link(link):
    match = LINK.search(link)
    paths = {game["path"]: key for key, game in GAMES.items()} | {"worldsoul": "retail"}
    game = match and ("retail" if match["retail"] else paths.get(match["path"].lower()))
    parts = urllib.parse.unquote(match["character"]).strip("/").split("/") if game else []
    if len(parts) < (1 if game == "forever" else 2):
        sys.exit(f"Not an armory character link: {link}")
    return {"game": game, "region": (match["retail"] or match["region"]).lower(),
            "realm": None if game == "forever" else parts[0],
            "name": parts[0].replace("-", " ") if game == "forever" else parts[1]}


def to_slug(text):
    return "-".join(text.lower().replace("'", "").split())


def ask_character():
    """First-run setup in a terminal."""
    print("Paste your armory character link, or choose a Game Version:")
    for number, game in enumerate(GAMES.values(), 1):
        print(f'  {number}. {game["label"]}')
    keys = list(GAMES)
    answer = input("Link or number: ").strip()
    if LINK.search(answer):
        return parse_link(answer)
    if answer not in [str(n) for n in range(1, len(keys) + 1)]:
        sys.exit(f"Enter a link or a number from 1 to {len(keys)}.")
    game = keys[int(answer) - 1]
    region = input(f'Region ({", ".join(REGIONS)}) [us]: ').strip().lower() or "us"
    if region not in REGIONS:
        sys.exit(f"Unknown region: {region}")
    realm = None if game == "forever" else input("Realm: ").strip()
    return {"game": game, "region": region, "realm": realm, "name": input("Character name: ").strip()}


def fetch_profile(name, region, game, realm):
    slug = to_slug(name)
    parts = [slug] if game == "forever" else [to_slug(realm), slug]
    url = URL.format(path=GAMES[game]["path"], region=region,
                     character="/".join(urllib.parse.quote(part, safe="") for part in parts))
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            page = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        # The armory answers 500, not 404, for some characters it does not have.
        sys.exit(f"Armory returned HTTP {error.code} for {url} (check the name, realm and game version)")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach the armory: {error.reason}")
    match = re.search(r"characterProfileInitialState\s*=\s*", page)
    if not match:
        sys.exit(f"No character data found at {url} (wrong name, or the page changed)")
    data, _ = json.JSONDecoder().raw_decode(page, match.end())
    return slug, data["character"]


def stat_name(text):
    """One name for a rating stat, whether it is a sentence or a "+N" line."""
    return re.sub(r"^(Increases your|Increases|Improves) ", "", text).title()


def simplify_item(item):
    return {
        "name": item.get("name"),
        "id": item.get("id"),
        "quality": item.get("quality", {}).get("name"),
        "type": item.get("item_subclass", {}).get("name"),
        "armor": item.get("armor", {}).get("value"),
        # Classic names rating stats as sentences ("Improves ... by %s.").
        # Negated stats are the greyed-out ones that do not apply to the active spec.
        "stats": {stat_name(s["type"]["name"].replace(" by %s.", "")): s["value"]
                  for s in item.get("stats", []) if not s.get("is_negated")},
        # Damage, effects, enchants and set bonuses are kept as the armory sends them.
        **{k: item[k] for k in ("weapon", "spells", "enchantments", "set") if k in item},
    }


def export(character):
    stats = {}
    for group in character.get("stats", {}).get("groups", []):
        stats[group["name"]] = {s["slug"]: s.get("value", {}) for s in group["stats"] if s}
    return {
        "name": f'{character.get("name", "")} {character.get("surname", "")}'.strip(),
        "level": character.get("level"),
        "race": character.get("race", {}).get("name"),
        "class": character.get("class", {}).get("name"),
        "faction": character.get("faction", {}).get("name"),
        "spec": (character.get("spec") or {}).get("name"),
        "lastUpdated": character.get("lastUpdatedTimestamp", {}).get("iso8601"),
        "gear": {slot: simplify_item(i) for slot, i in character.get("gear", {}).items()},
        "stats": stats,
        "talents": [
            {"tree": spec["name"], "points": spec.get("spentPoints"),
             "picked": {t["name"]: t.get("rank") for t in spec.get("talents", [])}}
            for spec in character.get("specs", [])
        ],
    }


def summarize(data, previous):
    print(f'{data["name"]}: level {data["level"]} {data["race"]} {data["class"]} ({data["faction"]})')
    print(f'Game version: {GAMES[data["game"]]["label"]}')
    print(f'Armory last updated: {data["lastUpdated"]}\n')
    for slot, item in data["gear"].items():
        parts = [f'{item["armor"]} armor'] if item["armor"] else []
        parts += [f"{value} {stat}" for stat, value in item["stats"].items()]
        print(f'{slot:12} {item["name"]} [{", ".join(parts)}]')
    totals = []
    for group in data["stats"].values():
        for key in ("health", "mana", "stamina", "strength", "armor", "spell-power", "dodge", "parry", "block"):
            value = group.get(key, {}).get("value")
            if value is not None:
                totals.append(f"{key} {round(value, 2)}")
    print("\nTotals: " + ", ".join(totals))
    # Retail reports only the active spec's name; Classic versions list points and picks.
    if data["spec"]:
        print(f'Spec: {data["spec"]}')
    for tree in data["talents"]:
        if tree["points"] is None:
            continue
        print(f'{tree["tree"]} ({tree["points"]}): ' + ", ".join(f"{n} {r}" for n, r in tree["picked"].items()))
    if previous:
        old, new = previous["gear"], data["gear"]
        changes = [
            f'  {slot}: {old.get(slot, {}).get("name", "empty")} -> {new.get(slot, {}).get("name", "empty")}'
            for slot in sorted(set(old) | set(new))
            if old.get(slot, {}).get("name") != new.get(slot, {}).get("name")
        ]
        print("\nGear changes since last export:" if changes else "\nNo gear changes since last export.")
        print("\n".join(changes))


WOWHEAD = "https://www.wowhead.com"

# Wowhead inventory slot id -> armory gear keys it competes with
SLOTS = {1: ["head"], 2: ["neck"], 3: ["shoulder"], 5: ["chest"], 20: ["chest"], 6: ["waist"],
         7: ["leg"], 8: ["foot"], 9: ["wrist"], 10: ["hand"], 11: ["leftFinger", "rightFinger"],
         12: ["leftTrinket", "rightTrinket"], 16: ["back"], 13: ["weapon"], 21: ["weapon"],
         17: ["weapon", "offhand"], 14: ["offhand"], 22: ["offhand"], 23: ["offhand"]}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "gearscry"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8")
    except urllib.error.URLError as error:
        sys.exit(f"Item lookup failed for {url}: {error}")


def find_item_id(query, base):
    if query.isdigit():
        return int(query)
    url = f"{base}/search/suggestions-template?q={urllib.parse.quote_plus(query)}"
    items = [r for r in json.loads(get(url)).get("results", []) if r.get("type") == 3]
    exact = [r for r in items if r["name"].lower() == query.lower()]
    if len(exact) == 1:
        return exact[0]["id"]
    matches = "\n".join(f'  {r["id"]}  {r["name"]}' for r in exact or items)
    sys.exit(f"No single match for {query!r}. Try an item ID.\n{matches}")


def fetch_item(query, game):
    base = WOWHEAD + GAMES[game]["wowhead"]
    item_id = find_item_id(query, base)
    item = ET.fromstring(get(f"{base}/item={item_id}&xml")).find("item")
    if item is None:
        sys.exit(f"No item with ID {item_id}")
    tooltip = re.sub(r"<!--.*?-->", "", item.findtext("htmlTooltip", ""))
    tooltip = re.sub(r"<br\s*/?>|</tr>|</table>|</div>", "\n", tooltip)
    text = html.unescape(re.sub(r"<[^>]+>", " ", tooltip))
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    armor, stats = None, {}
    for line in lines:
        if match := re.fullmatch(r"(\d+) Armor", line):
            armor = int(match[1])
        elif match := re.fullmatch(r"\+(\d+) (.+)", line):
            stat = "Bonus Armor" if match[2] == "Armor" else match[2]
            stats[stat_name(stat)] = int(match[1])
        elif match := re.fullmatch(r"Equip: ((?:Increases|Improves) [a-z ]+?) by (\d+) ?\.", line):
            stats[stat_name(match[1])] = int(match[2])
    slot = item.find("inventorySlot")
    return {"id": item_id, "name": item.findtext("name"), "armor": armor, "stats": stats,
            "slot": int(slot.get("id", 0)) if slot is not None else 0, "lines": lines}


def compare(item, gear):
    print(f'\n=== {item["name"]} (item {item["id"]}, data from Wowhead) ===')
    print("\n".join(f"  {line}" for line in item["lines"] if not line.startswith("Sell Price")))
    slots = SLOTS.get(item["slot"])
    if not slots:
        print("\nNot an equippable slot, nothing to compare.")
        return
    # A two-hander replaces both hands; rings and trinkets replace one of two.
    groups = [slots] if item["slot"] == 17 else [[slot] for slot in slots]
    for group in groups:
        worn = [gear[slot] for slot in group if slot in gear]
        before = {}
        for old in worn:
            for stat, value in [("Armor", old["armor"]), *old["stats"].items()]:
                before[stat] = before.get(stat, 0) + (value or 0)
        after = {"Armor": item["armor"] or 0, **item["stats"]}
        names = " + ".join(old["name"] for old in worn) or "empty slot"
        print(f'\nSwapping out {names} ({", ".join(group)}):')
        for stat in dict.fromkeys([*after, *before]):
            change = after.get(stat, 0) - before.get(stat, 0)
            if change:
                print(f"  {change:+} {stat}")
    print("Not compared: block, weapon damage, equip effects, random suffixes. Check the tooltip.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name", nargs="*", help="[version] name [realm], or an armory link (default: your saved character)")
    parser.add_argument("-g", "--game", choices=list(GAMES), help="game version (default: forever; with no name, your saved one)")
    parser.add_argument("--realm", help="realm name, needed for every version except forever")
    parser.add_argument("--region", choices=REGIONS, help="default: saved, else us")
    parser.add_argument("--set-default", action="store_true", help="make this your saved character")
    parser.add_argument("--setup", action="store_true", help="choose game version and character from a menu")
    parser.add_argument("-i", "--item", action="append", default=[], help="item name or ID to compare with your gear (repeatable)")
    parser.add_argument("-o", "--output", help="output file (default: in ~/Documents/gearscry/)")
    args = parser.parse_args()

    saved_path = os.path.expanduser(SAVED)
    saved = {}
    if os.path.exists(saved_path):
        with open(saved_path, encoding="utf-8") as file:
            saved = {"game": "forever", **json.load(file)}  # 0.1 saved no game
    words = args.name
    # Shorthand: "classic Name Realm" instead of --game and --realm.
    if words and not args.game and words[0].lower() in GAMES:
        args.game, words = words[0].lower(), words[1:]
    name = " ".join(words)
    if args.setup or (not name and not saved):
        if not sys.stdin.isatty():
            sys.exit("No saved character yet. Give an armory link, or a name with --game and --realm.")
        choice, args.set_default = ask_character(), True
    elif "://" in name and not LINK.search(name):
        sys.exit(f"Not an armory character link: {name}")
    elif LINK.search(name):
        choice = parse_link(name)
    else:
        # A name without a version word is a Forever character.
        game = args.game or ("forever" if name else saved.get("game", "forever"))
        same = saved if saved.get("game") == game else {}
        # Outside Forever a character name is one word, so the rest is the realm.
        if game != "forever" and not args.realm and len(words) > 1:
            name, args.realm = words[0], " ".join(words[1:])
        if not name and not same:
            sys.exit(f"Your saved character is not from {GAMES[game]['label']}. Give a name.")
        choice = {"game": game, "name": name or same["name"],
                  "region": args.region or saved.get("region", "us"),
                  "realm": args.realm or same.get("realm")}
    game, region, realm, name = (choice[key] for key in ("game", "region", "realm", "name"))
    if not name or (game != "forever" and not realm):
        sys.exit(f"{GAMES[game]['label']} needs a character name" + ("." if game == "forever" else " and realm."))

    slug, character = fetch_profile(name, region, game, realm)
    # The first character looked up becomes the default.
    if args.set_default or not saved:
        os.makedirs(os.path.dirname(saved_path), exist_ok=True)
        with open(saved_path, "w", encoding="utf-8") as file:
            json.dump(choice, file)
    # Forever keeps its 0.1 file name so gear changes carry over.
    stem = [region, slug] if game == "forever" else [game, region, to_slug(realm), slug]
    stem = "-".join(re.sub(r"[^\w-]", "", part) for part in stem)
    path = args.output or os.path.expanduser(f"~/Documents/gearscry/{stem}.json")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    previous = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as file:
            previous = json.load(file)
    data = {"game": game, **export(character)}
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    summarize(data, previous)
    print(f"\nSaved {path}")
    for query in args.item:
        compare(fetch_item(query, game), data["gear"])


if __name__ == "__main__":
    main()
