# How the dashboard is made

Everything is drawn as round LED dots in plain SVG, with CSS animation and no scripts, because GitHub strips scripts from README images.

| File | What it does |
|---|---|
| `fetch.py` | Reads public numbers from the GitHub GraphQL API and writes `data.json` |
| `board.py` | Draws `opensource.svg` and writes the profile `README.md` |
| `stats.py` | Draws `stats.svg`: all-time contributions, commits and pull requests |
| `globe.py` | Draws `hero.svg`, the spinning Earth (run once; it has no live numbers) |
| `led.py` | The shared dot drawing and the 5x7 font |

The workflow in `.github/workflows/update.yml` runs `fetch.py` and `board.py` every morning and commits the result as `github-actions[bot]`, so the updates do not count as contributions.

The land shapes on the globe come from [Natural Earth](https://www.naturalearthdata.com/) (public domain).

Run it yourself:

```sh
GITHUB_TOKEN=... python scripts/fetch.py <login> data.json
python scripts/board.py data.json dashboard README.md
```
