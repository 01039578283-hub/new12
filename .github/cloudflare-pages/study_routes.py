"""Add reviewed, contextual HTML routes without rewriting existing page content."""
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent


def digest(text):
    return hashlib.sha256(text.replace('\r\n', '\n').encode('utf-8')).hexdigest()


class Elements(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.lines = [0]
        for match in re.finditer('\n', text):
            self.lines.append(match.end())
        self.stack = {'section': [], 'a': []}
        self.nodes = []
        self.feed(text)

    def position(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag in self.stack:
            start = self.position()
            self.stack[tag].append({'tag': tag, 'attrs': dict(attrs), 'start': start,
                                    'openEnd': start + len(self.get_starttag_text())})

    def handle_endtag(self, tag):
        if tag in self.stack and self.stack[tag]:
            node = self.stack[tag].pop()
            node['closeStart'] = self.position()
            node['end'] = self.text.index('>', node['closeStart']) + 1
            self.nodes.append(node)


def transform(text, entry, date):
    for operation in entry['operations']:
        nodes = Elements(text).nodes
        if operation['kind'] == 'append_section':
            found = [n for n in nodes if n['tag'] == 'section' and n['attrs'].get('id') == operation['sectionId']]
            if len(found) != 1:
                raise ValueError(f"Expected one existing section in {entry['file']}")
            fragment = operation['html']
            if re.search(r'<(?:img|source|script|style|iframe|h1|section)\b', fragment, re.I):
                raise ValueError('A navigation addition must not add media, scripts or another section.')
            point = found[0]['closeStart']
            text = text[:point] + '\n' + fragment + '\n' + text[point:]
        elif operation['kind'] == 'anchor_label':
            found = [n for n in nodes if n['tag'] == 'a' and n['attrs'].get('href') == operation['href']]
            if len(found) != 1:
                raise ValueError(f"Expected one existing destination in {entry['file']}")
            node = found[0]
            text = text[:node['openEnd']] + operation['html'] + text[node['closeStart']:]
        else:
            raise ValueError('Unreviewed navigation operation')

    def update_script(match):
        data = json.loads(match[2])
        changed = False

        def walk(value):
            nonlocal changed
            if isinstance(value, list):
                for item in value:
                    walk(item)
            elif isinstance(value, dict):
                types = value.get('@type') or []
                types = [types] if isinstance(types, str) else types
                if set(types) & {'WebPage', 'CollectionPage', 'Article'} and 'dateModified' in value:
                    if value['dateModified'] != date:
                        value['dateModified'] = date
                        changed = True
                for item in value.values():
                    walk(item)

        walk(data)
        if not changed:
            return match[0]
        encoded = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
        return match[1] + encoded + match[3]

    return re.sub(r'(<script\b(?=[^>]*\btype=["\']application/ld\+json["\'])[^>]*>)([\s\S]*?)(</script>)', update_script, text, flags=re.I)


def sitemap_update(text, routes, date):
    changed = set()

    def update(match):
        row = match[0]
        loc = re.search(r'<loc>([^<]+)</loc>', row)
        route = unquote(urlsplit(unescape(loc[1])).path) if loc else None
        if route not in routes:
            return row
        if len(re.findall(r'<lastmod>[^<]*</lastmod>', row)) != 1:
            raise ValueError(f'Expected one modification date for {route}')
        changed.add(route)
        return re.sub(r'<lastmod>[^<]*</lastmod>', '<lastmod>' + date + '</lastmod>', row)

    updated = re.sub(r'<url\b[^>]*>[\s\S]*?</url>', update, text)
    if changed != routes:
        raise ValueError('A changed page is missing from the existing sitemap.')
    return updated


def apply_study_routes(output, host):
    conf = json.loads((ROOT / 'study-routes.json').read_text(encoding='utf-8'))
    if conf['host'] != host or len(conf['pages']) != 6 or len({p['file'] for p in conf['pages']}) != 6:
        raise ValueError('Unexpected study-navigation scope')
    targets = set(conf['targets'])
    if len(targets) != 2:
        raise ValueError('Expected the two reviewed study destinations')
    sitemap = output / 'sitemap.xml'
    original_map = sitemap.read_text(encoding='utf-8')
    locations = {unquote(urlsplit(n.text).path) for n in ET.fromstring(original_map).findall('{*}url/{*}loc')}
    if not targets <= locations:
        raise ValueError('Navigation destinations must be existing sitemap pages.')
    changes = {}
    for entry in conf['pages']:
        route = unquote(urlsplit(entry['url']).path)
        name = route.lstrip('/') + 'index.html'
        if urlsplit(entry['url']).hostname != host or name != entry['file'] or route not in locations:
            raise ValueError('Unexpected source route')
        page = (output / name).resolve()
        if not page.is_relative_to(output.resolve()):
            raise ValueError('Navigation target is outside the release.')
        original = page.read_text(encoding='utf-8')
        if digest(original) != entry['before']:
            raise ValueError(f"Unreviewed navigation input: {name}")
        updated = transform(original, entry, conf['date'])
        if digest(updated) != entry['after']:
            raise ValueError(f"Unreviewed navigation output: {name}")
        for pattern in [r'<(?:img|source)\b[^>]*>', r'<iframe\b[^>]*>']:
            if re.findall(pattern, original) != re.findall(pattern, updated):
                raise ValueError(f'Media changed in {name}')
        old_links = [n['attrs'].get('href') for n in Elements(original).nodes if n['tag'] == 'a']
        new_links = [n['attrs'].get('href') for n in Elements(updated).nodes if n['tag'] == 'a']
        for href in set(old_links):
            if new_links.count(href) < old_links.count(href):
                raise ValueError(f'Existing link removed in {name}')
        for href in set(new_links) - set(old_links):
            if unquote(urlsplit(href).path) not in targets:
                raise ValueError(f'Unexpected navigation destination in {name}')
        changes[page] = updated
    routes = {unquote(urlsplit(p['url']).path) for p in conf['pages']}
    updated_map = sitemap_update(original_map, routes, conf['date'])
    if digest(original_map) != conf['sitemap']['before'] or digest(updated_map) != conf['sitemap']['after']:
        raise ValueError('Unreviewed sitemap change')

    # Google recorded requests to this conventional icon URL. Reuse the
    # existing, unchanged site icon instead of creating a second image file.
    icon = output / 'assets/site-favicon.png'
    redirects = output / '_redirects'
    if hashlib.sha256(icon.read_bytes()).hexdigest() != conf['favicon']['imageSHA256']:
        raise ValueError('Unreviewed favicon source')
    original_redirects = redirects.read_text(encoding='utf-8') if redirects.exists() else ''
    if re.search(r'^/favicon\.ico\s', original_redirects, re.M):
        raise ValueError('An existing favicon rule requires review')
    updated_redirects = '/favicon.ico /assets/site-favicon.png 301\n' + original_redirects
    if (digest(original_redirects) != conf['favicon']['redirectsBefore']
            or digest(updated_redirects) != conf['favicon']['redirectsAfter']):
        raise ValueError('Unreviewed favicon redirect change')
    changes[redirects] = updated_redirects
    for page, updated in changes.items():
        page.write_text(updated, encoding='utf-8', newline='\n')
    sitemap.write_text(updated_map, encoding='utf-8', newline='\n')
    print(f"Verified contextual study links on {len(conf['pages'])} existing pages; original URLs and media preserved; conventional favicon URL repaired.")
