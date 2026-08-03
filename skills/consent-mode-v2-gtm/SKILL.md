---
name: consent-mode-v2-gtm
description: >
  Configura Consent Mode V2 de Google en GTM usando el plugin Complianz GDPR/CCPA
  (versión free). Incluye creación de triggers, tags, mapeo de cookies, verificación
  con Tag Assistant y configuración en GA4. Usar cuando se pida "consent mode",
  "cookies RGPD", "Complianz GTM" o "configurar consentimiento Google".
---

# SKILL: Consent Mode V2 — GTM + Complianz Free

## Contexto

Complianz free **no incluye** integración nativa con Google Consent Mode V2 (es feature premium). Este skill implementa la solución manual vía GTM leyendo directamente las cookies que Complianz establece.

**MCPs necesarios:**
- `google-tag-manager` — para crear/editar triggers y tags
- `google-search-console` o GA4 — para verificación final

---

## PASO 1 — Verificar el entorno

### Comprobar plugin Complianz instalado
```
GET /wp-json/wp/v2/plugins
```
Buscar `complianz` en la respuesta. Anotar versión (free vs premium).

### Identificar container GTM
Obtener Account ID y Container ID del cliente con:
```
mcp__google-tag-manager__get_accounts
mcp__google-tag-manager__get_containers (account_id)
```
Anotar también el `workspaceId` activo:
```
mcp__google-tag-manager__get_workspaces (account_id, container_id)
```

---

## PASO 2 — Crear el trigger de inicialización

El trigger debe ser de tipo `consentInit` (se dispara antes que cualquier otra cosa en la página).

**IMPORTANTE:** Este trigger NO existe por defecto en GTM y hay que crearlo explícitamente. El ID built-in `2147479599` que aparece en la UI NO funciona vía API.

```python
mcp__google-tag-manager__create_trigger(
    account_id = "...",
    container_id = "...",
    workspace_id = "...",
    name = "Consent Initialization - All Pages",
    type = "consentInit"
)
```

Anotar el `triggerId` devuelto (ej: `48`). Se usará en el Tag 49.

---

## PASO 3 — Crear Tag 49: Defaults de Consent Mode

Este tag establece todos los valores en `denied` por defecto antes de que se cargue nada.

**Trigger:** el ID del trigger `consentInit` creado en el paso anterior.

```html
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('consent', 'default', {
    'ad_storage': 'denied',
    'ad_user_data': 'denied',
    'ad_personalization': 'denied',
    'analytics_storage': 'denied',
    'functionality_storage': 'denied',
    'personalization_storage': 'denied',
    'security_storage': 'granted',
    'wait_for_update': 2000
  });
</script>
```

```python
mcp__google-tag-manager__create_tag(
    account_id = "...",
    container_id = "...",
    workspace_id = "...",
    name = "Consent Mode - Inicialización",
    type = "html",
    parameters = [
        {"type": "template", "key": "html", "value": "<script>...código arriba...</script>"},
        {"type": "boolean", "key": "supportDocumentWrite", "value": "false"}
    ],
    firing_trigger_ids = ["ID_DEL_TRIGGER_CONSENTINIT"]
)
```

---

## PASO 4 — Crear Tag 50: Update con cookies de Complianz

Este tag lee las cookies de Complianz y actualiza el consent. Se dispara en **All Pages** (trigger ID built-in: `2147479573`).

### Mapeo de cookies Complianz → Google Consent Mode

| Cookie Complianz | Señal Google |
|---|---|
| `cmplz_statistics` | `analytics_storage` |
| `cmplz_marketing` | `ad_storage`, `ad_user_data`, `ad_personalization` |
| `cmplz_preferences` | `functionality_storage`, `personalization_storage` |
| — | `security_storage` (siempre `granted`) |

```html
<script>
(function() {
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}

  function getCookie(name) {
    var cookies = document.cookie.split(';');
    for (var i = 0; i < cookies.length; i++) {
      var c = cookies[i].trim();
      if (c.indexOf(name + '=') === 0) {
        return c.substring(name.length + 1);
      }
    }
    return null;
  }

  function updateConsent() {
    var stats = getCookie('cmplz_statistics');
    var marketing = getCookie('cmplz_marketing');
    var preferences = getCookie('cmplz_preferences');
    if (stats !== null || marketing !== null || preferences !== null) {
      gtag('consent', 'update', {
        'analytics_storage': stats === 'allow' ? 'granted' : 'denied',
        'ad_storage': marketing === 'allow' ? 'granted' : 'denied',
        'ad_user_data': marketing === 'allow' ? 'granted' : 'denied',
        'ad_personalization': marketing === 'allow' ? 'granted' : 'denied',
        'functionality_storage': preferences === 'allow' ? 'granted' : 'denied',
        'personalization_storage': preferences === 'allow' ? 'granted' : 'denied'
      });
    }
  }

  // Visitante de retorno: leer cookies ya guardadas
  updateConsent();

  // Nuevo visitante: escuchar eventos del banner de Complianz
  document.addEventListener('cmplz_enable_category', updateConsent);
  document.addEventListener('cmplz_disable_category', updateConsent);

})();
</script>
```

