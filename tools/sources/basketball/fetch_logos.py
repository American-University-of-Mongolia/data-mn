"""Download the team logos referenced by a verified season schedule archive."""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import time
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
BASE = 'https://mongolia.basketball'


class TeamImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.team = None
        self.images = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            path = urlsplit(attrs.get('href', '')).path
            self.team = path.split('/teams/', 1)[1] if '/teams/' in path else None
        if tag == 'img' and self.team and attrs.get('src'):
            self.images[self.team] = urljoin(BASE, attrs['src'])

    def handle_endtag(self, tag):
        if tag == 'a':
            self.team = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--season', required=True)
    args = parser.parse_args()
    data = json.loads((ROOT/'data.mn/public/sports/basketball.json').read_text(encoding='utf8'))
    season = next(s for s in data['seasons'] if s['id'] == args.season)
    teams = sorted({g[k] for g in season['games'] for k in ('a', 'b')})
    sources = json.loads((args.archive/'manifest.json').read_text(encoding='utf8'))
    images = {}
    for key, record in sources.items():
        if not key.startswith('schedule'):
            continue
        path = (args.archive/record['file']).resolve()
        if not path.is_relative_to(args.archive.resolve()):
            raise ValueError('Archive path outside source directory')
        raw = gzip.decompress(path.read_bytes())
        if hashlib.sha256(raw).hexdigest() != record['sha256_html']:
            raise ValueError('Schedule hash mismatch')
        reader = TeamImages()
        reader.feed(raw.decode('utf8'))
        images.update({slug: (url, record['url']) for slug, url in reader.images.items()})
    folder = ROOT/'data.mn/public/sports/logos'/args.season
    folder.mkdir(parents=True, exist_ok=True)
    manifest = []
    for team in teams:
        slug = team.removeprefix(f'LEAGUE-{args.season}-')
        if '/' in slug or '\\' in slug or slug in ('.', '..'):
            raise ValueError('Invalid team slug')
        url, schedule = images[slug]
        if urlsplit(url).netloc != 'mongolia.basketball':
            raise ValueError('Unexpected logo host')
        request = Request(url, headers={'User-Agent': 'Mozilla/5.0 (data.mn source verification)'})
        with urlopen(request, timeout=45) as response:
            raw = response.read()
        if raw[:4] == b'RIFF' and raw[8:12] == b'WEBP':
            extension = 'webp'
        elif raw.startswith(b'\x89PNG\r\n\x1a\n'):
            extension = 'png'
        elif raw.startswith(b'\xff\xd8\xff'):
            extension = 'jpg'
        else:
            raise ValueError('Expected a PNG, JPEG or WebP logo')
        target = folder/f'{slug}.{extension}'
        target.write_bytes(raw)
        manifest.append({'team_id': team, 'team_en': data['teams'][team][0],
                         'team_mn': data['teams'][team][1], 'url': url,
                         'schedule_url': schedule, 'retrieved_at_utc': datetime.now(timezone.utc).isoformat(),
                         'file': target.relative_to(ROOT).as_posix(), 'bytes': len(raw),
                         'sha256': hashlib.sha256(raw).hexdigest()})
        print(data['teams'][team][0], len(raw), 'bytes', flush=True)
        time.sleep(0.8)
    (Path(__file__).parent/f'season-{args.season}-logos-manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    main()
