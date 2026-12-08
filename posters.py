import json, os, urllib.request, concurrent.futures as cf

SB = 'https://attrwemvabdnktlafkox.supabase.co/rest/v1/works'
K = 'sb_publishable_t3oEiqZP8d6CTzZeDla6rQ_l9vm7l0O'
H = {'apikey': K, 'Authorization': 'Bearer ' + K}


def rows():
    out, off = [], 0
    while True:
        u = SB + '?select=id,poster&order=id&limit=1000&offset=%d' % off
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))
        out += r
        if len(r) < 1000:
            return out
        off += 1000


def kind(b):
    if b[:2] == b'\xff\xd8':
        return '.jpg'
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return '.png'
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        return '.webp'
    if b[:3] == b'GIF':
        return '.gif'
    return ''


UA = {'User-Agent': 'Mozilla/5.0'}


def dl(row):
    wid = str(row['id'])
    src = (row.get('poster') or '').strip()
    if not src.startswith('http'):
        return (wid, 'skip', '')
    for name in (wid + '.jpg', wid + '.png', wid + '.webp', wid + '.gif'):
        p = 'posters/' + name
        if os.path.exists(p) and os.path.getsize(p) > 1000:
            return (wid, 'exists', name)
    for _ in range(4):
        try:
            d = urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=60).read()
            ext = kind(d)
            if ext and len(d) > 1000:
                name = wid + ext
                open('posters/' + name, 'wb').write(d)
                return (wid, 'ok', name)
        except Exception:
            pass
    return (wid, 'fail', '')


def main():
    os.makedirs('posters', exist_ok=True)
    rs = rows()
    res = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for x in ex.map(dl, rs):
            res.append(x)
    json.dump({w: {'s': s, 'f': f} for w, s, f in res}, open('posters/manifest.json', 'w'), indent=0)
    ok = sum(1 for _, s, _ in res if s in ('ok', 'exists'))
    bad = [w for w, s, _ in res if s == 'fail']
    print('total', len(res), 'ok', ok, 'fail', len(bad))
    print('failed', bad)


if __name__ == '__main__':
    main()
