"""Draw public GitHub activity, using only the Python standard library."""
from datetime import date, datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
import json
from urllib.error import HTTPError
from urllib.parse import quote
import re
from urllib.request import Request, urlopen

USER = 'Darshil-05'
ROOT = Path(__file__).resolve().parents[1]


def fetch(url):
    req = Request(url, headers={'User-Agent': 'Darshil-05-profile', 'Accept-Language': 'en'})
    with urlopen(req, timeout=25) as response:
        return response.read().decode('utf-8')


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'td' and 'data-date' in attrs:
            self.days[attrs['id']] = date.fromisoformat(attrs['data-date'])
        if tag == 'tool-tip':
            self.target = self.days.get(attrs.get('for'))

    def handle_data(self, data):
        if self.target:
            match = re.match(r'(No|[\d,]+) contributions? on ', data.strip())
            if match:
                raw = match[1].replace(',', '')
                self.counts[self.target] = 0 if raw == 'No' else int(raw)

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.target = None


def activity(today):
    user = json.loads(fetch(f'https://api.github.com/users/{USER}'))
    joined = date.fromisoformat(user['created_at'][:10])
    days = {}
    for year in range(joined.year, today.year+1):
        cal = Calendar()
        cal.feed(fetch(f'https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31'))
        day = max(date(year, 1, 1), joined)
        while day <= min(date(year, 12, 31), today):
            if day not in cal.counts:
                raise ValueError(f'Incomplete GitHub data for {day}. Keeping the previous chart.')
            days[day] = cal.counts[day]
            day += timedelta(days=1)
    return user['public_repos'], days


