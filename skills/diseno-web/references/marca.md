# Marca: usar, extraer o crear

El resultado de los tres caminos es el mismo: `diseno/design.md`, el sistema bloqueado que leen Hallmark (paso 0 de su
flujo: un `design.md` en la raíz «manda sobre todo») e Impeccable (`context` lo carga). **Copiarlo también a la carpeta
de cada pieza** (`diseno/<pieza>/design.md`) porque las dos skills lo buscan en la raíz del proyecto que reciben.

## A. Hay sistema

Fuentes por orden: brand book, `tokens.css`/`tokens.json`, kit de Elementor (colores globales), un `design.md` previo,
la web publicada. Si se contradicen, manda el brand book y se avisa de la diferencia. Se copia a la plantilla de abajo
sin cambiar un solo valor.

## B. Hay web o logo, pero no sistema

1. `"$VENV" ~/.claude/skills/diseno-web/scripts/extraer_marca.py <url> --out diseno` (`$VENV` =
   `~/Proyectos/.venv/bin/python3`). Solo https, solo portada + CSS del mismo dominio, sin IPs
   privadas. En webs de Elementor saca los colores globales del kit, que son la marca.
2. Captura de la portada con Playwright para ver cómo se usan los colores, no solo cuáles son.
3. Proponer el `design.md` y **confirmarlo con el usuario** antes de bloquearlo. Si la web es fea o vieja, preguntar si
   se mantiene (refinar) o se aprovecha solo lo reconocible (logo, color principal) y se renueva lo demás.
4. **Nunca** colores de memoria: un hex recordado de una marca conocida es un fallo.

## C. No hay nada

1. Partir de las referencias del brief (y del sector y el público).
2. Proponer **2-3 direcciones**, cada una con nombre, paleta (fondo, tinta, un acento, neutros), pareja tipográfica de
   Google Fonts, radio y tono de voz en una frase. Distintas de verdad entre sí (claro / oscuro / cálido), no tres
   variaciones de lo mismo.
3. Enseñarlas en **una sola página local** (`diseno/direcciones.html`): para cada dirección un mini hero, un botón,
   una tarjeta y un párrafo con contenido real del proyecto. Captura con Playwright y preguntar con `AskUserQuestion`.
4. Sin logo: un **wordmark tipográfico** en SVG (el nombre en la fuente elegida, con el acento como único detalle) y
   favicon a partir de la inicial. Decir claramente que es provisional y que el logo definitivo es trabajo de diseñador.
   Nunca imitar el logo de otra marca.
5. Contraste: texto normal ≥ 4,5:1 y grande ≥ 3:1 sobre su fondo; comprobarlo antes de proponer.

## Plantilla de `design.md`

```markdown
# Design: <proyecto> (sistema bloqueado)

Fuente: <brand book / web extraída el <fecha> / dirección «<nombre>» elegida el <fecha>>. Manda sobre cualquier tema:
no se inventan colores, fuentes ni estilos fuera de aquí.

## System
- Genre: <editorial | modern-minimal | atmospheric | playful>
- Theme: custom (vibe: "<4 a 8 palabras>")

## Tokens
| Rol | Valor | Uso |
|---|---|---|
| paper / paper-2 / paper-3 | #… | fondo, secciones alternas, tarjetas |
| ink / ink-2 / muted | #… | texto, enlaces/datos, secundario |
| rule | #… | bordes |
| accent / accent-ink | #… | **una sola señal por pantalla** (botón principal) y su texto |
| deep / on-deep | #… | bandas oscuras, si las hay |

Tipografía: <display> <peso> · <texto> <peso> (Google Fonts). Radios: <tarjeta> / <botón>. Espaciado: escala de Hallmark.

## Controls
- Primario: <relleno> · <radio> · <alto> · Secundario: <contorno>

## Voz
<idioma, tuteo o usted, persona, frases cortas, palabras prohibidas, cómo se citan las cifras>

## Imágenes
<qué se puede usar: fotos propias en <ruta>, capturas, nada de stock; logos de terceros solo con permiso>

## Exports
tokens.css de cada pieza. En WordPress + Elementor, los tokens globales del kit (no hex sueltos).
```
