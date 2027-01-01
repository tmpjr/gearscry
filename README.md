# gearscry

Scry your WoW Forever character's gear from the terminal.

gearscry reads a character's public page on the official armory and gives you
gear with item stats, character totals and talents, as a summary and as JSON.
It works as a [Claude Code](https://claude.com/claude-code) skill or as a plain script.

*Unofficial. Not affiliated with or endorsed by Blizzard Entertainment.*

## Requirements

Python 3.8+. No extra packages, API key or login.

## Install as a Claude Code skill

From the folder you cloned:

    mkdir -p ~/.claude/skills
    ln -s "$PWD" ~/.claude/skills/gearscry

Restart Claude Code if `/gearscry` isn't recognized.

## Use

In Claude Code:

    /gearscry Firstname Lastname

From a shell:

    python3 armory.py "Firstname Lastname" [--region us|eu|kr|tw] [-o file.json]

Output is saved to `~/Documents/gearscry/<region>-<name>.json`. Each run also lists
gear changes since the previous export.

## Limitations

- It reads data embedded in the armory web page, not a supported API, so a page
  change can break it. Check Blizzard's terms of use before relying on it.
- The armory can lag behind the game.
- Only the `us` region has been tested.

## License

MIT. See [LICENSE](LICENSE).
