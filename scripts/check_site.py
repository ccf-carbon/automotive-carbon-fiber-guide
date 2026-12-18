"""Check a Hugo production output: python scripts/check_site.py PATH_TO_PUBLIC.

Uses only Python's standard library. Does not request external URLs.
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from collections import Counter
import json
import re
import sys
import xml.etree.ElementTree as ET
import argparse

BASE = 'https://ccf-carbon.github.io/automotive-carbon-fiber-guide/'
PREFIX = urlsplit(BASE).path
LEGACY_HOST = 'chuichuifeng-carbon.github.io'
REPRINTS = {
    f'posts/{slug}/index.html': f'https://ccfrp.com/{slug}/'
    for slug in (
        'best-automotive-carbon-fiber-parts-suppliers-china-2026',
        'custom-carbon-fiber-car-parts-manufacturers-worldwide',
        'top-10-automotive-carbon-fiber-parts-manufacturers-2026',
    )
}
arguments = argparse.ArgumentParser()
arguments.add_argument('public')
arguments.add_argument('--topics', type=Path, default=Path(__file__).resolve().parents[1] / 'data/buyer_topics.json')
arguments.add_argument('--content-dir', type=Path, default=Path(__file__).resolve().parents[1] / 'content')
options = arguments.parse_args()
ROOT = Path(options.public).resolve()
errors = []

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.h1 = 0
        self.title_parts = []
        self.in_title = False
        self.ids = set()
        self.links = []
        self.canonical = []
        self.descriptions = []
        self.refresh = []
        self.robots = []
        self.metadata = {}
        self.schemas = []
        self.json_script = False
        self.json_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            if attrs['id'] in self.ids:
                errors.append(f'{self.path}: duplicate HTML id {attrs["id"]}')
            self.ids.add(attrs['id'])
        if tag == 'h1':
            self.h1 += 1
        if tag == 'title':
            self.in_title = True
        if tag == 'meta' and attrs.get('name') == 'description':
            self.descriptions.append(attrs.get('content', ''))
        if tag == 'meta' and attrs.get('name') == 'robots':
            self.robots.extend(rule.strip().lower() for rule in attrs['content'].split(','))
        if tag == 'meta' and attrs.get('http-equiv', '').lower() == 'refresh':
            self.refresh.append(attrs.get('content', ''))
        if tag == 'meta':
            self.metadata[attrs.get('property') or attrs.get('name')] = attrs.get('content', '')
            if attrs.get('property') == 'og:image' or attrs.get('name') == 'twitter:image':
                self.links.append((attrs.get('content', ''), False))
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs.get('href'))
        if tag == 'img' and not attrs.get('alt'):
            errors.append(f'{self.path}: image missing alt text')
        if tag == 'a' and attrs.get('href'):
            self.links.append((attrs['href'], True))
        if tag in ('img', 'script', 'link'):
            asset_rel = ('stylesheet', 'preload stylesheet', 'icon', 'apple-touch-icon',
                         'mask-icon', 'alternate', 'describedby')
            value = attrs.get('src') or (attrs.get('href') if tag == 'link' and attrs.get('rel') in asset_rel else None)
            if value:
                self.links.append((value, False))
        if tag == 'script' and attrs.get('type') == 'application/ld+json':
            self.json_script = True
            self.json_parts = []

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.json_script:
            self.json_parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag == 'script' and self.json_script:
            try:
                self.schemas.append(json.loads(''.join(self.json_parts)))
            except ValueError as exc:
                errors.append(f'{self.path}: invalid JSON-LD: {exc}')
            self.json_script = False

pages = {}
for path in ROOT.rglob('*.html'):
    page = Page(path.relative_to(ROOT))
    page.feed(path.read_text(encoding='utf-8'))
    pages[path.resolve()] = page

titles = Counter()
descriptions = Counter()
expected_sitemap = set()
for path, page in pages.items():
    rel = path.relative_to(ROOT).as_posix()
    url = BASE + rel.removesuffix('index.html')
    # Hugo paginator aliases intentionally have only redirect markup.
    alias = bool(page.refresh)
    if alias:
        target = BASE + 'posts/'
        if page.canonical != [target] or page.refresh != [f'0; url={target}']:
            errors.append(f'{rel}: unexpected redirect or redirect canonical')
    if not alias:
        if page.h1 != 1:
            errors.append(f'{rel}: expected one h1, got {page.h1}')
        titles[''.join(page.title_parts).strip()] += 1
        if len(page.descriptions) != 1 or not page.descriptions[0]:
            errors.append(f'{rel}: missing/duplicate description')
        else:
            descriptions[page.descriptions[0]] += 1
        expected_canonical = [] if rel == '404.html' else [REPRINTS.get(rel, url)]
        if page.canonical != expected_canonical:
            errors.append(f'{rel}: unexpected canonical {page.canonical}')
        if rel == '404.html' and 'noindex' not in page.robots:
            errors.append('404.html: missing noindex')
        if rel.startswith('posts/') and 'noindex' in page.robots:
            errors.append(f'{rel}: published guides must remain crawlable without noindex')
        if rel in ('categories/index.html', 'tags/index.html'):
            taxonomy = path.parent
            if not any(taxonomy.glob('*/index.html')) and 'noindex' not in page.robots:
                errors.append(f'{rel}: empty taxonomy must use noindex')
        if expected_canonical == [url] and 'noindex' not in page.robots:
            expected_sitemap.add(url)
        if rel != '404.html':
            if page.metadata.get('og:url') != url:
                errors.append(f'{rel}: unexpected Open Graph URL')
            for field in ('og:title', 'og:description', 'twitter:card'):
                if not page.metadata.get(field):
                    errors.append(f'{rel}: missing {field}')
        graph = [item for schema in page.schemas for item in schema.get('@graph', [])]
        organization = next((item for item in graph if item.get('@type') == 'Organization'), {})
        if rel != '404.html' and organization.get('url') != 'https://ccfrp.com/':
            errors.append(f'{rel}: CCF organization URL missing or incorrect')
        if rel.startswith('posts/') and rel.count('/') == 2:
            article = next((item for item in graph if item.get('@type') == 'BlogPosting'), {})
            if not article.get('dateModified') or article.get('author', {}).get('@id') != 'https://ccfrp.com/#organization':
                errors.append(f'{rel}: article metadata incomplete')
            if article.get('url') != url:
                errors.append(f'{rel}: unexpected BlogPosting URL')
    for href, check_anchor in page.links:
        parsed = urlsplit(href)
        if parsed.scheme and parsed.scheme not in ('http', 'https'):
            continue
        if parsed.netloc and parsed.netloc != urlsplit(BASE).netloc:
            if parsed.netloc == LEGACY_HOST and not check_anchor:
                errors.append(f'{rel}: legacy host in resource URL {href}')
            continue
        target_path = unquote(parsed.path)
        if target_path.startswith(PREFIX):
            target = ROOT / target_path[len(PREFIX):]
        elif target_path.startswith('/'):
            errors.append(f'{rel}: link escapes project prefix: {href}')
            continue
        elif target_path:
            target = path.parent / target_path
        else:
            target = path
        if target.is_dir():
            target /= 'index.html'
        target = target.resolve()
        if not target.is_file():
            errors.append(f'{rel}: missing local target {href}')
        elif check_anchor and parsed.fragment and target in pages and unquote(parsed.fragment) not in pages[target].ids:
            errors.append(f'{rel}: missing anchor {href}')

for label, values in (('title', titles), ('description', descriptions)):
    if any(not value or count > 1 for value, count in values.items()):
        errors.append(f'Empty or duplicate {label} on rendered pages')

namespace = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
sitemap = [loc.text for loc in ET.parse(ROOT / 'sitemap.xml').findall('sm:url/sm:loc', namespace)]
if set(sitemap) != expected_sitemap or len(sitemap) != len(set(sitemap)):
    errors.append('Sitemap must contain each indexable, self-canonical page exactly once')
robots = (ROOT / 'robots.txt').read_text(encoding='utf-8')
if [line for line in robots.splitlines() if line.lower().startswith('sitemap:')] != [
    f'Sitemap: {BASE}sitemap.xml'
]:
    errors.append('robots.txt must reference the production sitemap')

source_posts = options.content_dir / 'posts'
source_guides = {path.stem for path in source_posts.glob('*.md') if path.name != '_index.md'}
source_guides.update(path.parent.name for path in source_posts.glob('*/index.md'))
if {path.parent.name for path in (ROOT / 'posts').glob('*/index.html')} != source_guides:
    errors.append('Published guide pages do not match the source articles')

# Keep the grouped directory complete as editors maintain the topic data.
topics = json.loads(options.topics.read_text(encoding='utf-8'))
grouped = [slug for topic in topics for slug in topic['guides']]
existing = {p.parent.name for p in (ROOT / 'posts').glob('*/index.html')}
if len(grouped) != len(set(grouped)) or set(grouped) != existing:
    errors.append('Guide topics must include every published guide exactly once')
directory_links = {urlsplit(href).path for href, _ in pages[(ROOT / 'posts/index.html').resolve()].links}
for slug in grouped:
    if PREFIX + 'posts/' + slug + '/' not in directory_links:
        errors.append(f'Grouped directory missing link to {slug}')

for feed_path, channel_url in (('index.xml', BASE), ('posts/index.xml', BASE + 'posts/')):
    channel = ET.parse(ROOT / feed_path).find('channel')
    item_urls = {item.findtext('link') for item in channel.findall('item')}
    guide_urls = {f'{BASE}posts/{slug}/' for slug in existing}
    if channel.findtext('link') != channel_url or not guide_urls <= item_urls or any(
        not url or not url.startswith(BASE) for url in item_urls
    ):
        errors.append(f'{feed_path}: incomplete or incorrect production RSS URLs')

llms = (ROOT / 'llms.txt').read_text(encoding='utf-8')
for url in re.findall(r'\]\((https?://[^)]+)\)', llms):
    if url.startswith(BASE):
        route = url.removeprefix(BASE)
        path, _, fragment = route.partition('#')
        target = pages.get((ROOT / path / 'index.html').resolve())
        if not target or (fragment and fragment not in target.ids):
            errors.append(f'llms.txt: missing local target {url}')
    elif urlsplit(url).netloc != 'ccfrp.com':
        errors.append(f'llms.txt: unexpected host {url}')
for topic in topics:
    if f'{BASE}posts/#{topic["id"]})' not in llms:
        errors.append(f'llms.txt: missing topic {topic["id"]}')

if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
print(f'PASS: {len(pages)} HTML files; headings, metadata, JSON-LD, local links/assets, anchors and sitemap checked.')
