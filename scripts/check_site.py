#!/usr/bin/env python3
"""Check the actual VitePress output, without a browser or third-party Python packages.

Run after `pnpm build`. Node is invoked once to read the site's own exported data
and URL builder; HTML, XML, bytes, links, and source guards use the Python stdlib.
These checks do not certify visual fidelity, pixel layout, or image semantics.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from html.parser import HTMLParser
import fnmatch
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / '.vitepress' / 'dist'
DOMAIN = 'https://sugargoo-spreadsheet-2027.com'
SITE_NAME = 'Sugargoo Spreadsheet 2027'
PRODUCT_HOST = 'productsite-8wf.pages.dev'
DISCORD = 'https://discord.gg/jtc399kUQV'
INTERNAL_DOCS = {'README', 'plan', 'TODO', 'research-notes', 'ASSET-SOURCES'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
BLOCK = {'address', 'article', 'aside', 'blockquote', 'div', 'figcaption', 'figure', 'footer', 'h1', 'h2', 'h3', 'h4', 'header', 'li', 'main', 'nav', 'ol', 'p', 'section', 'summary', 'ul', 'details', 'br'}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def normalized(value):
    return ' '.join(str(value).split())


@dataclass(eq=False)
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
    parent: Element | None = None

    def walk(self, tag=None):
        if tag is None or self.tag == tag:
            yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.walk(tag)

    def has_class(self, name):
        return name in self.attrs.get('class', '').split()

    def text(self, include_noscript=False, raw=False):
        if not raw:
            if self.tag in {'script', 'style', 'template'} or (self.tag == 'noscript' and not include_noscript):
                return ''
            if self.has_class('header-anchor'):
                return ''  # Framework permalink decoration is not heading prose.
            if 'hidden' in self.attrs or self.attrs.get('aria-hidden') == 'true':
                return ''
            if re.search(r'(?:display\s*:\s*none|visibility\s*:\s*hidden)', self.attrs.get('style', ''), re.I):
                return ''
        parts = []
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                value = child.text(include_noscript, raw)
                parts.append((' ' + value + ' ') if child.tag in BLOCK else value)
        return ''.join(parts)

    def ancestors(self):
        node = self.parent
        while node:
            yield node
            node = node.parent


def ordinary(node):
    return not any(n.tag in {'noscript', 'template'} for n in node.ancestors())


class Document(HTMLParser):
    def __init__(self, html, label='<HTML>'):
        super().__init__(convert_charrefs=True)
        self.label = label
        self.root = Element('document')
        self.stack = [self.root]
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        keys = [key for key, _ in attrs]
        require(len(keys) == len(set(keys)), f'{self.label}: duplicate attributes on <{tag}>')
        node = Element(tag, dict(attrs), parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def all(self, tag=None):
        return list(self.root.walk(tag))

    def one(self, tag=None, **attrs):
        matches = [n for n in self.all(tag) if all(n.attrs.get(k.replace('_', '-')) == v for k, v in attrs.items())]
        require(len(matches) == 1, f'{self.label}: expected one {tag or "element"} {attrs}, got {len(matches)}')
        return matches[0]

    def by_class(self, name):
        return [node for node in self.all() if node.has_class(name)]


def one_class(doc, name):
    matches = doc.by_class(name)
    require(len(matches) == 1, f'{doc.label}: expected one .{name}, got {len(matches)}')
    return matches[0]


def frontmatter(path):
    text = path.read_text(encoding='utf-8')
    match = re.match(r'\A---\s*\n(.*?)\n---(?:\s*\n|$)', text, re.S)
    assert match is not None, f'{path.relative_to(ROOT)}: missing frontmatter'
    values = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key, separator, value = line.partition(':')
        require(separator, f'{path.name}: unsupported frontmatter line {line!r}')
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        values[key.strip()] = value
    for key in ('title', 'description'):
        require(values.get(key), f'{path.name}: missing {key}')
    values['body'] = text[match.end():]
    return values


def source_route(relative):
    if relative == 'index.md':
        return '/'
    return '/' + re.sub(r'(?:/index)?\.md$', '', relative).rstrip('/')


def output_path(route):
    return DIST / ('index.html' if route == '/' else route.lstrip('/') + '.html')


def forbidden_path(path):
    parts = unquote(path).strip('/').split('/')
    return any(part in {'scripts', '.vitepress', 'node_modules', '.git'} or
               any(part == stem or part.startswith(stem + '.') for stem in INTERNAL_DOCS)
               for part in parts)


def read_redirects(routes):
    redirects = {}
    for line in (ROOT / 'public' / '_redirects').read_text(encoding='utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        require(len(parts) == 3, f'_redirects: only explicit three-column mappings are supported: {line}')
        source, destination, status = parts
        require(source not in redirects, f'_redirects: duplicate source {source}')
        require(destination in routes and status == '301', f'_redirects: unexpected target/status: {line}')
        aliases = {'/index.html': '/'}
        aliases.update({route + suffix: route for route in routes if route != '/' for suffix in ('/', '.html')})
        require(aliases.get(source) == destination, f'_redirects: not a known clean-URL mapping: {line}')
        redirects[source] = (destination, int(status))
    expected = {'/index.html'} | {route + suffix for route in routes if route != '/' for suffix in ('/', '.html')}
    require(set(redirects) == expected, f'_redirects: missing/extra canonical mappings: {sorted(set(redirects) ^ expected)}')
    return redirects


class Project:
    def __init__(self, theme_data=True):
        require(DIST.is_dir(), 'Missing .vitepress/dist; run pnpm build first.')
        manifest_path = ROOT / 'public' / 'manus-routes.json'
        self.manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        entries = self.manifest.get('routes', [])
        paths = [entry.get('path') for entry in entries]
        require(len(paths) == len(set(paths)) == 8, 'Manifest must contain exactly eight unique content routes')
        require(all(isinstance(path, str) and path.startswith('/') and (path == '/' or not path.endswith('/')) and not urlsplit(path).query and not urlsplit(path).fragment and not path.endswith('.html') and not forbidden_path(path) for path in paths), 'Manifest paths must be public canonical clean routes')
        require(all(normalized(entry.get('title', '')) for entry in entries), 'Every manifest route needs a title')
        self.routes = set(paths)
        config = (ROOT / '.vitepress' / 'config.mjs').read_text(encoding='utf-8')
        exclude_match = re.search(r'srcExclude\s*:\s*\[([^\]]*)\]', config, re.S)
        assert exclude_match is not None, 'config: srcExclude must explicitly exclude internal documents'
        excludes = re.findall(r"['\"]([^'\"]+)['\"]", exclude_match.group(1))
        for stem in INTERNAL_DOCS:
            require(any(fnmatch.fnmatchcase(stem + '.md', pattern) for pattern in excludes), f'config: {stem}.md is not excluded')
        self.sources = {}
        for path in ROOT.rglob('*.md'):
            relative = path.relative_to(ROOT).as_posix()
            if any(part.startswith('.') or part in {'node_modules', 'public', 'scripts', 'tests'} for part in path.relative_to(ROOT).parts[:-1]):
                continue
            if any(fnmatch.fnmatchcase(relative, pattern) for pattern in excludes):
                continue
            route = source_route(relative)
            require(route not in self.sources, f'Two source files map to {route}')
            self.sources[route] = frontmatter(path)
        require(set(self.sources) == self.routes and len(self.sources) == 8, f'Source/manifest routes differ: {sorted(set(self.sources) ^ self.routes)}')
        require('/' in self.routes and {'/notes/silhouette', '/notes/material', '/notes/colour'} <= self.routes, 'Missing homepage or editorial note routes')
        self.redirects = read_redirects(self.routes)
        self.html = {route: output_path(route).read_text(encoding='utf-8') for route in sorted(self.routes)}
        self.docs = {route: Document(html, route) for route, html in self.html.items()}
        self.not_found_html = (DIST / '404.html').read_text(encoding='utf-8')
        self.not_found = Document(self.not_found_html, '/404.html')
        self.data = self.load_data() if theme_data else None

    @staticmethod
    def load_data():
        # Import the real data AND URL builder, once; do not maintain copied label lists.
        program = """
