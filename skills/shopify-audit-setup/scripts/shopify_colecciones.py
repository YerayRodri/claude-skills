#!/usr/bin/env python3
"""
Shopify — Auditoría de Optimización de Colecciones
====================================================
Script universal. Lee la configuración desde un JSON por proyecto.

Uso:
  python3 shopify_colecciones.py --config ruta/config_colecciones.json
  python3 shopify_colecciones.py --config ruta/config_colecciones.json --output resultado.csv

Sin API de Shopify — lee las páginas públicas del sitio.
Requiere Python 3.6+, sin dependencias externas.
"""

import csv
import time
import re
import sys
import json
import argparse
import requests
from datetime import datetime

# ═══════════════════════════════════════════
#  CARGA DE CONFIGURACIÓN
# ═══════════════════════════════════════════

def cargar_config(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        sys.exit(f"❌ Config no encontrada: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"❌ Error en JSON de config: {e}")


# ═══════════════════════════════════════════
#  HTTP
# ═══════════════════════════════════════════

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36"
}

def fetch(url: str, timeout: int = 15, retries: int = 3) -> str | None:
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout)
            if r.status_code == 429 and attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.text
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            print(f"  ⚠ Error: {url} → {e}", file=sys.stderr)
            return None


# ═══════════════════════════════════════════
#  SITEMAP
# ═══════════════════════════════════════════

def get_collection_urls(sitemap_url: str) -> list[dict]:
    from xml.etree import ElementTree as ET
    print("📋 Leyendo sitemap...")
    xml = fetch(sitemap_url)
    if not xml:
        sys.exit("No se pudo leer el sitemap.")
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        sys.exit(f"Error parseando sitemap: {e}")

    urls = []
    for url_el in root.findall("sm:url", ns):
        loc = url_el.findtext("sm:loc", namespaces=ns)
        lastmod = url_el.findtext("sm:lastmod", namespaces=ns) or ""
        if loc and not re.search(r"/[a-z]{2}-[a-z]{2}/", loc):
            urls.append({"url": loc, "lastmod": lastmod})

    print(f"   → {len(urls)} colecciones (solo versión principal)\n")
    return urls


# ═══════════════════════════════════════════
#  EVALUACIÓN DE CHECKS GENÉRICOS
# ═══════════════════════════════════════════

