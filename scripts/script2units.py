"""script.md -> voice/units.json: one entry per voice generation.
A unit is a run of consecutive lines by one speaker inside one section (at most MAX characters), so the narrator is
generated in long, natural stretches and each character line on its own. Every script line is a "beat" with a number."""
import json, re, sys

MAX = 1400
beats, units, sec = [], [], 0
for ln in open('script.md', encoding='utf-8'):
    ln = ln.strip()
    if ln.startswith('## '):
        sec += 1
        continue
    m = re.match(r'^([A-Z]{3,5}):\s*(.+)$', ln)
    if not m or sec == 0:
        continue
    who, txt = m.group(1), m.group(2)
    assert '—' not in txt and '–' not in txt, f'no long dashes: {txt}'
    n = len(beats)
    beats.append({'n': n, 'sec': sec, 'who': who, 'text': txt, 'plain': re.sub(r'\s*\[[a-z ]+\]\s*', ' ', txt).strip()})
    u = units[-1] if units else None
    if u and u['who'] == who and u['sec'] == sec and len(u['prompt']) + len(txt) < MAX:
        u['beats'].append(n)
        u['prompt'] += ' ' + txt
    else:
        units.append({'id': '%02d' % len(units), 'who': who, 'sec': sec, 'beats': [n], 'prompt': txt})
json.dump({'beats': beats, 'units': units}, open('voice/units.json', 'w'), indent=1)
words = sum(len(b['plain'].split()) for b in beats)
chars = sum(len(u['prompt']) for u in units)
print(f'{len(beats)} beats, {len(units)} voice units, {words} words, {chars} characters')
print(f'credits: about {chars // 2} to {chars} (ask the connector for the real price with estimate_only)')
print(f'talk time: about {words / 160:.1f} minutes at 160 words a minute, plus pauses')
if '-v' in sys.argv:
    for u in units:
        print(u['id'], u['who'], len(u['prompt']), u['prompt'][:70])
