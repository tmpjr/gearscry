# gearscry

**Beta:** expect rough edges and changes.

Scry your World of Warcraft character's gear from the terminal.

gearscry reads a character's public page on the official armory and gives you
gear with item stats, character totals and talents, as a summary and as JSON.
It works as a [Claude Code](https://claude.com/claude-code) skill or as a plain script.

*Unofficial. Not affiliated with or endorsed by Blizzard Entertainment.*

## 🚀 Quick start

> **Ask Claude Code about your gear. No screenshots, no typing out stats.**

| You want to... | In Claude Code, type |
|---|---|
| Set up your Forever character (first time) | `/gearscry Firstname Lastname` |
| [Another game version](#which-character-and-version) | `/gearscry classic Name Realm` |
| Find what to upgrade | `/gearscry what should I replace first?` |
| Check an item before buying | `/gearscry is Mountainside Buckler an upgrade?` |
| Plan ahead | `/gearscry which dungeons have upgrades for me?` |

### Example session in Claude Code

*Illustrative: the wording of Claude's answer will vary.*

```text
> /gearscry is Mountainside Buckler an upgrade?

⏺ Bash(python3 ~/.claude/skills/gearscry/armory.py --item "Mountainside Buckler")
  ⎿  Swapping out Jouster's Crest (offhand):
       +561 Armor
       +5 Intellect
       +12 Spirit
       -9 Stamina
       -50 Bonus Armor

⏺ Yes, it's an upgrade. You gain a lot of armor and block (25 vs 17) and give
  up 9 Stamina. Spirit does little for a tank, so buy it for the armor.
```

Without Claude Code:

```sh
python3 armory.py "Firstname Lastname"                 # your gear, stats, talents
python3 armory.py --item "Mountainside Buckler"        # compare an item with yours
python3 armory.py --item 13082 --item 4070             # item IDs, several at once
```

Not installed yet? See [Install](#install-as-a-claude-code-skill).

## Which character and version?

| In Claude Code, type | You get |
|---|---|
| `/gearscry` | Your saved character |
| `/gearscry Firstname Lastname` | A Forever character |
| `/gearscry classic Name Realm` | A character from another version |
| `/gearscry forever Firstname Lastname` | A Forever character, whatever is saved |

From a shell, replace `/gearscry` with `python3 armory.py`.

The version word goes first. Every version except Forever also needs the realm:

| Game Version | Version word |
|---|---|
| World of Warcraft | `retail` |
| World of Warcraft Classic | `classic` |
| Burning Crusade Classic | `tbc` |
| Mists of Pandaria Classic | `mop` |
| World of Warcraft: Forever | `forever` |

### Your saved character

The first character you look up is saved. Looking up others does not change it.
To change it, add `--set-default`:

    /gearscry classic Name Realm --set-default

**A lookup without a version word uses your saved character's version.** If you
saved a Classic character, type `forever Firstname Lastname` for a Forever one.
Before anything is saved, it means Forever.

### Other ways to choose

- Paste an armory link, which sets version, region, realm and name:
  `/gearscry https://worldofwarcraft.blizzard.com/en-us/classic1x/us/armory/character/<realm>/<name>`
- Pick from a menu in a terminal: `python3 armory.py --setup`

## Requirements

Python 3.9+. No extra packages, API key or login.

## Install as a Claude Code skill

From the folder you cloned:

    mkdir -p ~/.claude/skills
    ln -s "$PWD" ~/.claude/skills/gearscry

Restart Claude Code if `/gearscry` isn't recognized.

## Use

In Claude Code:

    /gearscry <armory link or character name>

From a shell:

    python3 armory.py NAME_OR_LINK [--game VERSION] [--realm REALM] [--region us|eu|kr|tw] [-o file.json] [--item NAME_OR_ID]

Output is saved in `~/Documents/gearscry/`. Each run also lists
gear changes since the previous export.

## Limitations

- It reads data embedded in the armory web page, not a supported API, so a page
  change can break it. Check Blizzard's terms of use before relying on it.
- The armory can lag behind the game.
- Item data comes from Wowhead's public pages, which are unofficial and can change.
  Block, weapon damage, equip effects and random suffixes are not compared.
- Only the `us` region has been tested.
- Retail shows the spec name but not talent picks, and item comparisons use
  Wowhead's base item, not your item's level or upgrades.

## Development

- `main`: released versions only, each one tagged.
- `dev`: integration branch for the next release.
- `feature/<name>` (or `fix/<name>`): branch from `dev`, merge back by pull request.

To release, update [CHANGELOG.md](CHANGELOG.md), merge `dev` into `main`, and tag it `vX.Y.Z`.

## License

MIT. See [LICENSE](LICENSE).