def contar_palabras(html_fragment: str) -> int:
    text = re.sub(r"<script[^>]*>.*?</script>", " ", html_fragment, flags=re.DOTALL)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL)
    text = re.sub(r"[.#]?[\w-]+\s*\{[^}]*\}", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    for boiler in ["Leer más", "Leer menos", "Read more", "Read less"]:
        text = text.replace(boiler, "")
    return len([w for w in text.split() if len(w) > 1])


def evaluar_check(html: str, check: dict) -> dict:
    """
    Evalúa un check según su tipo y devuelve {ok, valor, extracto}.

    Tipos soportados:
      text_in_class        → busca texto dentro de un div con esa clase
      text_in_parent       → busca texto en un hijo dentro de un padre
      contains_text        → True/False si el string aparece en el HTML
      count_class          → cuenta ocurrencias de una clase
    """
    tipo = check.get("type")

    # ── text_in_class ──────────────────────────────────────────
    if tipo == "text_in_class":
        clase = check["class"]
        min_words = check.get("min_words", 30)
        idx = html.find(clase)
        if idx < 0:
            return {"ok": False, "valor": 0, "extracto": ""}
        chunk = html[idx: idx + 10000]
        parrafos = re.findall(r"<(?:p|h[1-6])[^>]*>(.*?)</(?:p|h[1-6])>", chunk, re.DOTALL)
        texto = " ".join(parrafos[:25])
        palabras = contar_palabras(texto)
        extracto = re.sub(r"<[^>]+>", "", texto)
        extracto = re.sub(r"\s+", " ", extracto).strip()[:120]
        return {"ok": palabras >= min_words, "valor": palabras, "extracto": extracto}

    # ── text_in_parent ─────────────────────────────────────────
    elif tipo == "text_in_parent":
        parent = check["parent_class"]
        child  = check["child_class"]
        min_words = check.get("min_words", 5)
        idx = html.find(parent)
        if idx < 0:
            return {"ok": False, "valor": 0, "extracto": ""}
        chunk = html[idx: idx + 3000]
        match = re.search(rf'{re.escape(child)}[^>]*>(.*?)</div>', chunk, re.DOTALL)
        if not match:
            return {"ok": False, "valor": 0, "extracto": ""}
        text = re.sub(r"<[^>]+>", " ", match.group(1))
        text = re.sub(r"\s+", " ", text).strip()
        palabras = len([w for w in text.split() if len(w) > 1])
        return {"ok": palabras >= min_words, "valor": palabras, "extracto": text[:120]}

    # ── contains_text ──────────────────────────────────────────
    elif tipo == "contains_text":
        texto = check["text"]
        ok = texto in html
        return {"ok": ok, "valor": 1 if ok else 0, "extracto": ""}

    # ── count_class ────────────────────────────────────────────
    elif tipo == "count_class":
        clase = check["class"]
        min_count = check.get("min_count", 1)
        n = len(re.findall(re.escape(clase), html))
        return {"ok": n >= min_count, "valor": n, "extracto": ""}

    return {"ok": False, "valor": 0, "extracto": ""}


# ═══════════════════════════════════════════
#  ANÁLISIS POR COLECCIÓN
# ═══════════════════════════════════════════

def analizar_coleccion(url: str, checks: dict) -> dict:
    html = fetch(url)
    slug = url.split("/collections/")[-1]

    if not html:
        resultado = {"url": url, "slug": slug, "titulo": "", "error": "No se pudo descargar"}
        for key in checks:
            resultado[key] = "ERROR"
            resultado[f"{key}_valor"] = 0
            resultado[f"{key}_extracto"] = ""
        resultado["estado_global"] = "ERROR"
        return resultado

    # Título
    titulo_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    titulo = re.sub(r"\s*[|–\-].*$", "", titulo_match.group(1).strip()) if titulo_match else ""
    titulo = re.sub(r"\s+", " ", titulo).strip()

    resultado = {"url": url, "slug": slug, "titulo": titulo, "error": ""}

    n_ok = 0
    n_total = len(checks)
    for key, check in checks.items():
        ev = evaluar_check(html, check)
        resultado[key] = "Sí" if ev["ok"] else "No"
        resultado[f"{key}_valor"] = ev["valor"]
        resultado[f"{key}_extracto"] = ev["extracto"]
        if ev["ok"]:
            n_ok += 1

    # Estado global
    pct = n_ok / n_total if n_total else 0
    if n_ok == n_total:
        estado = f"✅ Completo ({n_ok}/{n_total})"
    elif pct >= 0.75:
        estado = f"🟡 Casi ({n_ok}/{n_total})"
    elif pct >= 0.5:
        estado = f"🟠 Parcial ({n_ok}/{n_total})"
    elif n_ok > 0:
        estado = f"🔴 Mínimo ({n_ok}/{n_total})"
    else:
        estado = "❌ Sin optimizar"

    resultado["estado_global"] = estado
    return resultado


# ═══════════════════════════════════════════
#  CSV
# ═══════════════════════════════════════════

def escribir_csv(resultados: list[dict], checks: dict, archivo: str):
    # Columnas fijas
    cols = ["estado_global", "titulo", "slug"]
    cabeceras = {"estado_global": "Estado", "titulo": "Colección", "slug": "Slug"}

    # Columnas dinámicas según checks
    for key, check in checks.items():
        nombre = check.get("name", key)
        cols.append(key)
        cabeceras[key] = nombre
        # Columna de valor numérico solo si es relevante
        tipo = check.get("type", "")
        if tipo in ("text_in_class", "text_in_parent", "count_class"):
            cols.append(f"{key}_valor")
            cabeceras[f"{key}_valor"] = f"{nombre} (valor)"
        # Extracto solo para checks de texto
        if tipo in ("text_in_class", "text_in_parent"):
            cols.append(f"{key}_extracto")
            cabeceras[f"{key}_extracto"] = f"Extracto {nombre.lower()}"

    cols += ["url", "error"]
    cabeceras["url"] = "URL"
    cabeceras["error"] = "Error"

    with open(archivo, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writerow(cabeceras)
        writer.writerows(resultados)


# ═══════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Auditoría de colecciones Shopify")
    parser.add_argument("--config", required=True, help="Ruta al config_colecciones.json del proyecto")
    parser.add_argument("--output", help="Nombre del CSV de salida (override del config)")
    args = parser.parse_args()

    cfg = cargar_config(args.config)
    checks = cfg.get("checks", {})
    output = args.output or cfg.get("output_file", "colecciones_estado.csv")
    delay  = cfg.get("delay_seconds", 1.2)
    nombre = cfg.get("store_name", "Shopify")

    wba = cfg.get("web_bot_auth")
    if wba:
        HEADERS.update({
            "Signature": wba["signature"],
            "Signature-Input": wba["signature_input"],
            "Signature-Agent": wba["signature_agent"],
        })

    inicio = datetime.now()
    print("=" * 60)
    print(f"  {nombre} — Auditoría de Colecciones SEO")
    print("=" * 60)
    print(f"  Inicio:  {inicio.strftime('%H:%M:%S')}")
    print(f"  Checks:  {', '.join(c.get('name', k) for k, c in checks.items())}")
    print(f"  Salida:  {output}")
    print()

    colecciones = get_collection_urls(cfg["sitemap_url"])
    total = len(colecciones)
    resultados = []

    for i, col in enumerate(colecciones, 1):
        url  = col["url"]
        slug = url.split("/collections/")[-1]
        print(f"[{i:3}/{total}] {slug:<40}", end=" ", flush=True)

        r = analizar_coleccion(url, checks)
        r["lastmod"] = col["lastmod"]
        resultados.append(r)

        # Resumen línea
        partes = [f"{checks[k].get('name',k)[:8]}:{r[k]}" for k in checks]
        print(f"{r['estado_global']}  ({', '.join(partes)})")

        if i < total:
            time.sleep(delay)

    # Ordenar por estado
    orden_estado = {"ERROR": -1, "❌ Sin optimizar": 0, "🔴": 1, "🟠": 2, "🟡": 3, "✅": 4}
    resultados.sort(key=lambda r: next((v for k, v in orden_estado.items() if r["estado_global"].startswith(k)), 5))

    escribir_csv(resultados, checks, output)

    fin = datetime.now()
    duracion = (fin - inicio).seconds

    print()
    print("=" * 60)
    print("  RESUMEN")
    print("=" * 60)

    conteos: dict[str, int] = {}
    for r in resultados:
        e = r["estado_global"]
        conteos[e] = conteos.get(e, 0) + 1

    for estado, n in sorted(conteos.items(), key=lambda x: next((v for k, v in orden_estado.items() if x[0].startswith(k)), 5)):
        pct = n / total * 100
        print(f"  {estado:<35} {n:>4} ({pct:.0f}%)")

    print()
    print(f"  Total:   {total} colecciones")
    print(f"  Tiempo:  {duracion}s")
    print(f"  CSV:     {output}")


if __name__ == "__main__":
    main()
