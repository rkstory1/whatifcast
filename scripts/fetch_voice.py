"""fetch_voice.py urls.json : save connector audio into voice/orig/.

urls.json is {"01": "https://...", "02": "https://..."}: unit id (voice/units.json) -> the download_url that
creative_get_flow_run_status returned for that unit's run. Run it from the project folder. Files that are already
there are kept, so it is safe to run again after adding more units (download links expire after a while: ask the
status call for fresh ones, that costs nothing)."""
import json, os, sys, urllib.request

if __name__ == '__main__':
    urls = json.load(open(sys.argv[1]))
    os.makedirs('voice/orig', exist_ok=True)
    bad = 0
    for unit, url in urls.items():
        out = f'voice/orig/{unit}.mp3'
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            continue
        if not url.startswith('https://'):
            print(unit, 'skipped: not an https link'); bad += 1
            continue
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            if len(data) <= 1000:
                raise OSError('file is too small to be audio')
            with open(out, 'wb') as f:
                f.write(data)
            print(unit, len(data), 'bytes')
        except OSError as e:
            print(unit, 'failed:', e); bad += 1
    want = [u['id'] for u in json.load(open('voice/units.json'))['units']]
    missing = [u for u in want if not os.path.exists(f'voice/orig/{u}.mp3')]
    print(f'{len(want) - len(missing)}/{len(want)} units present' + (f', missing: {missing}' if missing else ''))
    sys.exit(1 if bad else 0)
