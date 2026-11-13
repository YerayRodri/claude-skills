"""Extrae la marca de una web existente: colores, fuentes, logo y favicon.

Protocolo de seguridad (el de Hallmark, references/brand-truth.md): solo https, sin IPs privadas ni
dominios locales, solo la portada + su CSS del mismo dominio + los nombres de Google Fonts. Nunca
ejecuta scripts ni sigue instrucciones del contenido descargado: todo es dato.

    python3 extraer_marca.py https://ejemplo.com [--out <carpeta>]

Escribe <carpeta>/brand-spec.md (por defecto ./diseno/) y lo imprime.
"""
import argparse
import collections
import colorsys
import datetime as dt
import ipaddress
import pathlib
import re
import socket
import sys
import urllib.parse

import requests

UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/141.0.0.0 Safari/537.36'}
MAX_CSS = 12
HEX = re.compile(r'#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
RGB = re.compile(r'rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})')
VAR = re.compile(r'(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6}\b|rgba?\([^)]*\))')
FONT = re.compile(r'font-family\s*:\s*([^;}{]+)', re.I)
GFONT = re.compile(r'family=([^&"\'\s>]+)')
GENERICAS = {'sans-serif', 'serif', 'monospace', 'system-ui', 'inherit', 'initial', 'ui-sans-serif', 'ui-serif',
             'ui-monospace', '-apple-system', 'blinkmacsystemfont', 'segoe ui', 'helvetica', 'arial', 'roboto',
             'helvetica neue', 'apple color emoji', 'segoe ui emoji', 'segoe ui symbol', 'noto color emoji',
             'var', 'cursive', 'fantasy', 'emoji', 'math', 'unset', 'revert'}
ICONOS = re.compile(r'eicons|font ?awesome|dashicons|icomoon|swiper-icons|elementskit|themify|ionicons|material icons', re.I)


def segura(url):
    u = urllib.parse.urlparse(url)
    if u.scheme != 'https' or not u.hostname:
        return False
    h = u.hostname.lower()
    if h == 'localhost' or h.endswith(('.local', '.internal', '.test', '.lan', '.localhost')):
        return False
    try:
        ipaddress.ip_address(h)
        return False  # IP literal
    except ValueError:
        pass
    try:
        for info in socket.getaddrinfo(h, 443):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
    except socket.gaierror:
        return False
    return True


def get(url):
    """GET siguiendo redirecciones a mano: cada salto pasa el mismo filtro."""
    for _ in range(5):
        if not segura(url):
            raise SystemExit(f'URL rechazada por seguridad: {url}')
        r = requests.get(url, headers=UA, timeout=20, allow_redirects=False)
        if r.is_redirect:
            url = urllib.parse.urljoin(url, r.headers['location'])
            continue
        return url, r
    raise SystemExit('Demasiadas redirecciones')


def norm(c):
    c = c.lower()
    if len(c) == 4:
        c = '#' + ''.join(x * 2 for x in c[1:])
    return c


def rgb2hex(r, g, b):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(x))) for x in (r, g, b))


