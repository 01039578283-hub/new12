"""Compare deployed HTML while identifying Cloudflare's automatic beacon only."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys


BEACON = re.compile(
    rb'<script\b(?=[^>]*\bdata-cf-beacon=)'
    rb'(?=[^>]*\bsrc=["\']https://static\.cloudflareinsights\.com/beacon\.min\.js(?:/[^"\']*)?["\'])'
    rb'[^>]*>\s*</script>\n?(?=</body>)')


class BeaconAttributes(HTMLParser):
    def handle_starttag(self, tag, attrs):
        allowed = {'type', 'src', 'integrity', 'data-cf-beacon', 'crossorigin', 'defer', 'async'}
        if tag != 'script' or set(k for k, _ in attrs) - allowed:
            raise ValueError('Unexpected attribute in an edge-injected script')
        values = dict(attrs)
        if not isinstance(json.loads(values['data-cf-beacon']), dict):
            raise ValueError('Unexpected beacon configuration')


def normalize_live_html(content):
    content = content.replace(b'\r\n', b'\n')

    def remove(match):
        BeaconAttributes().feed(match[0].decode('utf-8'))
        return b''

    return BEACON.sub(remove, content)


def matches_build(expected, live):
    return expected.replace(b'\r\n', b'\n') == normalize_live_html(live)


if __name__ == '__main__':
    expected, live = (Path(name).read_bytes() for name in sys.argv[1:3])
    if not matches_build(expected, live):
        sys.exit('The operating HTML differs from the verified build.')
    print('The operating HTML matches this build; only an automatic Cloudflare beacon, if present, was identified separately.')
