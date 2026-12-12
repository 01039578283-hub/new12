"""Regression checks for the protected, six-page release transformation."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest


MODULE = runpy.run_path(str(Path(__file__).with_name('study_routes.py')))
LIVE = runpy.run_path(str(Path(__file__).with_name('verify_html.py')))
HOST = 'example.test'
DATE = '2026-12-12'


class StudyRoutesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / 'release'
        self.output.mkdir()
        self.apply = MODULE['apply_study_routes']
        self.previous_root = self.apply.__globals__['ROOT']
        self.apply.__globals__['ROOT'] = self.root
        self.addCleanup(lambda: self.apply.__globals__.__setitem__('ROOT', self.previous_root))
        self.pages = []
        for i in range(6):
            name = f'p{i}/index.html'
            original = '<main><section id="existing"><p>Existing content</p><img src="/photo.jpg" width="600" height="400"><a href="/contact/">Contact</a></section></main>'
            page = self.output / name
            page.parent.mkdir()
            page.write_text(original, encoding='utf-8')
            entry = {'file': name, 'url': f'https://{HOST}/p{i}/', 'operations': [{'kind': 'append_section', 'sectionId': 'existing', 'html': '<div><a href="/p0/">Study preparation</a><a href="/p1/">Branch details</a></div>'}]}
            entry['before'] = MODULE['digest'](original)
            entry['after'] = MODULE['digest'](MODULE['transform'](original, entry, DATE))
            self.pages.append(entry)
        sitemap = '<urlset>' + ''.join(f'<url><loc>https://{HOST}/p{i}/</loc><lastmod>2026-09-01</lastmod></url>' for i in range(6)) + '</urlset>'
        (self.output / 'sitemap.xml').write_text(sitemap, encoding='utf-8')
        after = MODULE['sitemap_update'](sitemap, {f'/p{i}/' for i in range(6)}, DATE)
        self.conf = {'host': HOST, 'date': DATE, 'targets': ['/p0/', '/p1/'], 'pages': self.pages, 'sitemap': {'before': MODULE['digest'](sitemap), 'after': MODULE['digest'](after)}}
        icon = self.output / 'assets/site-favicon.png'
        icon.parent.mkdir()
        icon.write_bytes(b'existing icon bytes')
        (self.output / '_redirects').write_text('/old /contact/ 301\n', encoding='utf-8')
        import hashlib
        self.conf['favicon'] = {'imageSHA256': hashlib.sha256(icon.read_bytes()).hexdigest(), 'redirectsBefore': MODULE['digest']('/old /contact/ 301\n'), 'redirectsAfter': MODULE['digest']('/favicon.ico /assets/site-favicon.png 301\n/old /contact/ 301\n')}
        self.write_config()

    def write_config(self):
        (self.root / 'study-routes.json').write_text(json.dumps(self.conf), encoding='utf-8')

    def files(self):
        return {p.relative_to(self.output).as_posix(): p.read_bytes() for p in self.output.rglob('*') if p.is_file()}

    def rejected_without_write(self, host=HOST):
        before = self.files()
        with self.assertRaises(ValueError):
            self.apply(self.output, host)
        self.assertEqual(before, self.files())

    def test_reviewed_change_preserves_existing_media_and_content(self):
        before = self.files()
        self.apply(self.output, HOST)
        for entry in self.pages:
            updated = (self.output / entry['file']).read_text('utf-8')
            self.assertEqual(entry['after'], MODULE['digest'](updated))
            self.assertIn('<img src="/photo.jpg" width="600" height="400">', updated)
            self.assertIn('<a href="/contact/">Contact</a>', updated)
        self.assertEqual(before.keys(), self.files().keys())

    def test_source_drift_aborts_every_write(self):
        (self.output / self.pages[-1]['file']).write_text('Changed source', encoding='utf-8')
        self.rejected_without_write()

    def test_wrong_host_aborts_every_write(self):
        self.rejected_without_write('other.test')

    def test_sitemap_drift_aborts_every_write(self):
        path = self.output / 'sitemap.xml'
        path.write_text(path.read_text('utf-8').replace('2026-09-01', '2026-09-02'), encoding='utf-8')
        self.rejected_without_write()

    def test_duplicate_source_aborts_every_write(self):
        self.conf['pages'][-1] = self.conf['pages'][0]
        self.write_config()
        self.rejected_without_write()

    def test_media_addition_is_rejected(self):
        self.pages[0]['operations'][0]['html'] = '<img src="/new.jpg">'
        self.write_config()
        self.rejected_without_write()

    def test_unreviewed_destination_is_rejected_even_with_updated_hash(self):
        entry = self.pages[0]
        entry['operations'][0]['html'] = '<a href="/unrelated/">Unrelated</a>'
        original = (self.output / entry['file']).read_text('utf-8')
        entry['after'] = MODULE['digest'](MODULE['transform'](original, entry, DATE))
        self.write_config()
        self.rejected_without_write()

    def test_cannot_apply_twice(self):
        self.apply(self.output, HOST)
        self.rejected_without_write()

    def test_changed_icon_aborts_every_write(self):
        (self.output / 'assets/site-favicon.png').write_bytes(b'different icon')
        self.rejected_without_write()

    def test_missing_redirect_file_gets_only_the_reviewed_icon_rule(self):
        (self.output / '_redirects').unlink()
        self.conf['favicon']['redirectsBefore'] = MODULE['digest']('')
        self.conf['favicon']['redirectsAfter'] = MODULE['digest']('/favicon.ico /assets/site-favicon.png 301\n')
        self.write_config()
        self.apply(self.output, HOST)
        self.assertEqual('/favicon.ico /assets/site-favicon.png 301\n', (self.output / '_redirects').read_text('utf-8'))

    def test_only_existing_page_modification_dates_are_updated(self):
        data = {'@graph': [
            {'@type': 'WebPage', 'dateModified': '2026-09-01', 'name': 'Existing title'},
            {'@type': 'ImageObject', 'dateModified': '2026-08-01'},
            {'@type': 'Organization', 'name': 'Existing organization'},
            {'@type': None, 'name': 'Untyped value'}]}
        text = '<script type="application/ld+json">' + json.dumps(data) + '</script>'
        updated = MODULE['transform'](text, {'operations': []}, DATE)
        import re
        result = json.loads(re.search(r'<script[^>]*>(.*?)</script>', updated)[1])
        self.assertEqual(result['@graph'][0]['dateModified'], DATE)
        self.assertEqual(result['@graph'][0]['name'], 'Existing title')
        self.assertEqual(result['@graph'][1]['dateModified'], '2026-08-01')
        self.assertNotIn('dateModified', result['@graph'][2])


class LiveHTMLTests(unittest.TestCase):
    source = b'<main>Original content</main><script src="/tracker.js"></script></body></html>'
    beacon = b'<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js/version" data-cf-beacon=\'{"version":"2024.11.0","token":"public-beacon-id"}\' crossorigin="anonymous"></script>\n'

    def test_exact_response_without_beacon(self):
        self.assertTrue(LIVE['matches_build'](self.source, self.source))

    def test_only_automatic_tail_beacon_is_ignored(self):
        live = self.source.replace(b'</body>', self.beacon + b'</body>')
        self.assertTrue(LIVE['matches_build'](self.source, live))

    def test_real_body_change_is_still_rejected(self):
        live = self.source.replace(b'Original content', b'Different content').replace(b'</body>', self.beacon + b'</body>')
        self.assertFalse(LIVE['matches_build'](self.source, live))

    def test_existing_tracker_change_is_still_rejected(self):
        self.assertFalse(LIVE['matches_build'](self.source, self.source.replace(b'/tracker.js', b'/other.js')))

    def test_same_beacon_elsewhere_is_not_ignored(self):
        self.assertFalse(LIVE['matches_build'](self.source, self.beacon + self.source))

    def test_unexpected_event_attribute_is_not_ignored(self):
        unsafe = self.beacon.replace(b'type="module"', b'type="module" onload="changed()"')
        with self.assertRaises(ValueError):
            LIVE['matches_build'](self.source, self.source.replace(b'</body>', unsafe + b'</body>'))


if __name__ == '__main__':
    unittest.main()
