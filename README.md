# whatifcast

A Claude skill that makes long "What If ..." animated story videos (8 to 12 minutes, 1080p): flat vector puppet
characters in soft 3D worlds, fast cuts on the narrator's words, inserts, character voices, original music and
sound. Everything is built in code on your computer. Characters are drawn with Skia and placed over backgrounds
rendered in Blender with the same camera.

Install: clone into `~/.claude/skills/whatifcast`, then ask Claude for a what-if video, or run
`bash scripts/setup.sh check`, `setup.sh install`, `setup.sh demo`.

Needs: macOS or Linux, Blender 4.2 or newer, ffmpeg, Python 3.10 to 3.13. Narration uses your own ElevenLabs
account. Font: Poppins (SIL Open Font License).

The example in `examples/extra-hour` is a complete 10 minute story with its voices.
Projects go in `$WHATIFCAST_HOME` (default `~/whatifcast-videos`).

Licence: MIT.
