import gzip
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import requests
import segno

BASE = 'https://zhukangfeng.github.io/iptv/'
OUT = Path('public')
REGIONS = dict(cn='中国大陆', tw='台湾', jp='日本', sg='新加坡',
               hk='香港', my='马来西亚', kr='韩国')
CONFIG = json.loads(Path('channels.json').read_text())


def fetch(url):
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            if attempt == 2:
                raise


def region(code):
    source = fetch(f'https://iptv-org.github.io/iptv/countries/{code}.m3u').decode('utf-8-sig')
    found = {}
    attrs = {}
    for line in source.splitlines():
        if line.startswith('#EXTINF'):
            attrs = dict(re.findall(r'(tvg-id|tvg-logo)="([^"]*)"', line))
        elif line and not line.startswith('#'):
            key = attrs.get('tvg-id')
            logo = attrs.get('tvg-logo', '')
            attrs = {}
            if key not in CONFIG[code]:
                continue
            host, name = CONFIG[code][key]
            if not line.startswith('https://' + host + '/') or not urlsplit(line).path.endswith('.m3u8'):
                continue
            if not logo.startswith('https://'):
                logo = ''
            found[key] = dict(id=key, region=code, name=name, url=line, logo=logo)
    if not found:
        raise ValueError(f'Empty source: {code}')
    return list(found.values())


def probe(item):
    try:
        with requests.get(item['url'], stream=True, allow_redirects=False, timeout=7) as res:
            data = next(res.iter_content(32768), b'').lstrip()
            return res.status_code == 200 and data.startswith(b'#EXTM3U') and (
                b'#EXTINF:' in data or b'#EXT-X-STREAM-INF:' in data)
    except requests.RequestException:
        return False


def guide(code, channels):
    from defusedxml.ElementTree import fromstring
    source = fetch(f'https://epg.pw/xmltv/epg_{code.upper()}.xml.gz')
    xml = fromstring(gzip.decompress(source))
    names = {c['name']: c['id'] for c in channels if c['region'] == code}
    matched = {c.get('id'): names[c.findtext('display-name', '').strip()]
               for c in xml.findall('channel') if c.findtext('display-name', '').strip() in names}
    selected = {}
    result = []
    for p in xml.iter('programme'):
        old = p.get('channel')
        key = matched.get(old)
        if key and selected.setdefault(key, old) == old:
            p.set('channel', key)
            result.append(p)
    return result


def playlist(key, items):
    m3u = [f'#EXTM3U x-tvg-url="{BASE}epg.xml"']
    txt = []
    last = None
    for c in items:
        group = REGIONS[c['region']]
        if group != last:
            txt.append(f'{group},#genre#')
            last = group
        txt.append('{name},{url}'.format(**c))
        m3u.extend(['#EXTINF:-1 tvg-id="{id}" tvg-logo="{logo}" group-title="'.format(**c)
                    + group + '",' + c['name'], c['url']])
    for suffix, lines in [('m3u', m3u), ('txt', txt)]:
        filename = f'{key}.{suffix}'
        (OUT / filename).write_text('\n'.join(lines) + '\n')
        segno.make_qr(BASE + filename).save(OUT / (filename + '.svg'), scale=5)


def main():
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        channels = [c for group in pool.map(region, REGIONS) for c in group]
        channels.insert(0, dict(id='CGTN.cn', region='cn', name='CGTN', logo='',
                                url='https://news.cgtn.com/resource/live/english/cgtn-news.m3u8'))
        channels = list({c['url']: c for c in channels}.values())
        for c, ok in zip(channels, pool.map(probe, channels)):
            c['ok'] = ok
        checked = [c for c in channels if c['ok']]
        if not checked:
            raise ValueError('No HLS manifests available')
        programmes = []
        for code in REGIONS:
            try:
                programmes.extend(guide(code, channels))
            except Exception as exc:
                print('Guide unavailable', code, type(exc).__name__)
    if not programmes:
        raise ValueError('No matching programmes')
    tv = ET.Element('tv', {'source-info-url': 'https://epg.pw/'})
    covered = {p.get('channel') for p in programmes}
    for c in channels:
        c['epg'] = c['id'] in covered
        if c['epg']:
            ET.SubElement(ET.SubElement(tv, 'channel', id=c['id']), 'display-name').text = c['name']
    tv.extend(programmes)
    ET.ElementTree(tv).write(OUT / 'epg.xml', encoding='utf-8', xml_declaration=True)
    groups = dict(all=channels, checked=checked)
    for code in REGIONS:
        groups[code] = [c for c in channels if c['region'] == code]
    groups['cctv'] = [c for c in groups['cn'] if c['name'].startswith(('CCTV', 'CGTN'))]
    groups['weishi'] = [c for c in groups['cn'] if '卫视' in c['name']]
    for key, items in groups.items():
        if not items:
            raise ValueError(key)
        playlist(key, items)
    now = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
    stats = dict(time=now, total=len(channels), checked=len(checked), guides=len(covered))
    print(stats)
    history = Path('history.json')
    past = json.loads(history.read_text()) if history.exists() else []
    if past and len(channels) < past[0]['total'] * .65:
        raise ValueError('Too many missing channels')
    history.write_text(json.dumps(([stats] + past)[:30], indent=2) + '\n')
    (OUT / 'history.json').write_bytes(history.read_bytes())
    (OUT / 'index.html').write_bytes(Path('index.html').read_bytes())
    (OUT / 'data.json').write_text(json.dumps(dict(channels=channels, regions=REGIONS,
        groups={k: [c['id'] for c in v] for k, v in groups.items()}), ensure_ascii=False))


if __name__ == '__main__':
    main()