import * as d from './.vitepress/theme/site-data.js';
const group = (items, key, campaign) => items.map(x => ({label:x.label,value:x.value,url:d.catalog({[key]:x.value},campaign)}));
console.log(JSON.stringify({siteName:d.siteName,domain:d.domain,discord:d.discord,artworks:d.artworks,notes:d.notes,faq:d.faq,categories:d.categories,footerCategories:d.footerCategories,footerBrands:d.footerBrands,dimensions:d.dimensions,groups:{nav_category:group(d.footerCategories,'category','nav_category'),category:group(d.categories,'category','category'),footer_category:group(d.footerCategories,'category','footer_category'),footer_brand:group(d.footerBrands,'brand','footer_brand')}}));
"""
        result = subprocess.run(['node', '--input-type=module', '-e', program], cwd=ROOT, text=True, capture_output=True, timeout=20, check=True)
        return json.loads(result.stdout)


def word_count(node):
    return len(re.findall(r"\b[\w]+(?:[’'-][\w]+)*\b", node.text(), re.UNICODE))


def content_checks(doc, route, source):
    headings = [node for node in doc.all('h1') if ordinary(node)]
    require(len(headings) == 1 and normalized(headings[0].text()), f'{route}: expected exactly one substantive initial-HTML H1 (excluding noscript fallback)')
    mains = [node for node in doc.all('main') if ordinary(node)]
    require(len(mains) == 1, f'{route}: expected exactly one main landmark')
    if route == '/':
        require(SITE_NAME.casefold() in normalized(headings[0].text()).casefold(), 'Homepage H1 must include the full site name and year')
        require(word_count(mains[0]) >= 450, 'Homepage initial HTML lacks substantive content')
        for fragment in ('journal', 'faq', 'perspectives'):
            doc.one(id=fragment)
    else:
        article = one_class(doc, 'article-body')
        require(headings[0] in list(article.walk()), f'{route}: H1 is not in the article')
        expected_h1 = re.findall(r'^#\s+(.+)$', source['body'], re.M)
        require(len(expected_h1) == 1 and normalized(headings[0].text()) == normalized(expected_h1[0]), f'{route}: rendered H1 differs from the source')
        minimum = 450 if route.startswith('/notes/') else 180
        require(word_count(article) >= minimum, f'{route}: article has {word_count(article)} words, minimum {minimum}; shell/sidebar text does not count')
        require(len(list(article.walk('p'))) >= 5, f'{route}: missing substantive article paragraphs')
        if route.startswith('/notes/'):
            require(len(list(article.walk('h2'))) >= 4, f'{route}: missing editorial article sections')
            citations = {urlsplit(n.attrs.get('href', '')).netloc for n in article.walk('a') if urlsplit(n.attrs.get('href', '')).scheme == 'https' and urlsplit(n.attrs['href']).netloc not in {urlsplit(DOMAIN).netloc, PRODUCT_HOST, 'discord.gg'}}
            require(len(citations) >= 1 and len([n for n in article.walk('a') if n.attrs.get('href', '').startswith('https://') and urlsplit(n.attrs['href']).netloc in citations]) >= 2, f'{route}: missing actual source citations')
    ids = [node.attrs['id'] for node in doc.all() if 'id' in node.attrs]
    require(all(ids) and len(ids) == len(set(ids)), f'{route}: empty or duplicate IDs: {[key for key, n in Counter(ids).items() if n > 1]}')


def meta_value(doc, key, property=False):
    return doc.one('meta', **({'property': key} if property else {'name': key})).attrs.get('content', '')


def metadata_checks(project):
    titles, descriptions, canonicals = [], [], []
    for route, doc in project.docs.items():
        source = project.sources[route]
        title = normalized(doc.one('title').text())
        description = meta_value(doc, 'description')
        canonical = doc.one('link', rel='canonical').attrs.get('href')
        require(title == source['title'], f'{route}: title differs from source: {title!r}')
        require(description == source['description'] and len(description.split()) >= 12, f'{route}: missing/wrong meaningful description')
        require(canonical == DOMAIN + route, f'{route}: wrong canonical {canonical!r}')
        require(meta_value(doc, 'og:title', True) == title and meta_value(doc, 'twitter:title') == title, f'{route}: OG/Twitter title mismatch')
        require(meta_value(doc, 'og:description', True) == description and meta_value(doc, 'twitter:description') == description, f'{route}: OG/Twitter description mismatch')
        require(meta_value(doc, 'og:url', True) == canonical, f'{route}: OG URL mismatch')
        require(meta_value(doc, 'og:type', True) == ('website' if route == '/' else 'article'), f'{route}: wrong OG type')
        require(meta_value(doc, 'og:site_name', True) == SITE_NAME, f'{route}: wrong OG site name')
        require(meta_value(doc, 'twitter:card') in {'summary', 'summary_large_image'}, f'{route}: wrong Twitter card')
        require(meta_value(doc, 'og:image', True) == meta_value(doc, 'twitter:image'), f'{route}: inconsistent social image')
        require(len(meta_value(doc, 'og:image:alt', True).split()) >= 4, f'{route}: missing social image alt')
        require(doc.one('html').attrs.get('lang', '').startswith('en'), f'{route}: missing English language declaration')
        verification = [node for node in doc.all('meta') if node.attrs.get('name') == 'google-site-verification']
        if route == '/':
            require(len(verification) == 1, 'Homepage must have exactly one Google verification meta')
            require(verification[0].attrs.get('content') == '7a3E-SOTCWDOclRmexuS0R0ESuO57eoLfc9DrK-4GRM', 'Wrong Google verification value')
            require(verification[0].parent.tag == 'head', 'Google verification must be inside head')
            html = project.html[route]
            require(html.index('name="google-site-verification"') < html.index('</head>') < html.index('<body'), 'Google verification must precede the first body')
        else:
            require(not verification, f'{route}: homepage-only Google verification leaked to an inner page')
        for meta in doc.all('meta'):
            if meta.attrs.get('name', '').lower() == 'robots':
                require('noindex' not in meta.attrs.get('content', '').lower(), f'{route}: content route is noindex')
        titles.append(title)
        descriptions.append(description)
        canonicals.append(canonical)
    for name, values in [('title', titles), ('description', descriptions), ('canonical', canonicals)]:
        require(len(set(values)) == 8, f'Content routes must have eight unique {name}s')
    require(titles and normalized(project.docs['/'].one('title').text()).startswith(SITE_NAME), 'Homepage title must lead with the site name/year')
    require(not any(node.attrs.get('name') == 'google-site-verification' for node in project.not_found.all('meta')), '404 must not contain homepage Google verification')


def schema_objects(doc):
    def flatten(value):
        if isinstance(value, list):
            for child in value:
                yield from flatten(child)
        elif isinstance(value, dict):
            yield value
            if '@graph' in value:
                yield from flatten(value['@graph'])
    result = []
    for script in doc.all('script'):
        if script.attrs.get('type', '').lower() == 'application/ld+json':
            result.extend(flatten(json.loads(script.text(raw=True))))
    return result


def schema_checks(project):
    home = project.docs['/']
    faq_area = home.one(id='faq')
    details = [node for node in faq_area.walk('details') if node.has_class('faq-item')]
    require(len(details) == 6, 'Homepage must expose exactly six actual FAQ details')
    visible = []
    for detail in details:
        summaries = list(detail.walk('summary'))
        answers = [node for node in detail.children if isinstance(node, Element) and node.tag != 'summary']
        require(len(summaries) == 1 and answers, 'FAQ detail lacks a question or answer')
        question = normalized(summaries[0].text())
        answer = normalized(' '.join(node.text() for node in answers))
        require(question and len(answer.split()) >= 12, 'FAQ question/answer is empty or superficial')
        require(not any('hidden' in n.attrs or re.search(r'display\s*:\s*none', n.attrs.get('style', ''), re.I) for n in detail.walk()), 'FAQ must be accessible content, not a hidden schema-only copy')
        visible.append((question, answer))
    faq_schemas = [obj for obj in schema_objects(home) if obj.get('@type') == 'FAQPage']
    require(len(faq_schemas) == 1, 'Homepage must have exactly one FAQPage schema')
    entities = faq_schemas[0].get('mainEntity', [])
    require(len(entities) == 6, 'FAQ schema must contain exactly six questions')
    actual = []
    for entity in entities:
        answer = entity.get('acceptedAnswer', {})
        require(entity.get('@type') == 'Question' and answer.get('@type') == 'Answer', 'FAQ schema has invalid question/answer types')
        actual.append((normalized(entity.get('name', '')), normalized(Document(answer.get('text', '')).root.text())))
    require(actual == visible, 'FAQ schema does not match the six actual initial-HTML FAQ questions/answers in order')
    for route, doc in project.docs.items():
        if route == '/':
            continue
        require(not any(obj.get('@type') == 'FAQPage' for obj in schema_objects(doc)), f'{route}: unexpected copied homepage FAQ schema')
        schemas = [obj for obj in schema_objects(doc) if obj.get('@type') == 'BreadcrumbList']
        require(len(schemas) == 1, f'{route}: expected one BreadcrumbList')
        items = schemas[0].get('itemListElement', [])
        name = project.sources[route].get('breadcrumb', project.sources[route]['title'])
        expected = [(1, SITE_NAME, DOMAIN + '/'), (2, name, DOMAIN + route)]
        require(all(isinstance(item, dict) and item.get('@type') == 'ListItem' for item in items), f'{route}: invalid breadcrumb item type')
        require([(item.get('position'), item.get('name'), item.get('item')) for item in items] == expected, f'{route}: wrong breadcrumb schema')
        breadcrumb = one_class(doc, 'breadcrumbs')
        require(len([n for n in breadcrumb.walk('a') if n.attrs.get('href') == '/']) == 1, f'{route}: missing visible home breadcrumb')
        current = [n for n in breadcrumb.walk() if n.attrs.get('aria-current') == 'page']
        require(len(current) == 1 and normalized(current[0].text()) == name, f'{route}: visible breadcrumb differs from schema')


def check_404_document(doc):
    robots = [node.attrs.get('content', '').lower() for node in doc.all('meta') if node.attrs.get('name', '').lower() == 'robots']
    require(any('noindex' in re.split(r'[\s,]+', value) for value in robots), '404 must have noindex in its actual HTML')
    headings = [node for node in doc.all('h1') if ordinary(node)]
    # VitePress emits its built-in 404 as a client-rendered app shell. The
    # explicit no-JS fallback below supplies readable HTML without hydration;
    # content routes still require a fully rendered ordinary H1 in check_page.
    require(len(headings) <= 1, '404 contains multiple normal H1 headings')
    if headings:
        require(normalized(headings[0].text()) and any(n.attrs.get('href') == '/' for n in doc.all('a')), 'Rendered 404 lacks a heading/home route')
    else:
        require(not normalized(doc.one('div', id='app').text()), 'Unrendered 404 must use the native empty app shell plus its explicit fallback')
    fallbacks = doc.all('noscript')
    require(len(fallbacks) == 1, '404 must have one explicit noscript fallback')
    fallback = fallbacks[0]
    require(len(list(fallback.walk('h1'))) == 1 and re.search(r'(not found|does not exist|no page|nothing at)', fallback.text(include_noscript=True), re.I), '404 noscript fallback lacks an understandable missing-page message')
    require(any(node.attrs.get('href') == '/' for node in fallback.walk('a')), '404 noscript fallback lacks a working home link')
    ids = [node.attrs['id'] for node in doc.all() if 'id' in node.attrs]
    require(len(ids) == len(set(ids)), '404 contains duplicate IDs')


def sitemap_checks(project):
    expected_files = {output_path(route).relative_to(DIST).as_posix() for route in project.routes} | {'404.html'}
    actual_files = {path.relative_to(DIST).as_posix() for path in DIST.rglob('*.html')}
    require(actual_files == expected_files, f'Unexpected/missing built HTML routes: {sorted(actual_files ^ expected_files)}')
    for path in DIST.rglob('*'):
        require(not forbidden_path(path.relative_to(DIST).as_posix()), f'Internal source document/artifact leaked into build: {path.relative_to(DIST)}')
    sitemap = ET.parse(DIST / 'sitemap.xml').getroot()
    require(sitemap.tag.rsplit('}', 1)[-1] == 'urlset', 'Expected a direct sitemap urlset')
    urls = [node.text for node in sitemap.iter() if node.tag.rsplit('}', 1)[-1] == 'loc']
    require(len(urls) == 8 and len(set(urls)) == 8 and set(urls) == {DOMAIN + route for route in project.routes}, f'Sitemap must contain exactly the eight canonical content URLs: {urls}')
    built_manifest = json.loads((DIST / 'manus-routes.json').read_text(encoding='utf-8'))
    require(built_manifest == project.manifest, 'Built manifest differs from public manifest')
    robots = (DIST / 'robots.txt').read_text(encoding='utf-8')
    require(re.search(r'^User-agent:\s*\*\s*$', robots, re.M | re.I) and re.search(r'^Allow:\s*/\s*$', robots, re.M | re.I), 'robots.txt must allow public content')
    require(re.findall(r'^Sitemap:\s*(\S+)\s*$', robots, re.M | re.I) == [DOMAIN + '/sitemap.xml'], 'robots.txt must advertise the exact sitemap')
    require(not re.search(r'^Disallow:\s*/\s*$', robots, re.M | re.I), 'robots.txt unexpectedly blocks all content')


def local_url(value, route='/'):
    parts = urlsplit(urljoin(DOMAIN + route, value))
    if parts.scheme not in {'http', 'https'} or parts.netloc != urlsplit(DOMAIN).netloc:
        return None
    return parts


def local_file(path):
    decoded = unquote(path)
    require('\\' not in decoded and '\x00' not in decoded and '..' not in decoded.split('/'), f'Unsafe local resource path {path!r}')
    result = (DIST / decoded.lstrip('/')).resolve()
    require(result.is_relative_to(DIST.resolve()) and result.is_file(), f'Missing local resource {path}')
    # VitePress emits this valid empty stylesheet when no VP icons are used.
    require(result.stat().st_size > 0 or result == (DIST / 'vp-icons.css').resolve(), f'Empty local resource {path}')
    return result


def validate_bytes(path):
    data = path.read_bytes()
    if not data and path.resolve() == (DIST / 'vp-icons.css').resolve():
        return  # Only the framework's known unused-icon sheet may be empty.
    require(data, f'Empty asset: {path.name}')
    suffix = path.suffix.lower()
    if suffix == '.webp':
        require(len(data) > 1024 and data[:4] == b'RIFF' and data[8:12] == b'WEBP', f'Invalid/non-image WebP bytes: {path.name}')
        require(struct.unpack('<I', data[4:8])[0] + 8 == len(data), f'Truncated WebP: {path.name}')
        require(data[12:16] in {b'VP8 ', b'VP8L', b'VP8X'}, f'Invalid WebP image chunk: {path.name}')
    elif suffix == '.png':
        require(data[:8] == b'\x89PNG\r\n\x1a\n', f'Invalid PNG signature: {path.name}')
        offset, chunks = 8, []
        while offset + 12 <= len(data):
            size = struct.unpack('>I', data[offset:offset + 4])[0]
            kind = data[offset + 4:offset + 8]
            end = offset + 8 + size
            require(end + 4 <= len(data), f'Truncated PNG: {path.name}')
            require(zlib.crc32(data[offset + 4:end]) & 0xffffffff == struct.unpack('>I', data[end:end + 4])[0], f'PNG checksum mismatch: {path.name}')
            chunks.append(kind)
            if kind == b'IHDR':
                require(size == 13 and all(struct.unpack('>II', data[offset + 8:offset + 16])), f'Invalid PNG dimensions: {path.name}')
            offset = end + 4
        require(chunks and chunks[0] == b'IHDR' and b'IDAT' in chunks and chunks[-1] == b'IEND' and offset == len(data), f'Incomplete PNG: {path.name}')
    elif suffix in {'.ttf', '.otf'}:
        require(len(data) > 1024 and data[:4] in {b'\x00\x01\x00\x00', b'OTTO', b'true'}, f'Invalid font bytes: {path.name}')
        count = struct.unpack('>H', data[4:6])[0]
        require(count > 0 and 12 + count * 16 <= len(data), f'Invalid font table directory: {path.name}')
        for index in range(count):
            offset, size = struct.unpack('>II', data[12 + index * 16 + 8:12 + index * 16 + 16])
            require(offset + size <= len(data), f'Truncated font table: {path.name}')
    elif suffix in {'.woff', '.woff2'}:
        require(len(data) > 48 and data[:4] == (b'wOFF' if suffix == '.woff' else b'wOF2'), f'Invalid webfont: {path.name}')
        require(struct.unpack('>I', data[8:12])[0] == len(data), f'Truncated webfont: {path.name}')
    elif suffix == '.svg':
        root = ET.fromstring(data)
        require(root.tag.rsplit('}', 1)[-1] == 'svg' and len(list(root)) > 0, f'Invalid/empty SVG: {path.name}')
    elif suffix in {'.jpg', '.jpeg'}:
        require(len(data) > 100 and data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'), f'Invalid JPEG bytes: {path.name}')
    elif suffix == '.ico':
        require(len(data) > 22 and data[:4] == b'\x00\x00\x01\x00' and struct.unpack('<H', data[4:6])[0] > 0, f'Invalid icon bytes: {path.name}')


def resource_references(doc):
    for node in doc.all():
        if node.tag != 'a' and node.attrs.get('src'):
            yield node.attrs['src']
        if node.tag == 'link' and node.attrs.get('href') and set(node.attrs.get('rel', '').split()) & {'stylesheet', 'icon', 'apple-touch-icon', 'preload', 'modulepreload', 'prefetch', 'manifest'}:
            yield node.attrs['href']
        if node.attrs.get('poster'):
            yield node.attrs['poster']
        if node.attrs.get('srcset'):
            for candidate in node.attrs['srcset'].split(','):
                if candidate.strip():
                    yield candidate.strip().split()[0]
        if node.tag == 'meta' and (node.attrs.get('property') == 'og:image' or node.attrs.get('name') == 'twitter:image'):
            yield node.attrs.get('content', '')
        for value in re.findall(r'url\(\s*[\'\"]?([^\)\'\"]+)', node.attrs.get('style', '')):
            yield value.strip()


def links_and_resources(project):
    resources = set()
    checked_assets = set()
    anchors = 0
    documents = dict(project.docs, **{'/404.html': project.not_found})
    for route, doc in documents.items():
        for anchor in doc.all('a'):
            require('href' in anchor.attrs and anchor.attrs['href'].strip(), f'{route}: anchor has no destination')
            href = anchor.attrs['href']
            parts = local_url(href, route)
            if parts is None:
                require(urlsplit(href).scheme in {'https', 'mailto', 'tel'}, f'{route}: unsafe or unsupported anchor {href!r}')
                continue
            anchors += 1
            path = unquote(parts.path or '/')
            path = project.redirects.get(path, (path,))[0]
            require(not forbidden_path(path), f'{route}: internal-document link {href}')
            if path in project.docs:
                if parts.fragment:
                    target = unquote(parts.fragment)
                    require(any(n.attrs.get('id') == target or (n.tag == 'a' and n.attrs.get('name') == target) for n in project.docs[path].all()), f'{route}: broken fragment {href!r} (target route {path})')
            elif path == '/404.html':
                require(False, f'{route}: public link points to the 404 document')
            else:
                require(bool(Path(path).suffix) and not path.endswith(('.html', '.md')), f'{route}: unknown internal route {href!r}')
                asset = local_file(path)
                validate_bytes(asset)
                resources.add(path)
                if parts.fragment and asset.suffix == '.svg':
                    ids = {n.attrib.get('id') for n in ET.parse(asset).iter()}
                    require(unquote(parts.fragment) in ids, f'{route}: missing SVG fragment {href}')
                elif parts.fragment:
                    require(False, f'{route}: cannot validate fragment on non-HTML resource {href}')
        for value in resource_references(doc):
            if value.startswith('data:'):
                continue
            parts = local_url(value, route)
            assert parts is not None, f'{route}: resource must be self-hosted: {value}'
            resources.add(unquote(parts.path))
        # Inspect non-anchor hrefs too (for example an SVG <use href="#mark">).
        for node in doc.all():
            if node.tag == 'a' or not node.attrs.get('href'):
                continue
            parts = local_url(node.attrs['href'], route)
            if parts is None:
                continue
            path = unquote(parts.path or '/')
            path = project.redirects.get(path, (path,))[0]
            require(not forbidden_path(path), f'{route}: internal-document href {node.attrs["href"]}')
            if path in project.docs:
                if parts.fragment:
                    require(any(n.attrs.get('id') == unquote(parts.fragment) for n in project.docs[path].all()), f'{route}: broken non-anchor fragment {node.attrs["href"]}')
            elif path == '/404.html' and parts.fragment:
                require(any(n.attrs.get('id') == unquote(parts.fragment) for n in project.not_found.all()), f'{route}: broken 404 fragment {node.attrs["href"]}')
            else:
                asset = local_file(path)
                resources.add(path)
                if parts.fragment:
                    require(asset.suffix.lower() == '.svg' and unquote(parts.fragment) in {n.attrib.get('id') for n in ET.parse(asset).iter()}, f'{route}: broken resource href fragment {node.attrs["href"]}')
        for image in doc.all('img'):
            alt = normalized(image.attrs.get('alt', ''))
            require(len(alt.split()) >= 4 and not re.fullmatch(r'(image|photo|picture|artwork|placeholder)(\s+\d+)?', alt, re.I), f'{route}: image lacks a meaningful nonempty alt: {image.attrs.get("src")}')
            parts = local_url(image.attrs.get('src', ''), route)
            assert parts is not None, f'{route}: image is not local'
            validate_bytes(local_file(parts.path))
        for style in doc.all('style'):
            for value in re.findall(r'url\(\s*[\'\"]?([^\)\'\"]+)', style.text(raw=True)):
                if not value.startswith('data:'):
                    parts = local_url(value, route)
                    assert parts is not None, f'{route}: inline CSS resource is not self-hosted: {value}'
                    resources.add(unquote(parts.path))
    pending = list(resources)
    while pending:
        value = pending.pop()
        if value in checked_assets:
            continue
        checked_assets.add(value)
        path = local_file(value)
        validate_bytes(path)
        if path.suffix.lower() == '.css':
            css = path.read_text(encoding='utf-8')
            refs = re.findall(r'url\(\s*[\'\"]?([^\)\'\"]+)', css)
            refs += re.findall(r'@import\s+[\'\"]([^\'\"]+)', css)
            for reference in refs:
                reference = reference.strip()
                if reference.startswith(('data:', '#')):
                    continue
                parts = local_url(reference, value)
                assert parts is not None, f'{value}: CSS resource must be self-hosted: {reference}'
                target = unquote(parts.path)
                resources.add(target)
                pending.append(target)
    # Validate all copied fonts and images, not only those used on a sampled page.
    for folder in ('fonts', 'images'):
        for path in (DIST / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() in {'.ttf', '.otf', '.woff', '.woff2', '.webp', '.png', '.svg', '.jpg', '.jpeg', '.ico'}:
                validate_bytes(path)
                resources.add('/' + path.relative_to(DIST).as_posix())
    return anchors, resources


def url_key(url):
    parts = urlsplit(url)
    return parts.scheme, parts.netloc, parts.path, tuple(sorted(parse_qsl(parts.query, keep_blank_values=True))), parts.fragment


def catalog_checks(project):
    data = project.data
    require(data['siteName'] == SITE_NAME and data['domain'] == DOMAIN and data['discord'] == DISCORD, 'Theme identity/domain/community destination mismatch')
    require(len(data['footerCategories']) == len(data['categories']) == 10 and len(data['footerBrands']) == 24, 'Expected ten categories and twenty-four footer brands in source data')
    require(data['categories'] == data['footerCategories'], 'Header/home/footer categories must share the same data')
    for key in ('footerCategories', 'footerBrands'):
        require(len({item['value'] for item in data[key]}) == len(data[key]), f'Duplicate values in {key}')
    allowed_categories = {item['value'] for item in data['footerCategories']} | {item['category'] for item in data['dimensions']}
    allowed_brands = {item['value'] for item in data['footerBrands']}
    counts = Counter()
    total = 0
    for route, doc in list(project.docs.items()) + [('/404.html', project.not_found)]:
        for anchor in doc.all('a'):
            parts = urlsplit(anchor.attrs.get('href', ''))
            candidate_query = dict(parse_qsl(parts.query, keep_blank_values=True))
            if 'productsite-' in parts.netloc or candidate_query.get('utm_source') == 'sugargoo_2027_journal' or anchor.has_class('header-catalog') or anchor.has_class('footer-cta'):
                require(parts.netloc == PRODUCT_HOST, f'{route}: catalog anchor points to an unapproved destination: {anchor.attrs.get("href")}')
            if parts.netloc != PRODUCT_HOST:
                continue
            params = parse_qsl(parts.query, keep_blank_values=True)
            query = dict(params)
            require(parts.scheme == 'https' and parts.path == '/' and not parts.fragment and not parts.username and not parts.password, f'{route}: wrong ProductSite destination')
            require(len(params) == len(query), f'{route}: duplicate ProductSite query parameters')
            required = {'view': 'styles', 'platform': 'sugargoo', 'utm_source': 'sugargoo_2027_journal', 'utm_medium': 'referral'}
            require(all(query.get(key) == value for key, value in required.items()), f'{route}: incorrect ProductSite attribution/platform/view: {anchor.attrs["href"]}')
            require(set(query) <= set(required) | {'category', 'brand', 'utm_campaign'}, f'{route}: unsupported ProductSite filters: {set(query) - set(required) - {"category", "brand", "utm_campaign"}}')
            require(re.fullmatch(r'[a-z][a-z0-9_]{0,48}', query.get('utm_campaign', '')), f'{route}: missing/invalid section campaign')
            require('category' not in query or query['category'] in allowed_categories, f'{route}: unsupported category')
            require('brand' not in query or query['brand'] in allowed_brands, f'{route}: unsupported brand')
            require(anchor.attrs.get('target') == '_blank' and {'nofollow', 'sponsored', 'noopener', 'noreferrer'} <= set(anchor.attrs.get('rel', '').split()), f'{route}: ProductSite anchor lacks target/required four rel tokens')
            counts[query['utm_campaign']] += 1
            total += 1
        if route == '/404.html':
            continue  # Native 404 is a client shell with a checked no-JS home link.
        header = doc.one('header')
        native = [n for n in header.walk('details') if n.has_class('nav-categories')]
        require(len(native) == 1, f'{route}: expected one native header category details')
        require(not any(n.tag == 'details' for n in native[0].ancestors()), f'{route}: categories are nested in an outer menu drawer')
        summaries = list(native[0].walk('summary'))
        require(len(summaries) == 1 and normalized(summaries[0].text()).startswith('Categories'), f'{route}: invalid native category summary')
        for control in list(header.walk('button')) + list(header.walk('summary')):
            name = normalized(control.attrs.get('aria-label') or control.text()).casefold()
            require(name not in {'menu', 'close', 'close menu', 'open menu', 'toggle menu', 'navigation menu'}, f'{route}: outer Menu/Close toggle is not allowed')
        scope_groups = [('nav_category', native[0]), ('footer_category', doc.one('nav', aria_labelledby='footer-categories')), ('footer_brand', one_class(doc, 'footer-brand-links'))]
        if route == '/':
            scope_groups.append(('category', one_class(doc, 'category-links')))
        for campaign, scope in scope_groups:
            actual = [(normalized(n.text()), url_key(n.attrs.get('href', ''))) for n in scope.walk('a')]
            expected = [(normalized(item['label']), url_key(item['url'])) for item in data['groups'][campaign]]
            require(actual == expected, f'{route}: {campaign} must contain the exact source-data labels, URLs, campaign and order ({len(expected)} anchors); got {len(actual)}')
    require(total > 0 and all(counts[campaign] for campaign in data['groups']), 'Missing ProductSite link groups')
    return total, counts


def footer_and_art_checks(project):
    data = project.data
    artworks = data['artworks']
    require(set(artworks) == {'cover', 'silhouette', 'material', 'colour'} and len(set(artworks.values())) == 4, 'Need exactly four distinct cover/topic artwork assets')
    for name, value in artworks.items():
        require(re.fullmatch(r'/images/[^/?#]+\.webp', value), f'{name}: final artwork must be a self-hosted /images/*.webp, not a managed-storage placeholder')
        validate_bytes(local_file(value))
    home = project.docs['/']
    for value in artworks.values():
        require(len([n for n in home.all('img') if n.attrs.get('src') == value]) == 1, f'Homepage must render artwork once: {value}')
    cover = next(n for n in home.all('img') if n.attrs.get('src') == artworks['cover'])
    require('conceptual' in cover.attrs.get('alt', '').lower(), 'Cover alt must identify its conceptual editorial nature')
    for note in data['notes']:
        require(note['image'] == artworks[note['id']], f'{note["id"]}: note/image data mismatch')
        for route in ('/', note['href']):
            images = [n for n in project.docs[route].all('img') if n.attrs.get('src') == note['image']]
            require(len(images) == 1 and images[0].attrs.get('alt') == note['alt'], f'{route}: artwork alt differs from the corresponding subject-specific source description')
    for route, doc in project.docs.items():
        footer = doc.one('footer')
        disclosures = [n for n in footer.walk() if n.has_class('footer-disclosures')]
        require(len(disclosures) == 1, f'{route}: missing footer disclosures')
        paragraphs = list(disclosures[0].walk('p'))
        require(len(paragraphs) == 2 and all(12 <= word_count(n) <= 100 for n in paragraphs), f'{route}: footer must contain exactly two short disclosure paragraphs')
        text = normalized(disclosures[0].text()).casefold()
        require('independent' in text and re.search(r'not\s+sugargoo|not\s+affiliated|not\s+owned', text), f'{route}: missing independent/non-affiliated disclosure')
        require('discord' in text and re.search(r'not\s+official', text) and ('discussion' in text or 'community' in text), f'{route}: missing Discord nonofficial-support boundary')
        require('attribution' in text or 'referral' in text or 'benefit' in text, f'{route}: missing link-benefit disclosure')
        discord_links = [n for n in footer.walk('a') if n.attrs.get('href') == DISCORD]
        require(discord_links, f'{route}: footer lacks the supplied Discord destination')
        for anchor in discord_links:
            require(anchor.attrs.get('target') == '_blank' and {'noopener', 'noreferrer'} <= set(anchor.attrs.get('rel', '').split()), f'{route}: unsafe community external link')
    for path in ('/favicon.png', '/images/journal-mark.png'):
        validate_bytes(local_file(path))
    fonts = list((DIST / 'fonts').glob('*.ttf'))
    require(fonts and any('manrope' in p.name for p in fonts) and any('space-grotesk' in p.name for p in fonts), 'Missing self-hosted font families')
    for name in ('Manrope-OFL.txt', 'Space-Grotesk-OFL.txt', 'SOURCE.txt'):
        require((DIST / 'fonts' / name).is_file() and (DIST / 'fonts' / name).stat().st_size > 0, f'Missing font source/license: {name}')


def source_css_checks():
    theme = ROOT / '.vitepress' / 'theme'
    sources = {name: (theme / name).read_text(encoding='utf-8') for name in ('shell.css', 'home.css', 'DimensionLens.vue', 'Counterpoint.vue')}
    for name, text in sources.items():
        widths = [int(value) for value in re.findall(r'max-width\s*:\s*(\d+)px', text)]
        require(any(value <= 640 for value in widths) and any(640 < value <= 1100 for value in widths), f'{name}: missing mobile/tablet responsive source guards')
        require(':focus-visible' in text and 'prefers-reduced-motion' in text, f'{name}: missing focus/reduced-motion source rules')
    combined = '\n'.join(sources.values())
    require(re.search(r'minmax\(\s*0\s*,', combined) and re.search(r'flex-wrap\s*:\s*wrap', combined), 'Missing minmax(0, ...) / flex-wrap responsive safeguards')
    require(re.search(r'min-width\s*:\s*0', sources['shell.css']), 'Missing shrink-safe shell source rule')
    home_css = sources['home.css']
    require('.note-card:nth-child' not in home_css, 'Reading Room must not stagger individual cards')
    require(re.search(r'grid-template-rows\s*:\s*auto auto auto 1fr auto', home_css), 'Missing shared Reading Room content rows')
    require(home_css.count('grid-template-rows: subgrid') == 2, 'Card and text wrapper must share Reading Room rows')
    require(re.search(r'\.journal-home \.note-card\s*\{\s*display:\s*block;\s*grid-row:\s*auto;', home_css), 'Mobile cards must return to natural block flow')
    for name in ('shell.css', 'home.css'):
        require(re.search(r'min-height\s*:\s*4[4-9]px', sources[name]), f'{name}: missing touch-target source rule')
    for text in sources.values():
        for reference in re.findall(r'url\(\s*[\'\"]?([^\)\'\"]+)', text):
            require(not reference.startswith(('http:', 'https:', '//')), 'Source CSS must not fetch remote fonts/images')


def main():
    project = Project()
    for route, doc in project.docs.items():
        content_checks(doc, route, project.sources[route])
    metadata_checks(project)
    sitemap_checks(project)
    schema_checks(project)
    check_404_document(project.not_found)
    internal_count, resources = links_and_resources(project)
    product_count, campaigns = catalog_checks(project)
    footer_and_art_checks(project)
    source_css_checks()
    print(f'PASS: {len(project.routes)} source/manifest/sitemap content routes; substantive SSR, unique metadata, six visible FAQ/schema pairs, breadcrumbs and noindex 404.')
    print(f'PASS: {internal_count} actual internal anchors/fragments, {len(resources)} local resources, {product_count} compliant ProductSite anchors (counted from all eight pages plus 404).')
    print('ProductSite campaigns: ' + ', '.join(f'{name}={count}' for name, count in sorted(campaigns.items())))
    print('PASS: exact data-derived navigation/footer groups, two disclosures, four local WebP artworks, font/image bytes and responsive/accessibility source guards.')
    print('Scope: source guards do not prove exact pixel layout or visual accuracy; actual Vue behavior is checked separately by check_interactions.mjs.')


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, OSError, ValueError, KeyError, TypeError, ET.ParseError, subprocess.SubprocessError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
