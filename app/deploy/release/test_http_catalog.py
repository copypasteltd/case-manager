"""Pure catalog fixtures; no native deployment, network or permission effects."""
from copy import deepcopy
import unittest

import catalog


DEPLOYMENT = {
    'format': 1, 'hostname': '192.168.196.204', 'transport': 'intranet-http',
    'listen_address': '192.168.196.204', 'http_port': 18480, 'api_port': 18440,
    'units': ['api', 'notification', 'subscription', 'report-export'],
}


class IntranetEndpointTests(unittest.TestCase):
    def test_exact_private_origin_and_existing_upstream_keys(self):
        self.assertEqual(catalog.deployment_endpoint(DEPLOYMENT), {
            'hostname': '192.168.196.204', 'listen_address': '192.168.196.204',
            'transport': 'intranet-http', 'is_ipv4': True, 'http_port': 18480, 'api_port': 18440,
            'origin': 'http://192.168.196.204:18480', 'api_address': '127.0.0.1:18440',
            'api_addr': '127.0.0.1:18440',
        })
        self.assertIn('transport', catalog.ENDPOINT_KEYS)
        self.assertNotIn('https_port', catalog.deployment_endpoint(DEPLOYMENT))

    def test_only_rfc1918_and_loopback_ranges_are_accepted(self):
        for address in ('10.0.0.1', '10.255.255.254', '172.16.0.1', '172.31.255.254',
                        '192.168.0.1', '192.168.255.254', '127.0.0.1', '127.12.34.56'):
            with self.subTest(address=address):
                endpoint = catalog.deployment_endpoint({**DEPLOYMENT, 'hostname': address, 'listen_address': address})
                self.assertEqual(endpoint['origin'], 'http://' + address + ':18480')
                self.assertEqual(endpoint['api_address'], '127.0.0.1:18440')
        for address in ('0.0.0.0', '0.0.0.1', '8.8.8.8', '9.255.255.255', '11.0.0.1',
                        '100.64.0.1', '169.254.1.2', '172.15.255.255', '172.32.0.1',
                        '192.0.0.1', '192.0.2.1', '192.167.255.255', '192.169.0.1',
                        '198.18.0.1', '198.51.100.1', '203.0.113.1', '224.0.0.1',
                        '240.0.0.1', '255.255.255.255'):
            with self.subTest(address=address), self.assertRaises(ValueError):
                catalog.deployment_endpoint({**DEPLOYMENT, 'hostname': address, 'listen_address': address})

    def test_canonical_literal_address_and_exact_listener_are_required(self):
        for address in (None, True, 3232281796, '', '*', 'localhost', 'case.example.invalid',
                        '192.168.196.0204', '192.168.196.204 ', ' 192.168.196.204',
                        '192.168.196.204:18480', '192.168.196.204/24', '::1', '[::1]',
                        'http://192.168.196.204', '192.168.196.204;include /tmp/x',
                        '192.168.196.204\nlisten 80'):
            for key in ('hostname', 'listen_address'):
                with self.subTest(key=key, address=address), self.assertRaises(ValueError):
                    catalog.deployment_endpoint({**DEPLOYMENT, key: address})
        for change in ({'listen_address': '192.168.196.205'}, {'hostname': '127.0.0.1'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                catalog.deployment_endpoint({**DEPLOYMENT, **change})

    def test_all_http_fields_are_explicit(self):
        for key in ('hostname', 'listen_address', 'http_port', 'api_port'):
            configuration = dict(DEPLOYMENT)
            del configuration[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                catalog.deployment_endpoint(configuration)

    def test_https_port_is_forbidden_even_when_null(self):
        for value in (None, 443, 18443, False, ''):
            with self.subTest(value=value), self.assertRaises(ValueError):
                catalog.deployment_endpoint({**DEPLOYMENT, 'https_port': value})

    def test_ports_are_distinct_nonprivileged_integers(self):
        for key in ('http_port', 'api_port'):
            for value in (None, False, True, 0, -1, 22, 80, 443, 1023, 65536, '18480', 18480.0):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    catalog.deployment_endpoint({**DEPLOYMENT, key: value})
        with self.assertRaises(ValueError):
            catalog.deployment_endpoint({**DEPLOYMENT, 'api_port': 18480})
        endpoint = catalog.deployment_endpoint({**DEPLOYMENT, 'http_port': 1024, 'api_port': 65535})
        self.assertEqual(endpoint['origin'], 'http://192.168.196.204:1024')
        self.assertEqual(endpoint['api_address'], '127.0.0.1:65535')

    def test_unknown_transport_cannot_enable_cleartext(self):
        for transport in ('http', 'HTTP', 'intranet', '', None, False, [], {}):
            with self.subTest(transport=transport), self.assertRaises(ValueError):
                catalog.deployment_endpoint({**DEPLOYMENT, 'transport': transport})
        for value in (None, [], '192.168.196.204'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                catalog.deployment_endpoint(value)

    def test_input_units_and_descriptor_are_not_mutated(self):
        before = deepcopy(DEPLOYMENT)
        catalog.deployment_endpoint(DEPLOYMENT)
        catalog.nginx_http_site(DEPLOYMENT)
        self.assertEqual(DEPLOYMENT, before)


class IntranetNginxTests(unittest.TestCase):
    def test_exact_listener_and_fixed_same_origin_proxy_headers(self):
        site = catalog.nginx_http_site(DEPLOYMENT)
        self.assertEqual([line.strip() for line in site.splitlines() if line.strip().startswith('listen ')],
                         ['listen 192.168.196.204:18480;'])
        self.assertIn('server_name 192.168.196.204;', site)
        self.assertIn('proxy_pass http://127.0.0.1:18440;', site)
        self.assertIn('proxy_set_header Host 192.168.196.204:18480;', site)
        self.assertIn('proxy_set_header X-Forwarded-Proto http;', site)
        self.assertIn('proxy_set_header X-Forwarded-For $remote_addr;', site)
        for forbidden in ('ssl', 'https', ':443', ':80;', 'listen 80', 'listen 443',
                          'return 301', 'return 302', 'return 307', 'return 308',
                          'ssl_certificate', '/etc/ssl/', '$host', '$http_host'):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, site)

    def test_existing_spa_assets_maintenance_and_streaming_paths_remain(self):
        site = catalog.nginx_http_site(DEPLOYMENT)
        for required in ('root /opt/copypaste/current/web;', 'index index.html;',
                         'client_max_body_size 16m;', 'X-Content-Type-Options nosniff always;',
                         'Referrer-Policy same-origin always;', 'X-Frame-Options DENY always;',
                         'if (-f /var/lib/copypaste-release/maintenance) { return 503; }',
                         'location /assets/ {', 'alias /opt/copypaste/assets/;', 'expires 1y;',
                         'location /v1/ {', 'proxy_http_version 1.1;', 'proxy_buffering off;',
                         'proxy_read_timeout 125s;', 'location /health/ { return 404; }',
                         'add_header Cache-Control no-store;', 'try_files $uri $uri/ /index.html;'):
            with self.subTest(required=required):
                self.assertIn(required, site)

    def test_renderers_require_their_explicit_transport(self):
        with self.assertRaises(ValueError):
            catalog.nginx_site(DEPLOYMENT)
        with self.assertRaises(ValueError):
            catalog.nginx_http_site({'hostname': 'case.example.invalid'})
        invalid = {**DEPLOYMENT, 'listen_address': '0.0.0.0'}
        with self.assertRaises(ValueError):
            catalog.nginx_http_site(invalid)

    def test_rendering_binds_changes_to_the_requested_private_endpoint(self):
        changed = {**DEPLOYMENT, 'hostname': '10.20.30.40', 'listen_address': '10.20.30.40',
                   'http_port': 18481, 'api_port': 18441}
        site = catalog.nginx_http_site(changed)
        self.assertIn('listen 10.20.30.40:18481;', site)
        self.assertIn('proxy_set_header Host 10.20.30.40:18481;', site)
        self.assertIn('proxy_pass http://127.0.0.1:18441;', site)
        self.assertNotIn('192.168.196.204', site)

    def test_legacy_https_default_render_and_high_port_behavior_are_unchanged(self):
        default = catalog.nginx_site('case.example.invalid')
        self.assertEqual(default, catalog.nginx_site({'hostname': 'case.example.invalid', 'transport': 'https'}))
        self.assertTrue(default.startswith('# Reviewed CopyPaste TLS site; global nginx.conf must include conf.d/*.conf.\n'
            'server {\n    listen 80;\n    server_name case.example.invalid;\n'
            '    return 308 https://case.example.invalid$request_uri;\n}\nserver {\n    listen 443 ssl;\n'))
        self.assertIn('ssl_certificate /etc/ssl/copypaste/fullchain.pem;', default)
        self.assertIn('ssl_certificate_key /etc/ssl/copypaste/privkey.pem;', default)
        self.assertIn('proxy_set_header Host $host;', default)
        self.assertIn('proxy_set_header X-Forwarded-Proto https;', default)
        endpoint = catalog.deployment_endpoint({'hostname': 'case.example.invalid'})
        self.assertEqual(endpoint['origin'], 'https://case.example.invalid')
        self.assertEqual(endpoint['api_address'], '127.0.0.1:8080')
        self.assertFalse(endpoint['is_ipv4'])
        explicit = {'hostname': '192.168.196.204', 'listen_address': '192.168.196.204',
                    'https_port': 18443, 'api_port': 18440, 'http_port': None}
        site = catalog.nginx_site(explicit)
        self.assertIn('listen 192.168.196.204:18443 ssl;', site)
        self.assertIn('proxy_set_header Host $http_host;', site)
        self.assertNotIn('return 308', site)
        self.assertTrue(catalog.deployment_endpoint(explicit)['is_ipv4'])


class OrdinaryDatabaseDependencyTests(unittest.TestCase):
    def test_only_four_future_units_add_exact_database_after_and_requires(self):
        from unittest.mock import patch
        ordinary = {'api', 'notification', 'subscription', 'report-export'}
        self.assertEqual(catalog.DB_DEPENDENT_SERVICES, frozenset(ordinary))
        for name in catalog.SERVICES:
            with self.subTest(name=name):
                rendered = catalog.render(name)
                with patch.object(catalog, 'DB_DEPENDENT_SERVICES', frozenset()):
                    legacy = catalog.render(name)
                if name in ordinary:
                    self.assertEqual(rendered, legacy.replace('After=network-online.target\n',
                                     'After=network-online.target copypaste-db.service\n')
                                     .replace('RequiresMountsFor=/opt/copypaste /etc/copypaste\n\n',
                                     'RequiresMountsFor=/opt/copypaste /etc/copypaste\nRequires=copypaste-db.service\n'))
                else:
                    self.assertEqual(rendered, legacy)
                    self.assertNotIn('copypaste-db.service', rendered)


if __name__ == '__main__':
    unittest.main()
