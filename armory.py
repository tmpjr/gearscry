#!/usr/bin/env python3
"""Export a WoW Forever character from the official armory to JSON.

Usage: python3 armory.py "Firstname Lastname" [--region us]
"""
import argparse, html, json, os, re, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

URL = "https://worldofwarcraft.blizzard.com/en-us/forever/{region}/armory/character/{slug}"


def fetch_profile(name, region):
    slug = "-".join(name.lower().split())
    url = URL.format(region=region, slug=urllib.parse.quote(slug))
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            page = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        sys.exit(f"Armory returned HTTP {error.code} for {url}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach the armory: {error.reason}")
    match = re.search(r"characterProfileInitialState\s*=\s*", page)
    if not match:
        sys.exit(f"No character data found at {url} (wrong name, or the page changed)")
    data, _ = json.JSONDecoder().raw_decode(page, match.end())
    return slug, data["character"]


def simplify_item(item):
    return {
        "name": item.get("name"),
        "id": item.get("id"),
        "quality": item.get("quality", {}).get("name"),
        "type": item.get("item_subclass", {}).get("name"),
        "armor": item.get("armor", {}).get("value"),
        "stats": {s["type"]["name"]: s["value"] for s in item.get("stats", [])},
        # Damage, effects, enchants and set bonuses are kept as the armory sends them.
        **{k: item[k] for k in ("weapon", "spells", "enchantments", "set") if k in item},
    }


def export(character):
    stats = {}
    for group in character.get("stats", {}).get("groups", []):
        stats[group["name"]] = {s["slug"]: s.get("value", {}) for s in group["stats"]}
    return {
        "name": f'{character.get("name", "")} {character.get("surname", "")}'.strip(),
        "level": character.get("level"),
        "race": character.get("race", {}).get("name"),
        "class": character.get("class", {}).get("name"),
        "faction": character.get("faction", {}).get("name"),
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
    for tree in data["talents"]:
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


WOWHEAD = "https://www.wowhead.com/forever"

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


def find_item_id(query):
    if query.isdigit():
        return int(query)
    url = f"{WOWHEAD}/search/suggestions-template?q={urllib.parse.quote_plus(query)}"
    items = [r for r in json.loads(get(url)).get("results", []) if r.get("type") == 3]
    exact = [r for r in items if r["name"].lower() == query.lower()]
    if len(exact) == 1:
        return exact[0]["id"]
    matches = "\n".join(f'  {r["id"]}  {r["name"]}' for r in exact or items)
    sys.exit(f"No single match for {query!r}. Try an item ID.\n{matches}")


def fetch_item(query):
    item_id = find_item_id(query)
    item = ET.fromstring(get(f"{WOWHEAD}/item={item_id}&xml")).find("item")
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
            stats[stat] = int(match[1])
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
    parser.add_argument("name", nargs="*", help="character name, e.g. Firstname Lastname (default: your saved one)")
    parser.add_argument("--set-default", action="store_true", help="make this your saved character")
    parser.add_argument("-i", "--item", action="append", default=[], help="item name or ID to compare with your gear (repeatable)")
    parser.add_argument("--region", default="us", choices=["us", "eu", "kr", "tw"])
    parser.add_argument("-o", "--output", help="output file (default: ~/Documents/gearscry/<region>-<name>.json)")
    args = parser.parse_args()

    saved = os.path.expanduser("~/.config/gearscry/default.json")
    name = " ".join(args.name)
    if not name:
        if not os.path.exists(saved):
            sys.exit("No saved character yet. Run once with a name.")
        with open(saved, encoding="utf-8") as file:
            default = json.load(file)
        name, args.region = default["name"], default["region"]
    slug, character = fetch_profile(name, args.region)
    # The first character looked up becomes the default.
    if args.set_default or not os.path.exists(saved):
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        with open(saved, "w", encoding="utf-8") as file:
            json.dump({"name": name, "region": args.region}, file)
    slug = re.sub(r"[^\w-]", "", slug)
    path = args.output or os.path.expanduser(f"~/Documents/gearscry/{args.region}-{slug}.json")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    previous = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as file:
            previous = json.load(file)
    data = export(character)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    summarize(data, previous)
    print(f"\nSaved {path}")
    for query in args.item:
        compare(fetch_item(query), data["gear"])


if __name__ == "__main__":
    main()
