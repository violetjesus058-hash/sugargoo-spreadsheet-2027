#!/usr/bin/env python3
"""Exercise built output through a finite, real ThreadingHTTPServer.

This is a local deployment-contract test, not a resident service or proof of a
remote host's configuration. Only known routes and explicit public/_redirects
aliases resolve to pages. Unknown paths never receive a SPA/index fallback.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import xml.etree.ElementTree as ET

# Avoid writing import caches as a side effect of an acceptance run.
sys.dont_write_bytecode = True
from check_site import (  # noqa: E402
    DIST, DOMAIN, Document, Project, check_404_document, content_checks,
    forbidden_path, links_and_resources, normalized, output_path, require,
    validate_bytes,
)

MIME = {
    '.html': 'text/html; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.xml': 'application/xml; charset=utf-8',
    '.txt': 'text/plain; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.mjs': 'application/javascript; charset=utf-8',
    '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff': 'font/woff', '.woff2': 'font/woff2',
    '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
    '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.ico': 'image/x-icon',
}


def content_type(path):
    return MIME.get(path.suffix.lower(), mimetypes.guess_type(path.name)[0] or 'application/octet-stream')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def handler_for(project):
    missing = project.not_found_html.encode('utf-8')

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        server_version = 'JournalAcceptance/1.0'
        sys_version = ''

        def log_message(self, format, *args):
            pass

        def do_GET(self):
            self.respond(head=False)

        def do_HEAD(self):
            self.respond(head=True)

        def send_body(self, status, body, mime='text/html; charset=utf-8', head=False, headers=None):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
            self.send_header('Connection', 'close')
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if not head:
                self.wfile.write(body)
            self.close_connection = True

        def not_found(self, head=False):
            self.send_body(404, missing, head=head, headers={'X-Robots-Tag': 'noindex, follow'})

        def respond(self, head=False):
            request = urlsplit(self.path)
            path = unquote(request.path)
            # Do not normalize traversal into an otherwise valid public path.
            if '\x00' in path or '\\' in path or '..' in path.split('/') or forbidden_path(path):
                self.not_found(head)
                return
            if path in project.redirects:
                destination, status = project.redirects[path]
                if request.query:
                    destination += '?' + request.query
                self.send_body(status, b'', head=head, headers={'Location': destination})
                return
            if path in project.routes:
                file = output_path(path)
            else:
                # Raw HTML files are not a generic fallback; only the known clean
                # routes above and their documented aliases are accessible pages.
                file = (DIST / path.lstrip('/')).resolve()
                if (not path.startswith('/') or path.startswith('//') or path.endswith('/') or
                        '//' in path or
                        any(part.startswith('.') for part in path.strip('/').split('/')) or
                        file.suffix.lower() in {'.html', '.md'} or
                        not file.is_relative_to(DIST.resolve()) or not file.is_file()):
                    self.not_found(head)
                    return
            self.send_body(200, file.read_bytes(), content_type(file), head=head)

    return Handler


class Client:
    def __init__(self, base):
        self.base = base
        # Never send loopback tests through an environment-configured HTTP proxy.
        self.opener = build_opener(ProxyHandler({}), NoRedirect())
        self.requests = 0

    def get(self, path, agent='JournalAcceptance/1.0', method='GET'):
        require(path.startswith('/') and not path.startswith('//'), f'Unsafe test URL {path}')
        request = Request(self.base + path, headers={'User-Agent': agent, 'Accept': '*/*', 'Accept-Encoding': 'identity'}, method=method)
        try:
            response = self.opener.open(request, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            body = response.read()
            headers = response.headers
            status = response.status
        self.requests += 1
        if method != 'HEAD':
            require(headers.get('Content-Length') == str(len(body)), f'{path}: incorrect Content-Length')
        return status, headers, body

    def follow_known(self, alias, project):
        current = alias
        for _ in range(3):
            status, headers, body = self.get(current)
            if status not in {301, 302, 303, 307, 308}:
                return current, status, headers, body
            request = urlsplit(current)
            require(request.path in project.redirects, f'Undocumented redirect from {current}')
            destination, expected_status = project.redirects[request.path]
            expected = destination + ('?' + request.query if request.query else '')
            require(status == expected_status and headers.get('Location') == expected, f'{current}: wrong canonical redirect')
            require(urlsplit(expected).netloc == '', f'{current}: redirect unexpectedly leaves local origin')
            current = expected
        raise AssertionError(f'Redirect loop at {alias}')


def assert_mime(headers, expected, label):
    require(headers.get_content_type() == expected, f'{label}: MIME {headers.get("Content-Type")!r}, expected {expected}')
    require(headers.get('X-Content-Type-Options') == 'nosniff', f'{label}: missing nosniff response header')


def verify_routes(client, project):
    for route in sorted(project.routes):
        status, headers, body = client.get(route)
        require(status == 200, f'{route}: expected raw HTTP 200, got {status}')
        assert_mime(headers, 'text/html', route)
        require(body == project.html[route].encode('utf-8'), f'{route}: server did not return its own built HTML')
        doc = Document(body.decode('utf-8'), 'HTTP ' + route)
        require(normalized(doc.one('title').text()) == project.sources[route]['title'], f'{route}: wrong raw HTTP title')
        require(doc.one('meta', name='description').attrs.get('content') == project.sources[route]['description'], f'{route}: wrong raw HTTP description')
        require(doc.one('link', rel='canonical').attrs.get('href') == DOMAIN + route, f'{route}: wrong HTTP canonical')
        content_checks(doc, route, project.sources[route])
        status_head, head_headers, empty = client.get(route, method='HEAD')
        require(status_head == 200 and not empty and head_headers.get('Content-Length') == str(len(body)), f'{route}: invalid HEAD response')
    sample = '/notes/material'
    agents = (
        'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
        'facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)',
        'Twitterbot/1.0',
    )
    for agent in agents:
        status, headers, body = client.get(sample, agent=agent)
        require(status == 200 and body == project.html[sample].encode('utf-8'), f'{sample}: bot/social agent received a different/empty document: {agent}')
        assert_mime(headers, 'text/html', sample + ' bot')
        doc = Document(body.decode('utf-8'), sample + ' bot')
        content_checks(doc, sample, project.sources[sample])
        for name, attr in (('og:title', 'property'), ('og:description', 'property'), ('og:url', 'property'), ('twitter:title', 'name'), ('twitter:description', 'name')):
            require(doc.one('meta', **{attr: name}).attrs.get('content'), f'{sample}: missing raw HTTP social metadata {name}')


def verify_redirects(client, project):
    for alias, (canonical, status_expected) in sorted(project.redirects.items()):
        status, headers, body = client.get(alias)
        require(status == status_expected and headers.get('Location') == canonical, f'{alias}: missing explicit public canonical redirect')
        require(not body, f'{alias}: alias should redirect, not serve a second indexable HTML page')
        final, status, headers, body = client.follow_known(alias, project)
        require(final == canonical and status == 200 and body == project.html[canonical].encode('utf-8'), f'{alias}: failed known clean-URL resolution')
    final, status, _headers, body = client.follow_known('/notes/material.html?reading=1', project)
    require(final == '/notes/material?reading=1' and status == 200 and body == project.html['/notes/material'].encode('utf-8'), 'Canonical mapping should preserve ordinary query strings')


def verify_assets(client, project):
    _, resources = links_and_resources(project)
    resources.update({'/manus-routes.json', '/sitemap.xml', '/robots.txt', '/favicon.png', '/images/journal-mark.png'})
    for resource in sorted(resources):
        path = DIST / resource.lstrip('/')
        status, headers, body = client.get(resource)
        require(status == 200 and (body or resource == '/vp-icons.css') and body == path.read_bytes(), f'{resource}: missing/empty/incorrect raw HTTP resource')
        expected_mime = content_type(path).split(';', 1)[0]
        assert_mime(headers, expected_mime, resource)
        if path.suffix.lower() in {'.ttf', '.otf', '.woff', '.woff2', '.png', '.webp', '.svg', '.jpg', '.jpeg', '.ico'}:
            validate_bytes(path)
        if resource == '/manus-routes.json':
            require(headers.get_content_type() == 'application/json' and json.loads(body) == project.manifest, 'HTTP manifest MIME/content must exactly match public source')
        elif resource == '/sitemap.xml':
            root = ET.fromstring(body)
            urls = [node.text for node in root.iter() if node.tag.rsplit('}', 1)[-1] == 'loc']
            require(len(urls) == len(set(urls)) == 8 and set(urls) == {DOMAIN + route for route in project.routes}, 'HTTP sitemap route set differs from canonical content routes')
        elif resource == '/robots.txt':
            require(re.findall(r'^Sitemap:\s*(\S+)\s*$', body.decode('utf-8'), re.M | re.I) == [DOMAIN + '/sitemap.xml'], 'HTTP robots has the wrong sitemap')
    return len(resources)


def verify_missing(client, project):
    paths = (
        '/does-not-exist', '/does-not-exist/', '/does-not-exist.html',
        '/notes/does-not-exist', '/notes/does-not-exist/', '/notes/does-not-exist.html',
        '/notes/material/does-not-exist', '/404', '/404.html',
        '/README', '/README.html', '/plan', '/plan.html', '/plan.md',
        '/TODO', '/TODO.html', '/research-notes', '/research-notes.html',
        '/ASSET-SOURCES.html', '/scripts/check_site.py', '/.vitepress/config.mjs',
        '/assets/missing.js', '/images/missing.webp', '/fonts/missing.ttf',
        '/manus-routes.json/', '/images/journal-mark.png/',
        '/%2e%2e/plan.md',
    )
    built = project.not_found_html.encode('utf-8')
    for path in paths:
        status, headers, body = client.get(path)
        require(status == 404, f'{path}: unknown/internal route must be a true HTTP 404, not {status}')
        require(not headers.get('Location'), f'{path}: unknown/internal route was redirected')
        assert_mime(headers, 'text/html', path)
        require(body == built and body != project.html['/'].encode('utf-8'), f'{path}: expected the built 404, never SPA/index fallback')
        require('noindex' in headers.get('X-Robots-Tag', '').lower(), f'{path}: missing noindex response directive')
        check_404_document(Document(body.decode('utf-8'), 'HTTP ' + path))
    # No script engine is involved: check both the ordinary SSR message and the
    # actual <noscript> fallback in the same raw response a no-JS client receives.
    status, headers, body = client.get('/notes/no-script-missing', agent='JournalAcceptance-NoScript/1.0')
    require(status == 404 and body == built, 'No-script missing page did not return built 404')
    check_404_document(Document(body.decode('utf-8'), 'no-script HTTP 404'))
    status, headers, body = client.get('/notes/does-not-exist', method='HEAD')
    require(status == 404 and not body and headers.get('Content-Length') == str(len(built)) and 'noindex' in headers.get('X-Robots-Tag', ''), 'Missing-page HEAD must preserve true404/noindex without a body')
    return len(paths) + 2


def main():
    # This checker needs only source/manifest, not a second Node data import.
    project = Project(theme_data=False)
    check_404_document(project.not_found)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(project))
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, name='finite-site-http-check', daemon=True)
    started = False
    try:
        thread.start()
        started = True
        address, port = server.server_address[:2]
        client = Client(f'http://{address}:{port}')
        verify_routes(client, project)
        verify_redirects(client, project)
        resource_count = verify_assets(client, project)
        missing_count = verify_missing(client, project)
        print(f'PASS: real loopback HTTP; {len(project.routes)} raw 200 content routes, HEAD, Googlebot/Facebook/Twitter SSR samples, {len(project.redirects)} explicit canonical mappings.')
        print(f'PASS: {resource_count} exact-byte resources with correct MIME (only the unused framework icon CSS may be empty), exact JSON manifest/sitemap/robots, and {missing_count} true404/no-script/HEAD probes.')
        print(f'Completed {client.requests} HTTP requests. This finite local server is shut down on success or failure; remote-host behavior is not asserted.')
    finally:
        if started:
            server.shutdown()
        server.server_close()
        if started:
            thread.join(timeout=5)
            require(not thread.is_alive(), 'Finite HTTP server thread did not stop')


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, OSError, ValueError, KeyError, TypeError, ET.ParseError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)
