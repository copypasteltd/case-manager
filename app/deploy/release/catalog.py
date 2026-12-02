"""Fixed service commands and identities; operator input cannot add executables."""
import ipaddress
import re

RELEASE_TOOLS = ('bundle.py', 'catalog.py', 'controller.py', 'telegram_config.py', 'broker_service.py', 'pg_native.py')
ENDPOINT_KEYS = ('listen_address', 'https_port', 'api_port', 'http_port', 'transport')
INTRANET_NETWORKS = tuple(ipaddress.IPv4Network(value) for value in (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8'))


def _intranet_endpoint(value):
    """Explicit cleartext transport is confined to one literal private IPv4."""
    if 'https_port' in value:
        raise ValueError('Intranet HTTP cannot configure an HTTPS port.')
    hostname = value.get('hostname')
    listen = value.get('listen_address')
    for address in (hostname, listen):
        if not isinstance(address, str):
            raise ValueError('Intranet HTTP requires explicit private IPv4 hostname and listen address.')
        try:
            parsed = ipaddress.IPv4Address(address)
        except ipaddress.AddressValueError as error:
            raise ValueError('Intranet HTTP requires canonical RFC1918 or loopback IPv4 addresses.') from error
        # is_private also accepts reserved/documentation space; use only these
        # exact RFC1918 and loopback ranges, never unspecified or link-local.
        if str(parsed) != address or not any(parsed in network for network in INTRANET_NETWORKS):
            raise ValueError('Intranet HTTP requires canonical RFC1918 or loopback IPv4 addresses.')
    if hostname != listen:
        raise ValueError('Intranet HTTP hostname must equal its exact listen address.')
    http, api = value.get('http_port'), value.get('api_port')
    if any(type(port) is not int or not 1024 <= port <= 65535 for port in (http, api)):
        raise ValueError('Intranet HTTP requires explicit nonprivileged HTTP and API ports.')
    if http == api:
        raise ValueError('Intranet HTTP and API ports must differ.')
    upstream = '127.0.0.1:' + str(api)
    return {'hostname': hostname, 'listen_address': listen, 'transport': 'intranet-http', 'is_ipv4': True,
            'http_port': http, 'api_port': api, 'origin': 'http://' + hostname + ':' + str(http),
            'api_address': upstream, 'api_addr': upstream}


def deployment_endpoint(value):
    """One explicit origin and loopback upstream; legacy HTTPS defaults stay.

    Cleartext requires the explicit intranet-http private-address policy.
    HTTPS certificate trust and exact DNS/IP SAN requirements are unchanged.
    """
    if not isinstance(value, dict):
        raise ValueError('Deployment endpoint configuration must be an object.')
    transport = value.get('transport', 'https')
    if transport == 'intranet-http':
        return _intranet_endpoint(value)
    if transport != 'https':
        raise ValueError('Deployment transport must be https or explicit intranet-http.')
    hostname = value['hostname']
    is_ipv4 = False
    if not isinstance(hostname, str) or len(hostname) > 253:
        raise ValueError('One DNS hostname or canonical IPv4 address is required.')
    try:
        address = ipaddress.IPv4Address(hostname)
    except ipaddress.AddressValueError:
        if not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', hostname):
            raise ValueError('One DNS hostname or canonical IPv4 address is required.')
    else:
        is_ipv4 = True
        if str(address) != hostname or address.is_unspecified or address.is_multicast or int(address) == 0xffffffff:
            raise ValueError('One explicit unicast IPv4 address is required.')
    listen = value.get('listen_address')
    if listen is not None:
        if not isinstance(listen, str):
            raise ValueError('Listen address must be one canonical IPv4 address.')
        try:
            address = ipaddress.IPv4Address(listen)
        except ipaddress.AddressValueError as error:
            raise ValueError('Listen address must be one canonical IPv4 address.') from error
        if str(address) != listen or address.is_unspecified or address.is_multicast or int(address) == 0xffffffff:
            raise ValueError('Listen address must be one explicit unicast IPv4 address.')
    https, api = value.get('https_port', 443), value.get('api_port', 8080)
    http = value.get('http_port', 80 if listen is None and https == 443 else None)
    for port, legacy in ((https, 443), (api, 8080), (http, 80)):
        if port is None and legacy == 80:
            continue
        if type(port) is not int or not (port == legacy or 1024 <= port <= 65535):
            raise ValueError('Use an explicit nonprivileged port or its legacy default.')
    ports = [p for p in (https, api, http) if p is not None]
    if len(ports) != len(set(ports)):
        raise ValueError('HTTPS, API and optional HTTP ports must differ.')
    return {'hostname': hostname, 'listen_address': listen, 'transport': transport, 'is_ipv4': is_ipv4,
            'https_port': https, 'api_port': api, 'http_port': http,
            'origin': 'https://' + hostname + (':' + str(https) if https != 443 else ''),
            'api_address': '127.0.0.1:' + str(api), 'api_addr': '127.0.0.1:' + str(api)}

DB_DEPENDENT_SERVICES = frozenset(('api', 'notification', 'subscription', 'report-export'))

SERVICES = {
    'agent-native': ('root', None, None),
    'api': ('copypaste-api', 'api', 'api.env'),
    'notification': ('copypaste-notification', 'worker-notification', 'notification.env'),
    'subscription': ('copypaste-subscription', 'worker-subscription', 'subscription.env'),
    'report-export': ('copypaste-report', 'worker-report-export', 'report-export.env'),
    'project-template': ('copypaste-template', 'worker-project-template', 'project-template.env'),
    'file-text': ('copypaste-text', 'worker-file-text', 'file-text.env'),
    'original-cleanup': ('copypaste-retire', 'worker-original-cleanup', 'original-cleanup.env'),
    'original-observation': ('copypaste-observer', 'worker-original-observation', 'original-observation.env'),
    'multipart-cleanup': ('copypaste-cleanup', 'worker-multipart-cleanup', 'multipart-cleanup.env'),
    'upload': ('copypaste-upload', 'worker-upload', 'upload.env'),
    **{f'{mode}-{size}': (f'copypaste-{mode}', f'worker-{mode}-{size}', f'{mode}.env')
       for mode in ('verify', 'promote', 'replica', 'restore') for size in ('small', 'large')},
    'status-bridge': ('copypaste-status', None, None),
    'telegram': ('copypaste-telegram', 'worker-telegram', 'telegram.env'),
    'telegram-delivery': ('copypaste-delivery', 'worker-telegram-delivery', 'telegram-delivery.env'),
    'notification-telegram': ('copypaste-notice-tg', 'worker-notification-telegram', 'notification-telegram.env'),
    'agent': ('copypaste-agent', 'worker-agent', 'agent.env'),
    'agent-reconcile': ('copypaste-agent', 'worker-agent-reconcile', 'agent.env'),
}

# API ingress deliberately accepts an explicit empty JSON array when disabled.
# File names and environment keys are fixed; plain environment files cannot
# override either credential source or introduce inline provider JSON.
TELEGRAM_CREDENTIALS = {
    'api': ('CP_TELEGRAM_INGRESS', 'telegram-ingress.json'),
    'telegram': ('CP_TELEGRAM_DISPATCH_BOTS', 'telegram-dispatch.json'),
    'telegram-delivery': ('CP_TELEGRAM_DELIVERY_BOTS', 'telegram-delivery.json'),
    'notification-telegram': ('CP_TELEGRAM_DELIVERY_BOTS', 'telegram-delivery.json'),
}


def unit(name):
    if name not in SERVICES:
        raise ValueError('Unknown service.')
    return 'copypaste-release-' + name + '.service'


def render(name):
    user, command, env_file = SERVICES[name]
    dependencies = (' copypaste-db.service' if name in DB_DEPENDENT_SERVICES else
                    ' copypaste-release-agent-native.service' if name in ('agent', 'agent-reconcile') else '')
    start = '/opt/copypaste/current/bin/platform ' + command if command else (
        '/usr/bin/python3 -I -B /usr/local/lib/copypaste-release/broker_service.py serve' if name == 'agent-native'
        else '/opt/copypaste/current/bin/status-bridge --config %d/status-bridge.json')
    settings = f'EnvironmentFile=/etc/copypaste/active/{env_file}\n' if env_file else ''
    if name in TELEGRAM_CREDENTIALS:
        key, filename = TELEGRAM_CREDENTIALS[name]
        settings += f'LoadCredential={filename}:/etc/copypaste/active/{filename}\nEnvironment={key}_FILE=%d/{filename}\n'
    if name == 'status-bridge':
        settings += 'LoadCredential=status-bridge.json:/etc/copypaste/active/status-bridge.json\n'
    settings += ('ExecStartPre=/usr/bin/python3 -I -B /usr/local/lib/copypaste-release/broker_service.py check\n'
                 if name == 'agent-native' else '')
    if name == 'agent-native':
        settings += 'StateDirectoryMode=0750\n'
    state = 'copypaste/agent-native' if name == 'agent-native' else 'copypaste-' + name
    writable = '/var/lib/copypaste/agent-native /var/lib/copypaste/agent-work' if name == 'agent-native' else '/var/lib/' + state
    return f'''# Generated from the fixed release catalog; install only after operator review.
[Unit]
Description=CopyPaste release {name}
After=network-online.target{dependencies}
Wants=network-online.target
RequiresMountsFor=/opt/copypaste /etc/copypaste
{'Requires=' + dependencies.strip() if dependencies else ''}
[Service]
Type=simple
User={user}
Group={user}
WorkingDirectory=/opt/copypaste/current/runtime/app
{settings}ExecStart={start}
Restart=on-failure
RestartSec=10
TimeoutStopSec=45
KillMode=control-group
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectKernelLogs=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
LockPersonality=true
StateDirectory={state}
CacheDirectory=copypaste-{name}
ReadWritePaths={writable} /var/cache/copypaste-{name}
LimitCORE=0
UMask=0077
[Install]
WantedBy=multi-user.target
'''


def nginx_site(configuration):
    value = deployment_endpoint({'hostname': configuration} if isinstance(configuration, str) else configuration)
    if value['transport'] != 'https':
        raise ValueError('Use the explicit intranet HTTP site renderer for intranet-http.')
    hostname, origin = value['hostname'], value['origin']
    listen = value['listen_address'] + ':' if value['listen_address'] else ''
    redirect = (f'server {{\n    listen {listen}{value["http_port"]};\n    server_name {hostname};\n'
                f'    return 308 {origin}$request_uri;\n}}\n') if value['http_port'] is not None else ''
    upstream = value['api_address']
    host_header = '$host' if value['https_port'] == 443 else '$http_host'
    return f'''# Reviewed CopyPaste TLS site; global nginx.conf must include conf.d/*.conf.
{redirect}server {{
    listen {listen}{value['https_port']} ssl;
    server_name {hostname};
    ssl_certificate /etc/ssl/copypaste/fullchain.pem;
    ssl_certificate_key /etc/ssl/copypaste/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    root /opt/copypaste/current/web;
    index index.html;
    client_max_body_size 16m;
    add_header X-Content-Type-Options nosniff always;
    add_header Referrer-Policy same-origin always;
    add_header X-Frame-Options DENY always;
    if (-f /var/lib/copypaste-release/maintenance) {{ return 503; }}
    location /assets/ {{
        alias /opt/copypaste/assets/;
        gzip_static on;
        gzip_vary on;
        expires 1y;
    }}
    location /v1/ {{
        proxy_pass http://{upstream};
        proxy_http_version 1.1;
        proxy_set_header Host {host_header};
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_buffering off;
        proxy_read_timeout 125s;
    }}
    location /health/ {{ return 404; }}
    location / {{
        add_header Cache-Control no-store;
        try_files $uri $uri/ /index.html;
    }}
}}
'''


def nginx_http_site(configuration):
    """Render only the explicit private HTTP origin, without TLS or redirects."""
    value = deployment_endpoint(configuration)
    if value['transport'] != 'intranet-http':
        raise ValueError('The intranet HTTP site requires explicit intranet-http transport.')
    authority = value['hostname'] + ':' + str(value['http_port'])
    return f'''# Reviewed CopyPaste intranet HTTP site; global nginx.conf must include conf.d/*.conf.
server {{
    listen {value['listen_address']}:{value['http_port']};
    server_name {value['hostname']};
    root /opt/copypaste/current/web;
    index index.html;
    client_max_body_size 16m;
    add_header X-Content-Type-Options nosniff always;
    add_header Referrer-Policy same-origin always;
    add_header X-Frame-Options DENY always;
    if (-f /var/lib/copypaste-release/maintenance) {{ return 503; }}
    location /assets/ {{
        alias /opt/copypaste/assets/;
        gzip_static on;
        gzip_vary on;
        expires 1y;
    }}
    location /v1/ {{
        proxy_pass http://{value['api_address']};
        proxy_http_version 1.1;
        proxy_set_header Host {authority};
        proxy_set_header X-Forwarded-Proto http;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_buffering off;
        proxy_read_timeout 125s;
    }}
    location /health/ {{ return 404; }}
    location / {{
        add_header Cache-Control no-store;
        try_files $uri $uri/ /index.html;
    }}
}}
'''
