---
name: whatifcast
description: Make long "What If ..." animated story videos (8 to 12 minutes, 16:9) from an idea to a finished 1080p MP4 with narration, music and sound, in the style of the big what-if story channels. Flat vector puppet characters with thick outlines and lively faces in soft 3D worlds rendered by Blender, a cut about every 1.7 seconds, inserts (clocks, counters, timelines, notes, TV news, phone, split screen), second person storytelling with character voices. Everything is built in code, with our own characters, world, story and music. Guides the user step by step with gates - topic and titles, script, cast, voice, look, render. Use it whenever the user asks for a what-if video, a "what if you ..." animated story, a long animated narrated story for YouTube, or a whatifcast video.
---

# whatifcast

You (Claude) run the pipeline; the user decides. At each gate show the result, ask one clear question and wait.
If the user says "do it all", merge the gates, but still say the voice cost before spending credits, unless they
already approved it. Talk in plain, friendly English.

`SKILL` is this folder. A project is one folder with `project.json`, `script.md`, `cast.py`, `shots.py` and
`voice/`. New projects go in `$WHATIFCAST_HOME` (default `~/whatifcast-videos`). Python is `~/.whatifcast/venv/bin/python` (called `py` below). Run commands from the project folder.

## 0. Setup (first time)

`bash SKILL/scripts/setup.sh check`, say what is missing, ask, then `setup.sh install`. `setup.sh demo` proves it
works without spending anything: it renders the first 30 shots in about 2 minutes (`setup.sh demo all` renders
every shot, about 12 minutes; say so before starting it). `setup.sh new short-name` starts a project.

Read `references/style.md` (what makes this style work, measured) and `references/lessons.md` before writing.

## 1. Topic and titles (gate)

Offer 3 topics as "What if ...?" questions, each with a one line hook, the escalation ladder (5 to 8 steps), the
cost and the payoff. Ask how long (10 minutes is the standard, see "Short videos" below). Offer 3 titles and a thumbnail idea for the chosen one. Never reuse another channel's
story, characters or lines.

## 2. Script (gate)

`script.md`: `## N title` sections, one beat per line as `WHO: text`, `[tags]` as voice direction. Speakers are 3
to 5 capital letters. A speaker's mouth moves on the cast ids named like them (`KID` -> `kid`, `kid_pj`); if the
character has another id, say so in `project.json`: `"speakers": {"KID": ["you", "you_pj"]}`. About 1,500 words for 10 minutes. Second person, present tense. A mystery and a question in
the first 30 s, a new escalation at least every 45 s, 2 or 3 character voices, one or two fourth wall jokes, a
cost in the last third, a warm payoff and one open door. No long dashes.
Check: `py SKILL/scripts/script2units.py -v` (writes `voice/units.json`, prints words and credits).

## 3. Cast (gate)

Edit `cast.py` (`P.make(...)`, see `engine/puppet.py`; `hero=True` marks who can still move when time is frozen;
ids starting with `you` are heroes already). Then `py SKILL/engine/castsheet.py .` and show
`sheets/turnaround.png`, `expressions.png` and `cast.png`. Characters must be original.

## 4. Voice (gate)

Pick one voice per speaker (a warm storyteller for NAR) with `creative_list_voices`, and store the ids in
`project.json` `"voice_ids"`. Price first, once: call `creative_generate_speech` with `estimate_only` on the whole
script joined together, `generations_count: 1`, and tell the user that number.

Then one flow (`creative_create_flow`), and for each entry of `voice/units.json` one call:
`creative_generate_speech` with its `prompt`, the speaker's `voice_id`, model `eleven_v4`, that `flow_id` and
**`generations_count: 1`** (the default of 2 takes costs double). Never repeat a generation call to retry: it
charges again. The call returns at once, so keep a note of unit id -> run.

Get the files to disk (the connector gives links, not files):
1. `creative_get_flow_run_status` for each run (free); when it has finished, take its `download_url`.
2. Write `urls.json` in the project: `{"01": "https://...", "02": "https://..."}` (unit id -> link).
3. `py SKILL/scripts/fetch_voice.py urls.json` saves `voice/orig/<id>.mp3` and lists any unit still missing.

With the API instead of the connector, save each reply as `voice/orig/<id>.mp3` yourself. Then:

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
py SKILL/engine/render.py . stills --shots 40-63,120   # only these: sheets/picked-NN.jpg
py SKILL/engine/render.py . test 60 80  # a 20 s moving test with voice, out/test.mp4
```

The director stages the world shots by itself (off centre, turned heads, profile and over the shoulder views,
high and low angles, foreground pieces, people passing, a street crowd). You still direct the acting: give poses
that change with the words, `walk`, `gag` and props. See `references/shots.md`.

Read every contact sheet yourself and fix what is wrong before showing it: heads cut off, furniture over faces,
two characters on top of each other, props floating, dark muddy frames, too many shots of the same size in a row,
a foreground piece or an over the shoulder back that hides something the line is about.
Compare with good frames: colour first, then motion, then detail.

## 6. Render (gate)

```
nohup caffeinate -dims sh -c 'PY SKILL/engine/render.py . video && PY SKILL/engine/sound.py .' > out/video.log 2>&1 &
```

(`PY` is `~/.whatifcast/venv/bin/python`.) Keep the two commands chained: `sound.py` makes the music, effects and
mix, then joins them to `out/video.mp4`. Run too early, it stops with "video.mp4 is not there yet" and there is no
`out/final.mp4`.

Rendering is resumable: finished plates and segments are kept, so run the same command again after a stop.
Check the final file: watch sampled frames, `ffmpeg -i out/final.mp4 -af volumedetect -vn -f null -`, and look
for single frame flashes. Report the render time, seconds per frame, shot count, credits and what is still weak.

## What you can change (in the project, not in the skill)

- `sets.py` in the project: `SETS = {'harbour': harbour}`, built with `from lib import *`, the same shape as the
  functions in `SKILL/blender/sets.py`. Only your own places re-render when you edit it.
- `items.py` in the project: `ITEMS = {'anchor': fn}` with `fn(canvas, side)` drawn like `SKILL/engine/items.py`.
- `cards.py` in the project: `CARDS = {'map': fn}` with `fn(renderer, canvas, spec, shot, t, frame)` like
  `SKILL/engine/cards.py`.
- New music moods: `MOODS` in `engine/sound.py`. All music is synthesized here, so nothing needs a licence.

## Short videos (under 8 minutes)

| length | words | sections | shots | shape |
|---|---|---|---|---|
| 90 s | about 220 | 5 | about 60 | hook 10 s, question, 3 steps about 18 s each, payoff 15 s |
| 3 min | about 450 | 6 | about 110 | hook 20 s, 3 to 4 steps, one cost, payoff 25 s |
| 5 min | about 750 | 7 | about 180 | hook 25 s, 5 steps, cost at 3:30, payoff 40 s |

Keep the cut rhythm. A new escalation every 15 to 20 s (45 s in a long one). Music in `project.json`
`"music": {"moods": {...}}`: one mood per section, mystery for the hook, playful or wonder while the power grows,
tension for the cost, warm for the payoff (see `MOODS` in `engine/sound.py`).

The included sets (hospital, living room, kitchen, bedroom, school, music room, village, clock tower, meadow)
were built for the demo story. A new story usually needs one or two new sets.

## Rules

Our own characters, world, story and music. Free licence fonts only. No paid kits, video models or downloaded
game assets. Nothing on screen about AI. Do not upload or publish anything; the user does that.
