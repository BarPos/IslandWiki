# The wiki of *Island? I Hardly Know Her*

Pages are written in `content/`, and `docs/` is what they become. GitHub Pages serves `docs/` as it is.

## Putting it online
1. Make an empty repository on GitHub, for example `IslandWiki` (public, or private with a plan that has Pages).
2. In this folder:

   ```bash
   git add -A
   ```

   ```bash
   git commit -m "The wiki"
   ```

   ```bash
   git remote add origin https://github.com/YOUR-NAME/IslandWiki.git
   ```

   ```bash
   git push -u origin main
   ```
3. On GitHub: **Settings → Pages → Build and deployment**. Source: **Deploy from a branch**. Branch: **main**, folder: **/docs**. Save.
4. After a minute it is at `https://YOUR-NAME.github.io/IslandWiki/`.

The whole repository is then public, and not only `docs/`: `tools/export` names parts of the game's program, and `data/game.json` has all of its tables. To publish the pages alone, put only `docs/` (and this file, if you like) into the repository you push.

All links are relative, so any repository name and any custom domain will do. `docs/.nojekyll` is there on purpose. Do not use Git LFS here: Pages would serve the pointers instead of the pictures.

## Changing it
Needs only Python 3.

```bash
python3 tools/build.py
```

It fails when a link leads nowhere (capitals count, as they do on GitHub), a picture is missing, an article has no category or nothing leads to it, or a page talks about how the game is made instead of about the game. Then commit `content/` and `docs/` together.

To look at it here:

```bash
python3 -m http.server 8000 --directory docs
```

## How a page is written
One file in `content/`, its first line is `# Title`. What is in it looks like what people know from other wikis:

| Write | For |
|---|---|
| `'''bold'''`, `''italic''` | |
| `[[Fishing]]`, `[[Fishing\|to fish]]`, `[[Bank#Savings]]` | a link |
| `{{i\|Coconut}}`, `{{i\|Coconut\|coconuts}}` | a thing with its picture |
| `{{key\|E}}` | a key |
| `== Heading ==`, `=== Smaller ===` | |
| `* point`, `# step` | lists |
| `{\|` … `! Head !! Head` … `\| cell \|\| cell` … `\|}` | a table |
| `{{infobox` … `\| picture = name` … `\| What = value` … `}}` | the box at the right |
| `{{picture\|name\|caption}}`, `{{gallery\|name=caption\|…}}` | pictures from `data/scenes` and `data/models` |
| `{{main\|Article}}`, `{{note\|text}}`, `{{spoiler}}` | notes |
| `{{nav\|Food}}` | a box from `content/navboxes.txt` at the end |
| `[[Category:Food]]` | |

A page about a thing has `{{item}}` (its box), `{{obtaining}}` and `{{usage}}`: shops, recipes, places, chances and prices come out of `data/game.json`. `{{auto|…}}` are tables made of it (`items`, `foods`, `boats`, `clothes`, `pieces`, `loot Wreck`…). Guides are called `Tutorial:…`. Other names for an article are in `content/redirects.txt`.

## When the game changes
With the game's repository beside this folder, and built:

```bash
dotnet run --project tools/export -c Release -- data/game.json data/items
```

```bash
tools/pictures.sh
```

```bash
python3 tools/build.py
```

The first reads the game's own tables and takes a picture of every thing, the second of islands and people. What the articles say in words has to be changed by hand.
