# 3D Animation Stories

**Write a script. Get a narrated 3D short film, rendered on your own PC.**

![Demo](docs/demo.gif)

A [Claude Code](https://claude.com/claude-code) skill that turns a few lines of text into a finished video: voice, 3D scenes, camera moves, sound effects, music and captions. No API keys, no credits, no cloud rendering. Everything runs locally with Blender.

![Scenes](docs/scenes.jpg)

## How it works

1. You (or Claude) write short sentences.
2. The engine records the voice and finds the exact time of every word.
3. It reads the story and picks a 3D scene for each sentence. The action lands on the word.
4. It renders a quick preview. You approve it, then render the final in 1080p.

If a sentence has no scene yet, it tells you which one, so Claude can build it.

## Install (Windows 10 or 11)

You need a graphics card (NVIDIA, AMD or a recent Intel), about 5 GB free, and Claude Code.

1. Download this repository (**Code > Download ZIP**) and extract it to `C:\Stories3D`. Use a folder without accents, outside OneDrive.
2. Open `INSTALL.bat` and wait for `INSTALLED`. It downloads about 1.1 GB once (Blender, FFmpeg, Python and the voice) from their official sites, checks every file, and keeps it all inside the folder. No administrator rights.
3. Open that folder in Claude Code and ask:

> Make a 15-second vertical video about a miner trapped by a flood who is saved by divers.

To use it from any project, extract it to `%USERPROFILE%\.claude\skills\3d-animation-stories` instead, then open `INSTALL.bat` there. If your Windows user name has accents, stay with `C:\Stories3D`.

To remove it, delete the folder.

## What's inside

- 4 ready scenes that tell a complete rescue story: the flooded mine cut in half, one person trapped in an air pocket, a brass-helmet diver coming out of the water, and the tunnel exit
- 2 characters: the survivor and the rescuer
- Vertical (9:16) and horizontal (16:9)
- An example scene you can copy to make your own

These scenes suit mine, cave and rescue stories. For anything else, new scenes have to be built.

## Want to tell other stories?

This is the free edition. The full version is for making your own stories, not only mine rescues:

- **The complete scene guide**, which teaches Claude to build new scenes: poses, hands, light, camera and common mistakes
- **Women and children**, with outfit changes
- **10 more scenes**: a paraglider pulled into a storm, rescuers arriving, days passing, a tag board and more

**[Get the full version in the AI Creator Club community](https://www.skool.com/akira-studio-9814/about)**

![Full version](docs/full.jpg)

## Something went wrong?

Open `HELP.bat`. It creates `REPORT.zip` with the error logs, with your user name and folders removed. Nothing is sent automatically. Attach it to an issue.

## Good to know

- Tested on one Windows 11 PC with a GTX 1660 (6 GB). A 20-second preview takes about 10 minutes there. Other cards should work but are untested.

## License

GPL-3.0-or-later, see [LICENSE](LICENSE). Characters, font and sounds keep their own licenses, see [THIRD-PARTY.md](THIRD-PARTY.md). The videos you make are yours.