def draw(repos, days, mobile=False):
    start, end = min(days), max(days)
    total = sum(days.values())
    width, height = (680, 392) if mobile else (1080, 345)
    left, right = (63, width-46) if mobile else (72, width-53)
    top, bottom = (189, 319) if mobile else (164, 282)
    ceiling = max(10, ((total+9)//10)*10)

    def x(d):
        return round(left+(right-left)*(d-start).days/max(1,(end-start).days), 2)

    def y(v):
        return round(bottom-(bottom-top)*v/ceiling, 2)

    def text(xp, yp, label, size, fill='#B6BBB5', anchor='middle', weight=400):
        return f'<text x="{xp}" y="{yp}" text-anchor="{anchor}" fill="{fill}" font-size="{size}" font-weight="{weight}">{label}</text>'

    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
<title>{repos} public repositories, {total} contributions on {sum(n>0 for n in days.values())} days through {end:%B %Y}</title>
<defs>
<pattern id="area" patternUnits="userSpaceOnUse" width="7" height="7" patternTransform="rotate(35)">
  <path d="M0 0V7" stroke="#FF713C" stroke-width="3" opacity=".42"/>
</pattern>
</defs>
<style>text{{font-family:Arial,Helvetica,sans-serif}}.trace{{animation:reveal 2.1s ease-out both}}@keyframes reveal{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}@media(prefers-reduced-motion:reduce){{.trace{{animation:none}}}}</style>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="15" fill="#191C1C" stroke="#3A403F" stroke-width="2"/>''']
    for i, (v, label, color) in enumerate([(repos, 'Public repos', '#F6F2E8'), (total, 'Contributions', '#FF9369'), (sum(n>0 for n in days.values()), 'Active days', '#F6F2E8')]):
        cx = round((i+.5)*width/3)
        svg.append(text(cx, 63, f'{v:,}', 47, color, weight=700))
        svg.append(text(cx, 98, label, 24 if mobile else 22, '#D2D3CC'))
        if i:
            svg.append(f'<path d="M{round(i*width/3)} 32v66" stroke="#3A403F" stroke-width="2"/>')
    svg.append(text(left, top-27, 'Cumulative contributions', 22 if mobile else 20, '#D2D3CC', 'start', 600))
    svg.append(text(right, top-27, end.strftime('%b %Y'), 22 if mobile else 20, '#B6BBB5', 'end'))
    for v in [0, ceiling//2, ceiling]:
        svg.append(f'<path d="M{left} {y(v)}H{right}" stroke="#464B49" stroke-dasharray="4 5"/>')
        svg.append(text(left-13, y(v)+7, v, 19, anchor='end'))
    path = f'M{left} {bottom}'
    running = 0
    for day, count in sorted(days.items()):
        if count:
            running += count
            path += f'H{x(day)}V{y(running)}'
    path += f'H{right}'
    svg.append(f'<path d="{path}V{bottom}H{left}Z" fill="url(#area)"/>')
    svg.append(f'<path d="{path}" fill="none" stroke="#FF713C" stroke-width="2" stroke-linejoin="round"/>')
    svg.append(f'<path class="trace" d="{path}" fill="none" stroke="#FF713C" stroke-width="4" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 1"/>')
    svg.append(f'<circle cx="{right}" cy="{y(total)}" r="6" fill="#F6F2E8" stroke="#101211" stroke-width="2"/>')
    last = left - 160
    for yr in range(start.year+1, end.year+1):
        pos = x(date(yr, 1, 1))
        if pos-last >= 105 and pos <= right-85:
            svg.append(text(pos, bottom+39, yr, 21 if mobile else 19))
            last = pos
    svg.append(text(right, bottom+39, end.strftime('%b %Y'), 21 if mobile else 19, anchor='end'))
    svg.append('</svg>')
    return '\n'.join(svg)


FEATURES = {
    828145658: ('campus', 'Campus Placement — Track recruitment rounds, shortlists and deadlines with Flutter and Firebase Messaging.', 'Placement notifications', 'charusat_recruitment/lib/notification_service.dart'),
    739277893: ('invest', 'Investment Tracker — A Flutter app for stocks, mutual funds and real estate.', 'Investment dashboard', 'flut/lib/Screens/HomePageScreen.dart'),
}


def projects(repos):
    public = {r['id']: r for r in repos if not r['private'] and not r['archived'] and not r['fork'] and r['name'].lower() != USER.lower()}
    cards, links = [], []
    for key, (asset, alt, label, path) in FEATURES.items():
        r = public.pop(key, None)
        if not r:
            continue
        url = r['html_url']
        cards.append(f"""<a href="{url}">
  <picture>
    <source media="(max-width: 700px)" srcset="./assets/{asset}-mobile.svg">
    <img width="100%" src="./assets/{asset}.svg" alt="{alt}">
  </picture>
</a>""")
        branch = quote(r['default_branch'], safe='/')
        try:
            fetch(f"https://api.github.com/repos/{r['full_name']}/contents/{path}?ref={branch}")
        except HTTPError as err:
            if err.code != 404:
                raise
        else:
            links.append(f'[{label}]({url}/blob/{branch}/{path})')
    if links:
        cards.append('**Inside the code** · ' + ' · '.join(links))
    recent = sorted(public.values(), key=lambda r: r['pushed_at'] or '', reverse=True)[:3]
    if recent:
        items = [f"[{r['name']}]({r['html_url']})" for r in recent]
        cards.append('**Recently updated** · ' + ' · '.join(items))
    if cards:
        cards.insert(0, '## Featured repositories')
    return '\n\n'.join(cards)


def update_projects():
    repos = []
    for page in range(1, 101):
        batch = json.loads(fetch(f'https://api.github.com/users/{USER}/repos?per_page=100&page={page}'))
        repos.extend(batch)
        if len(batch) < 100:
            break
    if not any(r['name'].lower() == USER.lower() for r in repos):
        raise ValueError('Incomplete repository list')
    readme = ROOT / 'README.md'
    old = readme.read_text(encoding='utf-8')
    start, end = '<!-- projects:start -->', '<!-- projects:end -->'
    if old.count(start) != 1 or old.count(end) != 1 or old.index(start) >= old.index(end):
        raise ValueError('Missing README project markers')
    new = old.split(start)[0] + start + '\n\n' + projects(repos) + '\n\n' + end + old.split(end)[1]
    readme.write_text(new, encoding='utf-8')


def main():
    update_projects()
    repos, days = activity(datetime.now(timezone.utc).date())
    for mobile, name in [(False, 'activity.svg'), (True, 'activity-mobile.svg')]:
        (ROOT/'assets'/name).write_text(draw(repos, days, mobile), encoding='utf-8')


if __name__ == '__main__':
    main()
