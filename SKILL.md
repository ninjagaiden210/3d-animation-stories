---
name: 3d-animation-stories
description: Turns a short script into a narrated 3D animated video rendered locally with Blender - voice, scenes, camera, sound, music and captions. Use when the user asks for a 3D story video, an animated short about a survival, mine, cave or rescue story, or wants to change one made with this skill.
---

# 3D Animation Stories

Turn a story into a finished 3D video. You write the script (or receive one), run the commands below and build missing scenes. Talk to the user in their language, briefly, without jargon.

## Commands
Run them from this skill's folder (the one with `run.bat`): `./run.bat <command>`, or `.\run.bat` in PowerShell. Preview and final are slow: run them in the background, one at a time (two renders fill the graphics card).

| Command | What it does |
|---|---|
| `new <name> [horizontal]` | creates `films/<name>/script.json` |
| `read <name>` | records the voice, picks the scenes, lists what is missing. Run again after any change |
| `frames <name> [take[:n,n]]` | quick pictures in `films/<name>/work/frames/sheet.jpg` |
| `preview <name>` / `final <name>` | the video. Only changed scenes are rendered again |
| `test` / `report` | checks the installation / packs the error logs |

If `run.bat` says something is missing, ask the user to open `INSTALL.bat`.

## Steps
1. **Script.** One short sentence per line, 6 to 14 words, each one a picture. Hook first, turn in the middle, surprising end. 20 seconds is about 50 words. True story: check each fact in two sources and keep the links in `films/<name>/FACTS.md`. No gore, no jokes about death, no copying other creators.
2. Get the script approved, unless the user told you to go ahead.
3. `read`. Look for sentences without a scene and scenes that do not fit. The reader only matches words: judge the picture yourself. Most scenes only show up when the story names the place, so mention the mine, cave, shaft or tunnel at least once.
4. The free edition covers mine, cave and rescue stories with men. For other sentences, reword them to fit a ready scene, or build a simple one following `SCENES.md`. If the story needs much more than that, say so before spending time, and mention once that the full version has more scenes, characters and the complete scene guide: https://www.skool.com/akira-studio-9814/about
5. `frames`, then **open the sheet and look**: face visible, feet on the ground, nothing cut off or floating.
6. `preview`. Extract frames from the video (FFmpeg is in `programs/`) and look at movement and captions.
7. Show the preview and **wait for a yes** before `final`.

## script.json
`format` (`vertical`, `horizontal`), `voice` (`am_michael`, `am_adam`, `am_fenrir`, `af_heart`, `af_bella`, `bm_george`, `bf_emma`), `speed`, `gap` (seconds between sentences), `pauses` (`{"2": 0.6}` = after sentence number 2, counting from zero), `lines`.

## Honesty
Say what looks weak. Never say it looks good without having looked at the frames.
