# Adaptar la pieza a su plataforma

La pieza nace como HTML + CSS local (`diseno/<pieza>/`). Desde ahí se lleva a la plataforma. **Ningún paso de esta
página publica nada**: lo que toca un sitio vivo necesita el sí de Yeray para ese cambio concreto.

## WordPress + Elementor

Antes que nada, **las reglas del CLAUDE.md del proyecto mandan** (accesos, scripts, tokens, caché). Patrón probado en
la web corporativa del autor (WordPress + Elementor):

- El bloque va como **shortcode del tema hijo** (`hello-elementor-child/<archivo>.php`, fuente en `scripts/theme/`), no
  como widgets con estilos sueltos ni como un widget HTML gigante.
- El CSS va en el **Custom CSS del kit**, entre marcadores `/* <nombre> inicio */ … /* <nombre> fin */`, metido por un
  script relanzable.
- **Colores y fuentes por tokens globales del kit** (`var(--e-global-color-*)`, `var(--e-global-typography-*)`), nunca
  hex sueltos: traducir los `--color-*` de la pieza a los globales del kit.
- Clases con prefijo del proyecto (p. ej. `.mi-*`) para no chocar con Elementor.
- Página nueva en **borrador**; copia de la base de datos antes (`mysqldump`; `wp db export` se cuelga en Hostinger);
  purgar caché de Elementor y LiteSpeed; revisar a 1440 y 390 px con la vista previa del borrador.
- No usar el MCP de Elementor (descartado: construye elementos atómicos V4 y la web es clásica).
- Si el proyecto no tiene ese patrón, preguntar: ¿widget HTML en una página, plantilla de Elementor importable (JSON) o
  shortcode?

## HTML suelto

- **Autocontenido:** meter `tokens.css` y `base.css` dentro del `<style>` y las imágenes pequeñas como ficheros al lado.
- Comprobar que abre con doble clic (rutas relativas) y en móvil.
- Si va a un hosting estático o a GitHub Pages, eso ya es publicar: pedir el sí.

## Shopify

- Convertir la pieza en una **sección** (`sections/<nombre>.liquid`) con su `{% schema %}`, para que se edite desde el
  personalizador; el CSS en `assets/<nombre>.css` y los textos como ajustes de la sección.
- Trabajar en un **tema duplicado** (sin publicar) y enseñar la vista previa; **nunca** en el tema publicado.
- Respetar el SEO de Shopify: un solo H1, imágenes con `image_url` + `image_tag` (tamaños y lazy), sin apps de más.

## Email / newsletter

El HTML de email es otro mundo: **ni flex, ni grid, ni JS, ni CSS externo**.

- Partir de `assets/email-base.html` (o de las plantillas del proyecto, p. ej.
  `<proyecto>/scripts/email/`): tablas `role="presentation"`, ancho máximo **600 px**, estilos **en
  línea**, fuentes con fallback seguro (`Helvetica, Arial, sans-serif`; las web fonts solo como mejora).
- Imágenes con `width`, `height`, `alt` y `display:block`; logo en PNG @2x (SVG no se ve en Gmail ni Outlook).
- Botones con tabla + enlace (no `<button>`), mínimo 44 px de alto.
- Un preheader oculto al principio; enlace de baja y datos del remitente si es newsletter (obligatorio).
- Modo oscuro: no fiarse de fondos claros con texto oscuro fijo; probar con `@media (prefers-color-scheme: dark)` donde
  se soporte.
- **Anti-IA: no usar `sloplint` a pelo en un email** (≈90 % de falsos positivos: colores en línea, focus, sello…) y
  no detecta la plantilla de IA. Usar `python3 scripts/email_slop.py <email.html>`: filtra sloplint y añade lo que delata
  un email generado (tira de cifras bajo el hero, «3 pasos» con círculos, tarjetas de precio con «Recomendado», tiles
  con emoji, emoji en botones, flechas →, titulares-pregunta, frases hechas). Objetivo: 0 FAIL. Anatomía que funciona:
  una carta de quien firma (foto, titular llano, 2-3 párrafos con datos concretos, precios como lista, **un** botón,
  firma), no una landing en miniatura.
- Probar: abrir el HTML a 600 px y a 390 px con Playwright. **Nunca enviar**: como mucho un borrador en Gmail o en
  Mailchimp, y solo con confirmación (reglas de Gmail del CLAUDE.md global).
