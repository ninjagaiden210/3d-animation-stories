# Making a simple scene

A scene is a folder in `style/my_scenes/` with two files. Start by copying `style/example` (a man in a field looks up and flinches) and change it.

- `scene.json` says **when** the scene appears, with its camera and sounds.
- `scene.py` has `build(X, ...)` and says **what** it shows.

Then run `read`, `frames`, look at the sheet, fix, repeat. The folders in `style/scenes/` are the finished scenes: read the closest one. Do not change them; a copy in `style/my_scenes/` with the same name replaces the original.

## scene.json

| Key | Meaning |
|---|---|
| `shows_text` | what the scene shows, in one sentence |
| `shows` | who appears, for example `man` |
| `options` | words that switch options such as the sky |
| `moments` | the things the scene can show |
| `strong` / `support` / `no` | words that call the scene / help / forbid it. `flood*` matches flooded |
| `minimum` | shortest time on screen, in seconds |
| `cues` | the word where something happens. It must be in the same sentence that called the scene; `fallback` is the time to use when the word is not there |
| `data` | what is passed to `build` |
| `camera` | `vertical` and `horizontal` keys: time `t` (`start`, `end`, `start+50%`), `pos`, `aim`, `lens` |
| `sound` | `[when, name, {"g": volume, "until": "end"}]`. The names are the functions in `engine/sound.py` and `style/sound.py` |
| `mood` | music: `danger`, `waiting`, `fear`, `relief`, `road` |

## scene.py
Meters, `z` up, ground at 0. The camera sits on the `-y` side. `X['t']` is the time of every frame as a numpy array, and everything that moves is an array of the same length. `X['sec']('name')` gives the second of a cue.
