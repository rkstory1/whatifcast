# The shot list

`shots.py` is Python. `beat(n)` picks the narrated line, then each `shot(cue, spec)` starts at: `None` the start of
the line, `'word'` when that word is spoken (`'word#2'` for the second time), or a fraction of the line.

## A world shot
`W(world, cam, *actors_and_props, **options)`
- world: `'village'` or `(set, light, variants)`; light: day, morning, golden, evening, night, frozen.
- cam: `'size target yaw elev'`. size: vast, wide, full, mid, close, xclose. target: an actor id, `x,y,z` or `-`.
- actor: `A(id, x, y, *states, **o)`; a state is `'pose/face'` or `(word, 'pose/face')` to change during the shot.
  Options: walk=(x0,y0), wt, rate, item, item_l, yaw, flip, rot, z, s, jump=(height,hz), wiggle, emote, shadow, alive.
- prop: `O(item, x, y, z, size, **o)`; options: to=(x,y,z), arc, wt, delay, orbit, float, spin, pop, string.
- shot options: move (push, pull, drift, pan, tiltup, punch, shake, still), frozen, label, big, big_y,
  counter=(caption, from, to, suffix), fx=[names or (name, at)], fg, fgy, angle=False to stop the automatic angle change.
- fx: flash, freeze, confetti, sparkle, speed, dust, dark, spot, fadein, fadeout, heartsrain.
- emote: ! ? heart zzz notes sweat anger.

Poses and faces: see POSES and FACES in `engine/puppet.py`.

## Insert cards
`K(card, **o)`: clock(from_, to, at, text, bg), timeline(title, marks, fill, color, stamp), note(head, lines),
counter(caption, from_, to, suffix, foot), title(sub, text, y), split(left, right, lcap, rcap), tv(sub, head, ticker),
chat(sub, msgs, every), photo(sub, caption, rot, circle), phone(sub, sends). `sub`, `left` and `right` are world shots.