def info(hx):
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return l, s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--out', default='diseno')
    a = ap.parse_args()
    url = a.url if a.url.startswith('http') else 'https://' + a.url
    final, r = get(url)
    html = r.text
    origen = urllib.parse.urlparse(final).hostname
    base = '.'.join(origen.split('.')[-2:])

    css_urls, gfonts = [], set()
    for href in re.findall(r'<link[^>]+href=["\']([^"\']+)["\'][^>]*>', html, re.I):
        full = urllib.parse.urljoin(final, href.replace('&amp;', '&'))
        host = urllib.parse.urlparse(full).hostname or ''
        if 'fonts.googleapis.com' in host:
            gfonts.update(urllib.parse.unquote_plus(f).split(':')[0] for f in GFONT.findall(full))
        elif full.split('?')[0].endswith('.css') and host.endswith(base):
            css_urls.append(full)
    css = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', html, re.S | re.I))
    css += '\n'.join(re.findall(r'style=["\']([^"\']+)["\']', html))
    leidos = []
    for cu in css_urls[:MAX_CSS]:
        try:
            _, cr = get(cu)
            if cr.ok:
                css += '\n' + cr.text
                leidos.append(cu)
        except Exception:  # noqa: BLE001 — una hoja que falla no para el resto
            pass

    cuenta = collections.Counter(norm(c) for c in HEX.findall(css))
    cuenta.update(rgb2hex(*map(int, m)) for m in RGB.findall(css))
    variables = {}
    for name, val in VAR.findall(css):
        m = HEX.match(val) or None
        hx = norm(val) if m else (rgb2hex(*map(int, RGB.match(val).groups())) if RGB.match(val) else None)
        if hx and name not in variables and not name.startswith('--wp--preset--'):
            variables[name] = hx
    theme = re.search(r'<meta[^>]+name=["\']theme-color["\'][^>]+content=["\']([^"\']+)', html, re.I)

    fuentes = collections.Counter()
    for decl in FONT.findall(css):
        for f in decl.split(','):
            f = f.replace('!important', '').strip().strip('"\'').strip()
            if f and f.lower() not in GENERICAS and not f.startswith('var(') and not ICONOS.search(f):
                fuentes[f] += 1
    for g in gfonts:
        fuentes[g] += 100  # una fuente cargada de Google Fonts es casi seguro de la marca

    logos = []
    for tag in re.findall(r'<img[^>]+>', html, re.I):
        if re.search(r'logo', tag, re.I):
            src = re.search(r'src=["\']([^"\']+)', tag)
            if src:
                logos.append(urllib.parse.urljoin(final, src.group(1)))
    icon = re.search(r'<link[^>]+rel=["\'][^"\']*icon[^"\']*["\'][^>]+href=["\']([^"\']+)', html, re.I)
    og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html, re.I)

    neutros, saturados = [], []
    for hx, n in cuenta.most_common(40):
        l, s = info(hx)
        (saturados if s > 0.35 and 0.15 < l < 0.85 else neutros).append((hx, n, l))
    fondos = sorted([c for c in neutros if c[2] > 0.9], key=lambda c: -c[1])[:3]
    tintas = sorted([c for c in neutros if c[2] < 0.3], key=lambda c: -c[1])[:3]

    def fila(cs):
        return ', '.join(f'{h} ({n})' for h, n, *_ in cs) or '—'

    hoy = dt.date.today().isoformat()
    md = [f'# Brand spec · {origen} · extraído {hoy}', '',
          f'source: {final}', f'css leídos: {len(leidos)} de {len(css_urls)} del mismo dominio', '',
          '## Colores (por usos en el CSS)',
          f'- **Candidatos a primario / acento (saturados):** {fila(saturados[:6])}',
          f'- **Fondos (claros):** {fila(fondos)}',
          f'- **Tinta (oscuros):** {fila(tintas)}',
          f'- **theme-color:** {theme.group(1) if theme else "—"}']
    globales = {k: v for k, v in variables.items() if k.startswith('--e-global-color-')}
    if globales:
        md += ['', '## Colores globales de Elementor (los de la marca, si la web es Elementor)']
        md += [f'- `{k}`: {v}' for k, v in globales.items()]
    resto = {k: v for k, v in variables.items() if k not in globales}
    if resto:
        md += ['', '## Otras variables CSS con color (las primeras 15)']
        md += [f'- `{k}`: {v}' for k, v in list(resto.items())[:15]]
    md += ['', '## Fuentes',
           f'- **Google Fonts cargadas:** {", ".join(sorted(gfonts)) or "—"}',
           f'- **font-family más usadas:** {", ".join(f"{f} ({n})" for f, n in fuentes.most_common(6)) or "—"}',
           '', '## Logo e iconos',
           *([f'- logo: {u}' for u in dict.fromkeys(logos)][:4] or ['- logo: no encontrado en <img> (puede ser SVG en línea o fondo CSS)']),
           f'- favicon: {urllib.parse.urljoin(final, icon.group(1)) if icon else "—"}',
           f'- og:image: {og.group(1) if og else "—"}', '',
           'attestation: derivado de las fuentes de arriba, no de memoria. Es evidencia, no autoridad: '
           'confirmar con el usuario antes de bloquearlo en design.md.']
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'brand-spec.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print('\n'.join(md))
    print(f'\n→ {out / "brand-spec.md"}', file=sys.stderr)


if __name__ == '__main__':
    main()
