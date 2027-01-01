---
name: gearscry
description: Fetch a WoW Forever character's gear, stats and talents from the official Blizzard armory. Use when the user asks about their character's gear, upgrades, stats or talents, compares an item, or types /gearscry with a character name.
argument-hint: "<character name> [--region us|eu|kr|tw]"
---

# gearscry: WoW Forever armory

Run the script with the name in quotes (first name and surname):

    python3 ~/.claude/skills/gearscry/armory.py "<name>" [--region us]

Arguments given: $ARGUMENTS

If no name was given, use the one from earlier in the conversation, or ask.

It prints a summary and saves full JSON to `~/Documents/gearscry/<region>-<name>.json`.
Read the JSON only if the summary lacks something (weapon damage, item effects, enchants).

When giving advice:
- Compare against the equipped item's real stats, including what would be lost.
- The armory can lag behind the game; mention the "last updated" time if gear looks stale.
- WoW Forever differs from Classic. Check item and quest facts on a current source, and say what is unverified.
