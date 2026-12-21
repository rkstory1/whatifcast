# Lessons from building the first 10 minute demo

- Render speed: Blender only renders background plates (about 1.5 to 3 s each at 2112x1188); the characters and
  camera moves are composited in Python, so the video itself renders far faster than real time on an M2 Pro.
- Do not use a plate per frame. One plate per shot plus 2D camera moves is enough for this style.
- Extreme close ups that cut the head at both edges look like mistakes. Keep the xclose frame at 0.72 m or more.
- Anything marked as foreground is painted over the characters. Check chairs and table edges on faces.
- Sitting and sleeping characters are lower than standing ones; the camera target must drop with them.
- A full screen darkening above 0.4 turns close ups muddy.
- Flat looking finals: luma contrast below 0.22. Keep an S curve in the grade (target near 0.235).
- Straight-on camera in every shot looks like a slideshow. Vary yaw and height from cut to cut.
- Back views need their own drawing: hair over the head, no face, no jacket front.
- Card option names must not be `sub`, `left` or `right` unless they hold a world shot.
- A cue that is not found, or a cut shorter than 0.2 s, is printed by `render.py info`. Fix every note.
- Spoken digits and names are often spelled differently by the transcriber; those "check:" lines are fine.
- Never regenerate a voice unit that is already in voice/orig. It costs credits again.
- Plate names must include a hash of the set, light and material code, or an old plate is silently reused after
  a fix (chairs stayed across faces this way).
- Close and extreme close shots get no foreground plate, so a table edge or chair back cannot cross the face.
- A camera shake that flips on every frame reads as flicker. Keep it near 4 shakes a second.
- Counting cards need the singular form at 1 ("1 day").