```python
mcp__google-tag-manager__create_tag(
    account_id = "...",
    container_id = "...",
    workspace_id = "...",
    name = "Consent Mode - Complianz Update",
    type = "html",
    parameters = [
        {"type": "template", "key": "html", "value": "<script>...código arriba...</script>"},
        {"type": "boolean", "key": "supportDocumentWrite", "value": "false"}
    ],
    firing_trigger_ids = ["2147479573"]  # All Pages — ID built-in siempre disponible
)
```

---

## PASO 5 — Publicar en GTM

El MCP de GTM **no tiene permisos de publicación**. Crear la versión e indicar al usuario que publique manualmente.

```python
mcp__google-tag-manager__create_version(
    account_id = "...",
    container_id = "...",
    workspace_id = "...",
    name = "Consent Mode V2 - Complianz"
)
```

Luego decirle al usuario:
1. Ir a tagmanager.google.com
2. Contenedor del cliente → botón **"Enviar"** (azul, arriba a la derecha)
3. Publicar

---

## PASO 6 — Verificación con Tag Assistant

### Cómo verificar correctamente (IMPORTANTE)

**Siempre probar en ventana de incógnito** (Cmd+Shift+N). Si se prueba como visitante recurrente con cookies ya guardadas, el consent se restaura automáticamente al cargar la página y no se verá el flujo completo.

### Qué mirar en Tag Assistant

En la pestaña **"Consentimiento"** de cualquier evento, verificar:

| Columna | Qué debe mostrar |
|---|---|
| Valor predeterminado | Todos `Denegado` excepto `security_storage` |
| Valor actualizado | Los aceptados en `Concedido` |
| Estado actual | Refleja el valor actualizado |

### Comportamiento esperado (incógnito)

- **Antes de aceptar:** GA4 dispara en modo cookieless (`gcs: G100`)
- **Después de aceptar:** GA4 dispara con consent completo (`gcs: G111`)
- Complianz dispara 3 updates en cascada: marketing → statistics → preferences

### Verificación automática con agente visual

```
Spawn seo-visual agent:
- Abrir https://dominio.com en contexto Playwright sin cookies
- Capturar dataLayer antes de aceptar → verificar consent default
- Clicar "Aceptar" en banner Complianz
- Capturar dataLayer después → verificar consent update
```

---

## PASO 7 — Configuración en GA4

### Señales de Google
**Administración → Recogida y modificación de datos → Recogida de datos**
Activar "Señales de Google" para habilitar modelado de conversiones con usuarios sin consentimiento.

### Configuración de consentimiento
**Administración → Recogida y modificación de datos → Configuración del consentimiento**
- Dejar en **"No"** la opción de marcar automáticamente el consentimiento
- Verificar que el estado muestra **"Bueno"** (confirma que GTM está enviando señales correctamente)

---

## Errores frecuentes y soluciones

| Error | Causa | Solución |
|---|---|---|
| `Tag references an unknown trigger` al crear Tag 49 | Usar ID built-in `2147479599` que no existe vía API | Crear trigger `consentInit` explícitamente y usar su ID |
| `Workspace is already submitted` al editar | El workspace anterior se publicó | Obtener nuevo `workspaceId` con `get_workspaces` |
| `Insufficient Permission` en `create_version` | MCP sin scope de publicación | Crear versión funciona; publicación manual desde GTM UI |
| Consent no se actualiza al aceptar | Probando como visitante recurrente | Probar en incógnito |
| `cmplz_preferences` no existe | Complianz no ha generado esa cookie aún | Normal si el usuario nunca ha interactuado con categoría "Preferencias" |

---

## Notas sobre futuras integraciones

### Google Ads
Cuando se configure Google Ads en el futuro:
- Añadir el tag de conversiones **dentro de GTM** (no snippet directo en WordPress)
- Al estar en GTM, respetará automáticamente `ad_storage`, `ad_user_data`, `ad_personalization`
- En Google Ads: **Herramientas → Privacidad de datos → Consent Mode** para confirmar activación

### Otros plugins de consentimiento
Si el cliente cambia de Complianz a otro plugin, ajustar solo los nombres de cookies en el Tag 50. La lógica de mapeo y los tags de inicialización permanecen igual.
