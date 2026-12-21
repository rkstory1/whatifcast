---
name: whatifcast
description: Make long "What If ..." animated story videos (8 to 12 minutes, 16:9) from an idea to a finished 1080p MP4 with narration, music and sound, in the style of the big what-if story channels. Flat vector puppet characters with thick outlines and lively faces in soft 3D worlds rendered by Blender, a cut about every 1.7 seconds, inserts (clocks, counters, timelines, notes, TV news, phone, split screen), second person storytelling with character voices. Everything is built in code, with our own characters, world, story and music. Guides the user step by step with gates - topic and titles, script, cast, voice, look, render. Use it whenever the user asks for a what-if video, a "what if you ..." animated story, a long animated narrated story for YouTube, or a whatifcast video.
---

# whatifcast

You (Claude) run the pipeline; the user decides. At each gate show the result, ask one clear question and wait.
If the user says "do it all", merge the gates, but still say the voice cost before spending credits, unless they
already approved it. Talk in plain, friendly English.

`SKILL` is this folder. A project is one folder with `project.json`, `script.md`, `cast.py`, `shots.py` and
`voice/`. Python is `~/.whatifcast/venv/bin/python` (called `py` below). Run commands from the project folder.

## 0. Setup (first time)

`bash SKILL/scripts/setup.sh check`, say what is missing, ask, then `setup.sh install`. `setup.sh demo` proves it
works without spending anything. `setup.sh new short-name` starts a project.

Read `references/style.md` (what makes this style work, measured) and `references/lessons.md` before writing.

## 1. Topic and titles (gate)

Offer 3 topics as "What if ...?" questions, each with a one line hook, the escalation ladder (5 to 8 steps), the
cost and the payoff. Offer 3 titles and a thumbnail idea for the chosen one. Never reuse another channel's
story, characters or lines.

## 2. Script (gate)

`script.md`: `## N title` sections, one beat per line as `WHO: text`, `[tags]` as voice direction. Speakers are 3
to 5 capital letters. About 1,500 words for 10 minutes. Second person, present tense. A mystery and a question in
the first 30 s, a new escalation at least every 45 s, 2 or 3 character voices, one or two fourth wall jokes, a
cost in the last third, a warm payoff and one open door. No long dashes.
Check: `py SKILL/scripts/script2units.py -v` (writes `voice/units.json`, prints words and credits).

## 3. Cast (gate)

Edit `cast.py` (`P.make(...)`, see `engine/puppet.py`). Then `py SKILL/engine/castsheet.py .` and show
`sheets/turnaround.png`, `expressions.png` and `cast.png`. Characters must be original.

## 4. Voice (gate)

Pick one voice per speaker (a warm storyteller for NAR). Ask the price first. Generate each entry of
`voice/units.json` once with its `prompt` (ElevenLabs connector or API, model eleven_v4) and save it as
`voice/orig/<id>.mp3`. Never repeat a generation call to retry: check what already exists first. Then:

```
py SKILL/scripts/voice.py --prep                      # trim, level, pitch (project.json "voices")
py SKILL/scripts/transcribe.py voice/??.wav           # word times, local and free
py SKILL/scripts/voice.py                             # voice/voice.wav and timeline.json
```

Read the "check:" lines; they should only be spelling and number differences. Let the user hear the voice.

## 5. Look (gate)

Write `shots.py`: a shot list over the beats (see `references/shots.md`). Aim for a median shot of 1.5 to 1.7 s,
nothing over 5.5 s, cuts on spoken words, mixed sizes, an insert at least every 30 s. Then:

```
py SKILL/engine/render.py . info        # shot count, lengths, cue warnings
py SKILL/engine/render.py . stills      # one still per shot, contact sheets in sheets/
py SKILL/engine/render.py . test 60 80  # a 20 s moving test with voice, out/test.mp4
```

Read every contact sheet yourself and fix what is wrong before showing it: heads cut off, furniture over faces,
two characters on top of each other, props floating, dark muddy frames, too many shots of the same size in a row.
Compare with good frames: colour first, then motion, then detail.

## 6. Render (gate)

```
nohup caffeinate -dims py SKILL/engine/render.py . video > out/video.log 2>&1 &
py SKILL/engine/sound.py .              # music, effects, mix; writes out/final.mp4 when out/video.mp4 exists
```

Rendering is resumable: finished plates and segments are kept, so run the same command again after a stop.
Check the final file: watch sampled frames, `ffmpeg -i out/final.mp4 -af volumedetect -vn -f null -`, and look
for single frame flashes. Report the render time, seconds per frame, shot count, credits and what is still weak.

## What you can change

- New places: add a set function in `blender/sets.py` (helpers in `blender/lib.py`).
- New props: `engine/items.py`. New inserts and effects: `engine/cards.py`.
- New music moods: `MOODS` in `engine/sound.py`. All music is synthesized here, so nothing needs a licence.

The included sets (hospital, living room, kitchen, bedroom, school, music room, village, clock tower, meadow)
were built for the demo story. A new story usually needs one or two new sets.

## Rules

Our own characters, world, story and music. Free licence fonts only. No paid kits, video models or downloaded
game assets. Nothing on screen about AI. Do not upload or publish anything; the user does that.
