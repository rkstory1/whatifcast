# The shot list

`shots.py` is Python. `beat(n)` picks the narrated line, then each `shot(cue, spec)` starts at: `None` the start of
the line, `'word'` when that word is spoken (`'word#2'` for the second time), or a fraction of the line.

## A world shot
`W(world, cam, *actors_and_props, **options)`
- world: `'village'` or `(set, light, variants)`; light: day, morning, golden, evening, night, frozen.
- frame height at the subject: vast 9 m, wide 4.6 m, full 2.6 m, mid 1.6 m, close 1.1 m, xclose 0.72 m.
  Standing heights: baby 0.72, little 1.05, child 1.32, teen 1.55, old 1.66, adult 1.75, big 1.82 (`HEIGHT` in
  `engine/show.py`).
  A mid shot holds a child and crops an adult at the knees; aim a two shot of adult and child at `full`.
  The camera looks at a point about the chest or face of the target (lower when sitting or asleep), and is raised
  by itself if the head would leave the frame; `up=0.2` moves that point by hand.
- cam: `'size target yaw elev'`. size: vast, wide, full, mid, close, xclose. target: an actor id, `x,y,z` or `-`.
- actor: `A(id, x, y, *states, **o)`; a state is `'pose/face'` or `(word, 'pose/face')` to change during the shot.
  Options: walk=(x0,y0), wt, rate, item, item_l, turn (-1 left profile .. 1 right profile), yaw, flip, rot, z,
  rise=(z0,z1) (moves up or down during the shot, `wt` sets how long), float=True (a faint floor shadow under a
  character held at height `z`), s, jump=(height,hz), wiggle, emote, shadow, alive, calm (no small gestures),
  crawl=True, gag='fall' or gag=[('startle', 'word'), ...].
  Gags: fall, trip, bonk, spin, bounce, shiver, startle, tiptoe. Walking (`walk`) draws a side view stride with
  swinging arms; rate 3 or more runs. `crawl=True` is hands and knees, seen from the side.
- people: `crowd(6, x0, x1, y)` adds background people (returns a list: `W(world, cam, A(...), *crowd(...))`).
- prop: `O(item, x, y, z, size, **o)`; options: to=(x,y,z), arc, wt, delay, orbit, float, spin, pop, string.
- shot options: move (push, pull, drift, pan, tiltup, punch, shake, still), frozen, label, big, big_y,
  counter=(caption, from, to, suffix), fx=[names or (name, at)], fg, fgy, up.
- the director (on by default): off centre framing on the thirds, turned heads and bodies (sometimes full
  profile), camera height from low to high, over the shoulder in some two shots, a foreground plant, branch or
  curtain, people, birds, a ball or a cat passing in the street, and a crowd behind street scenes.
  Switch parts off per shot: `direct=False` (all), `ots=False`, `dress=False`, `passer=False`, `crowd=0`; or set
  your own: `dress=('plant', -1)`, `passer=('cat', 0.2, 1.2, 1)`.
- fx: flash, freeze, confetti, sparkle, speed, dust, dark, spot, fadein, fadeout, heartsrain.
- emote: ! ? heart zzz notes sweat anger.

Own places, props and cards: `sets.py`, `items.py`, `cards.py` in the project folder (see SKILL.md).

Poses and faces: see POSES and FACES in `engine/puppet.py`.

## Acting
Every living character blinks, breathes and does a small gesture about once a second on top of the pose (nod,
tilt, glance, eyebrows, hand lift, weight shift). Big actions are yours: change the state on a word, add a `gag`,
a `walk`, a prop.

## Insert cards
Text positions: clock `text` sits under the face (`text_y`, default 980); timeline `stamp` sits low in the middle
(`stamp_x`, `stamp_y`); title `text` sits low (`y`, default 900); `big` words over a world shot sit at the bottom
(`big_y`, default 985).

`K(card, **o)`: clock(from_, to, at, text, bg), timeline(title, marks, fill, color, stamp), note(head, lines),
counter(caption, from_, to, suffix, foot), title(sub, text, y), split(left, right, lcap, rcap), tv(sub, head, ticker),
chat(sub, msgs, every), photo(sub, caption, rot, circle), phone(sub, sends). `sub`, `left` and `right` are world shots.
