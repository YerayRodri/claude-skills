---
name: shopify-audit-setup
description: >
  Configura la auditoría de optimización de colecciones Shopify para un proyecto nuevo.
  Hace discovery automático del HTML del sitio, detecta las clases CSS relevantes,
  genera config_colecciones.json y actualiza el CLAUDE.md del proyecto.
  Usar cuando se diga "configura la auditoría para X", "setup shopify audit",
  "nuevo proyecto shopify", "quiero auditar colecciones de X".
---

# Shopify — Setup Auditoría de Colecciones

Configura la auditoría de colecciones Shopify para un proyecto nuevo.
Hace discovery automático en el sitio, genera `config_colecciones.json` y actualiza el `CLAUDE.md` del proyecto.

## Cuándo usar esta skill
- Cuando el usuario quiere configurar la auditoría de colecciones para un nuevo proyecto Shopify
- Cuando dice "configura la auditoría para X", "setup shopify audit", "nuevo proyecto shopify"

## Pasos a seguir

### PASO 1 — Recopilar información básica

Pregunta al usuario (puedes hacer las dos preguntas en un solo mensaje):
1. **Nombre del proyecto** (cómo se llama la tienda)
2. **URL de la tienda** (ej: `https://mitienda.com`)
3. **Ruta de la carpeta del proyecto** en su máquina (donde está el CLAUDE.md del proyecto)
4. **URL de una colección YA OPTIMIZADA** (para usarla como referencia del discovery)

### PASO 2 — Discovery automático

Ejecuta este script Python en línea para analizar la colección de muestra:

```python
import urllib.request, re, json

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

url_muestra = "URL_QUE_DIO_EL_USUARIO"
req = urllib.request.Request(url_muestra, headers=HEADERS)
with urllib.request.urlopen(req, timeout=15) as r:
    html = r.read().decode("utf-8", errors="replace")

# 1. Encontrar clases CSS relevantes
all_classes = re.findall(r'class="([^"]+)"', html)
candidatos = {}
for c in all_classes:
    for kw in ['description', 'faq', 'categ', 'sister', 'hermana', 'seo', 'rte', 'prose', 'rich', 'metafield', 'collection']:
        if kw in c.lower():
            candidatos[c] = candidatos.get(c, 0) + 1

# 2. Detectar FAQ
tiene_faq = "FAQPage" in html

# 3. Buscar párrafos con contenido significativo
parrafos = re.findall(r'<p[^>]*>(.*?)</p>', html, re.DOTALL)
parrafos_texto = [re.sub(r'<[^>]+>', '', p).strip() for p in parrafos]
parrafos_largos = [p for p in parrafos_texto if len(p.split()) > 20]

print("=== CLASES ENCONTRADAS ===")
for c, n in sorted(candidatos.items(), key=lambda x: -x[1])[:20]:
    print(f"  '{c}' (x{n})")

print(f"\n=== FAQ (FAQPage schema): {'SÍ' if tiene_faq else 'NO'} ===")

print(f"\n=== PÁRRAFOS LARGOS (primeros 3) ===")
for p in parrafos_largos[:3]:
    print(f"  {p[:120]}...")
```

Muestra al usuario los resultados y di:
> "Esto es lo que he encontrado en la página de muestra. Basándome en esto, estos serían los checks propuestos para tu tienda: [lista]. ¿Hay algo más que quieras detectar? ¿Alguno de estos no aplica?"

### PASO 3 — Detectar el sitemap de colecciones

```python
import urllib.request
from xml.etree import ElementTree as ET

sitemap_index = urllib.request.urlopen(f"{store_url}/sitemap.xml", timeout=10).read().decode()
# Buscar sitemap_collections
import re
sitemaps_colecciones = re.findall(r'<loc>(https?://[^<]*sitemap_collections[^<]*)</loc>', sitemap_index)
print("Sitemaps de colecciones encontrados:")
for s in sitemaps_colecciones:
    print(" ", s)
```

Si hay varios sitemaps de colecciones (paginados: `_1`, `_2`...), quédate con el primero o pregunta si quiere auditar todos.
Si hay sitemaps de idiomas (`/fr-fr/`, `/pt-pt/`...) solo usa el principal (sin prefijo de idioma).

### PASO 4 — Construir la config

Con la información del discovery, construye el JSON de configuración. Ejemplo base:

```json
{
  "store_name": "NOMBRE",
  "store_url": "URL",
  "sitemap_url": "URL_SITEMAP_COLECCIONES",
  "output_file": "colecciones_estado.csv",
  "delay_seconds": 1.2,
  "checks": {
    "descripcion": {
      "name": "Descripción",
      "type": "text_in_class",
      "class": "CLASE_CSS_DETECTADA",
      "min_words": 60
    },
    "faq": {
      "name": "FAQ",
      "type": "contains_text",
      "text": "FAQPage"
    }
  }
}
```

**Tipos de check disponibles:**

| type | Cuándo usarlo | Parámetros |
|------|--------------|------------|
| `text_in_class` | Hay texto en un div con esa clase | `class`, `min_words` |
| `text_in_parent` | Hay texto en un hijo dentro de un padre | `parent_class`, `child_class`, `min_words` |
| `contains_text` | Detectar si un string aparece en el HTML (ej: schema FAQPage) | `text` |
| `count_class` | Contar instancias de una clase (ej: links a categorías hermanas) | `class`, `min_count` |

### PASO 5 — Guardar la config

Guarda el JSON en: `{ruta_proyecto}/.claude/config_colecciones.json`

Crea la carpeta `.claude/` si no existe.

### PASO 6 — Actualizar CLAUDE.md del proyecto

Añade al final del `CLAUDE.md` del proyecto esta sección (o créala si no existe):

```markdown
## Auditoría de Colecciones Shopify

- **Script:** `~/.claude/skills/shopify-audit-setup/scripts/shopify_colecciones.py`
- **Config:** `.claude/config_colecciones.json`
- **Ejecutar:**
  ```bash
  python3 ~/.claude/skills/shopify-audit-setup/scripts/shopify_colecciones.py \
    --config {ruta_proyecto}/.claude/config_colecciones.json
  ```
- **Checks configurados:** [lista de los checks con su nombre]
- **Sitemap:** [URL del sitemap]
- **Configurado:** [fecha]
```

### PASO 7 — Verificación rápida

Ejecuta el script con `--output /tmp/test_auditoria.csv` sobre las primeras 3 colecciones para verificar que funciona. Para eso, edita temporalmente el config con solo 3 URLs o usa un subconjunto del sitemap.

Mejor: ejecuta el análisis solo sobre la URL de muestra del usuario:

```python
# Test rápido: analiza solo la colección de muestra
import sys
sys.argv = ['shopify_colecciones.py', '--config', 'ruta/config.json']
# ... pero solo con 1 URL para verificar
```

Di al usuario: "✅ Configuración guardada. Para auditar las colecciones de [proyecto] en cualquier momento, dime 'audita las colecciones de [proyecto]' y lo haré automáticamente."

## Notas importantes

- El script universal está en `~/.claude/skills/shopify-audit-setup/scripts/shopify_colecciones.py`
- Si no hay `collection-header` ni `custom-seo-description`, el tema renderiza diferente — hay que investigar antes de proponer checks
- El check `contains_text: "FAQPage"` funciona en **cualquier** tema Shopify que use schema.org — no cambia
- `delay_seconds: 1.2` es respetuoso con el servidor; no bajar de 0.8
