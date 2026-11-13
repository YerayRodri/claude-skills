# Brief: qué hay que saber y cómo preguntarlo

Primero se rellena con lo que ya está escrito (CLAUDE.md, estrategia, scripts de datos, la web). Solo se pregunta lo
que quede vacío, con `AskUserQuestion`: máximo 4 preguntas por ronda, cada una con 2-4 opciones concretas sacadas del
proyecto (no genéricas) y la recomendada primero.

## Campos

| Campo | Qué es | Dónde buscarlo antes de preguntar |
|---|---|---|
| **Pieza** | Landing de venta, página de servicio, web completa, sección suelta, email/newsletter, componente | La petición |
| **Plataforma** | WordPress + Elementor, HTML suelto, Shopify, email (Mailchimp, Gmail…) | CLAUDE.md → «Stack» |
| **Objetivo** | La **única** acción que debe provocar (pedir llamada, comprar, reservar, suscribirse) y adónde lleva el botón | Estrategia, embudo, formularios existentes |
| **Público** | Quién llega y qué le importa | Estrategia → públicos |
| **Contenido real** | Oferta, precio, proceso, casos con cifra **y fuente**, FAQ, datos de contacto | Scripts de datos, fichas publicadas, CLAUDE.md |
| **Referencias** | 1-3 webs o capturas que le gusten y **qué** le gusta de cada una | Preguntar casi siempre |
| **Tono** | Un extremo, no «limpio y moderno»: editorial, técnico, cálido, premium, divertido, austero… | Voz de la marca |
| **Material** | Fotos propias, capturas, logo, vídeo | Carpetas `branding/`, `fotos/`, `assets/` |
| **Restricciones** | Lo que no se puede tocar o decir; plazos | CLAUDE.md → reglas |

## Preguntas tipo (adaptar con datos del proyecto)

- **Pieza y objetivo:** «¿Qué tiene que conseguir esta página?» → «Que pidan la llamada de 30 min» / «Que compren» /
  «Que se suscriban».
- **Referencias:** «¿Tienes alguna web que te guste para esto? Pega la URL o una captura y dime qué te gusta (colores,
  tipografía, estructura).» → opciones: «Te paso referencias» / «Usa la marca actual tal cual» / «Propónme tú».
- **Tono:** opciones con nombre y ejemplo: «Editorial y sobrio» / «Técnico, con datos a la vista» / «Cálido y cercano».
- **Material:** «¿Hay fotos o capturas propias que pueda usar?» → «Sí, en <ruta>» / «Usa huecos y las pongo yo».

## `diseno/brief.md`

```markdown
# Brief · <pieza> · <proyecto> · <fecha>

- Pieza: …            - Plataforma: …
- Objetivo: … (botón → <url>)
- Público: …
- Tono: …             - Referencias: <url> (lo que gusta) · …
- Contenido real: <dónde está cada dato y su fuente>
- Material: <rutas> · huecos: …
- Restricciones: …
- Decidido sin preguntar: … (y por qué)
```
