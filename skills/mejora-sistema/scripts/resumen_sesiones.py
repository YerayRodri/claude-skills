#!/usr/bin/env python3
"""Resume las sesiones de Claude Code en un digest corto y sin secretos.

Lee ~/.claude/projects/**/*.jsonl modificados desde una fecha, extrae solo
señales (tus mensajes, correcciones, errores de tools, denegaciones, skills y
tools usadas) y escribe un Markdown pequeño que el modelo puede leer entero.
Nada sale del Mac: no hay red en este script.

Uso:
  resumen_sesiones.py                 # desde la última pasada (o 7 días)
  resumen_sesiones.py --dias 14
  resumen_sesiones.py --desde 2026-10-01
  resumen_sesiones.py --marcar        # guarda ahora como última pasada

El digest se escribe solo en ~/.claude/mejora-sistema/ (carpeta 700, fichero 600).
"""
import argparse
import collections
import datetime as dt
import json
import os
import pathlib
import re
import sys

PROYECTOS = pathlib.Path.home() / ".claude" / "projects"
ESTADO_DIR = pathlib.Path.home() / ".claude" / "mejora-sistema"
ESTADO = ESTADO_DIR / "estado.json"
MAX_DIGEST = 70_000  # caracteres
# Raíz del workspace (se quita del nombre de cada proyecto). Claude Code guarda cada carpeta en
# ~/.claude/projects con la ruta absoluta y los separadores cambiados por «-».
RAIZ_WORKSPACE = os.environ.get("MEJORA_SISTEMA_RAIZ", str(pathlib.Path.home() / "Proyectos"))
PREFIJO_CARPETA = re.sub(r"[^A-Za-z0-9]", "-", RAIZ_WORKSPACE.rstrip("/"))

SECRETOS = [
    (re.compile(r"(?i)([a-z][a-z0-9+.-]*://[^\s/:@]+:)[^\s/@]+@"), r"\1[secreto]@"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), "[clave-privada]"),
    (re.compile(r"\bshp(?:at|ss|ca|pa)_[A-Fa-f0-9]{32}\b"), "[clave]"),
    (re.compile(r"\b(?:sk|rk|pk|whsec)_(?:live_|test_)?[A-Za-z0-9]{10,}"), "[clave]"),
    (re.compile(r"\b[0-9a-f]{32}-us\d{1,2}\b"), "[clave]"),
    (re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{20,}"), "[clave]"),
    (re.compile(r"\b1//0[A-Za-z0-9_-]{20,}"), "[token]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[clave]"),
    (re.compile(r"\b(?=[A-Za-z0-9 ]{0,29}\d)[A-Za-z0-9]{4}(?: [A-Za-z0-9]{4}){5}\b"), "[app-password]"),
    (re.compile(r"(?i)(sshpass\s+-p\s*)('[^']*'|\"[^\"]*\"|\S+)"), r"\1[secreto]"),
    (re.compile(r"(?i)([?&][\w-]*(?:token|key|secret|sig|signature|auth|password|code)[\w-]*=)[^&\s#\"']+"), r"\1[secreto]"),
    (re.compile(r"(?i)([\w-]*(?:password|passwd|pwd|token|secret|api[_-]?key|apikey|private[_-]?key|access[_-]?key|authorization|cookie)[\w-]*[\"']?\s*[:=]\s*[\"']?)[^\s\"'&,}]{6,}"), r"\1[secreto]"),
    (re.compile(r"(?i)\b(contrase[ñn]a|clave|password|pass)\s*(?:es|:|=)\s*\S{6,}"), r"\1 [secreto]"),
    (re.compile(r"\b(?:\d{8}|[XYZ]\d{7})[A-HJ-NP-TV-Z]\b"), "[dni]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,4})?\b"), "[iban]"),
    (re.compile(r"(?<![\w-])(?:\+\d{2} ?)?[6-9]\d{2} ?\d{3} ?\d{3}(?![\w-])"), "[tel]"),
    (re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "[jwt]"),
    (re.compile(r"\b(sk|pk|rk)-[A-Za-z0-9_-]{16,}"), "[clave]"),
    (re.compile(r"\b(ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{16,}"), "[clave]"),
    (re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"), "[clave]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"), "[clave]"),
    (re.compile(r"\bya29\.[0-9A-Za-z_-]{20,}"), "[token]"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{12,}"), r"\1 [secreto]"),
    (re.compile(r"(?i)\b(password|passwd|pass|pwd|token|secret|api[_-]?key|apikey|developer-token|authorization)(\s*[:=]\s*|\s+)['\"]?[^\s'\"]{6,}"), r"\1=[secreto]"),
    (re.compile(r"\b[A-Fa-f0-9]{32,}\b"), "[hex]"),
    (re.compile(r"\b[A-Za-z0-9+/_-]{40,}={0,2}"), "[blob]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
]

# Control final: si alguno aparece en el digest ya redactado, no se escribe.
INFALIBLES = [
    r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.", r"\b(sk|rk|pk)[-_](live_|test_)?[A-Za-z0-9]{16,}",
    r"\b(ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{16,}", r"\bxox[abposr]-", r"\bAIza[0-9A-Za-z_-]{30,}",
    r"\bya29\.", r"\bshp(at|ss|ca|pa)_[A-Fa-f0-9]{8,}", r"\bGOCSPX-", r"\b1//0[A-Za-z0-9_-]{20,}",
    r"\bAKIA[0-9A-Z]{16}\b", r"PRIVATE KEY-----", r"\b[0-9a-f]{32}-us\d{1,2}\b",
    r"[\w.+-]+@[\w-]+\.[a-z]{2,}",
]

# Medido sobre 7 días: ~75 % de aciertos (la versión simple daba ~20 %).
NEG_OK = r"(?!\W*(as[ií] est[aá] bien|pasa nada|te preocupes|importa|hace falta|lo dejamos|gracias|de momento))"
CORRECCION = re.compile(
    r"(?i)(^\W*no\b" + NEG_OK +
    r"|\bno (te lies|toques|hagas|borres|has |ha |lo veo|funcio?na|funicona|va\b|abre|carga|sirve|era|es eso|es mi)"
    r"|\bte (he )?dicho\b|\bte dije\b|\brepito\b|\bya te (dije|he)\b|\botra vez\b|\bde nuevo\b"
    r"|\bpasa lo de siempre\b|\bsigue(s)? (sin|igual|fallando|mal)\b|\bfunciona mal\b"
    r"|\b(est[aá]|queda|sale) mal\b|\bme has (borrado|roto|cambiado|quitado)\b)"
)
ETIQUETAS_SISTEMA = ("<system-reminder", "<task-notification", "<local-command", "<command-", "<bash-",
                     "<browser_instruction", "Caveat:")
APROBACIONES = {"aplica", "ok", "listo", "dale", "si", "sí", "continua", "continúa", "vale", "perfecto", "venga"}


def redactar(texto: str) -> str:
    for patron, repl in SECRETOS:
        texto = patron.sub(repl, texto)
    return texto


def corto(texto: str, n: int) -> str:
    texto = " ".join(texto.split())
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def texto_usuario(msg) -> tuple[str, bool]:
    """Devuelve (texto humano, es_tool_result)."""
    c = msg.get("content")
    if isinstance(c, str):
        return c, False
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return "", True
        return " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"), False
    return "", False


def nombre_proyecto(carpeta: str) -> str:
    return carpeta.replace(PREFIJO_CARPETA, "").strip("-") or "(raíz)"


def desde_por_defecto() -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(json.loads(ESTADO.read_text())["ultima"])
    except Exception:
        return dt.datetime.now() - dt.timedelta(days=7)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int)
    ap.add_argument("--desde")
    ap.add_argument("--marcar", action="store_true", help="guardar ahora como última pasada")
    a = ap.parse_args()
    os.umask(0o077)

    if a.marcar:
        ESTADO_DIR.mkdir(parents=True, exist_ok=True)
        ESTADO.write_text(json.dumps({"ultima": dt.datetime.now().isoformat(timespec="seconds")}))
        print(f"Última pasada guardada en {ESTADO}")
        return

    if a.desde:
        desde = dt.datetime.fromisoformat(a.desde)
    elif a.dias:
        desde = dt.datetime.now() - dt.timedelta(days=a.dias)
    else:
        desde = desde_por_defecto()
    corte = desde.timestamp()

    sesiones = []
    prompts = collections.defaultdict(list)          # proyecto -> [(fecha, texto, es_correccion)]
    aperturas = collections.Counter()                # primer mensaje de cada sesión
    comandos = collections.Counter()
    tools = collections.Counter()
    skills = collections.Counter()
    errores = collections.Counter()                  # (tool, mensaje)
    denegaciones = collections.Counter()             # (tool, causa)
    compactaciones = collections.Counter()
    interrupciones = collections.Counter()
    coste = collections.Counter()                    # proyecto -> USD

    for f in PROYECTOS.glob("*/*.jsonl"):
        if f.stat().st_mtime < corte:
            continue
        proyecto = nombre_proyecto(f.parent.name)
        if proyecto.startswith("private-tmp"):
            continue
        titulo, n_prompts, n_correcciones = "", 0, 0
        tool_por_id = {}
        coste_sesion = 0.0
        try:
            lineas = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with lineas:
            for linea in lineas:
                try:
                    r = json.loads(linea)
                except ValueError:
                    continue
                tipo = r.get("type")
                if tipo == "ai-title":
                    titulo = r.get("aiTitle") or titulo
                    continue
                if tipo == "cost-state":
                    coste_sesion = float(r.get("totalCostUSD") or 0)  # acumulado: vale el último
                    continue
                if tipo not in ("user", "assistant"):
                    continue
                ts = r.get("timestamp", "")
                if ts and ts[:19] < desde.isoformat()[:19]:
                    continue
                msg = r.get("message") or {}
                sub = r.get("isSidechain")

                if tipo == "assistant":
                    if r.get("attributionSkill"):
                        skills[r["attributionSkill"]] += 1
                    for b in msg.get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            nombre = b.get("name", "?")
                            tool_por_id[b.get("id")] = nombre
                            tools[nombre] += 1
                            if nombre == "Skill":
                                skills[str((b.get("input") or {}).get("skill"))] += 1
                    continue

                # user
                if r.get("isCompactSummary"):
                    compactaciones[proyecto] += 1
                    continue
                if r.get("toolDenialKind"):
                    pd = r.get("permissionDecision")
                    causa = (pd.get("classifierCategory") if isinstance(pd, dict) else None) or r["toolDenialKind"]
                    ids = [b.get("tool_use_id") for b in (msg.get("content") or []) if isinstance(b, dict)]
                    denegaciones[(tool_por_id.get(next(iter(ids), None), "?"), str(causa))] += 1
                    continue  # no contarla también como error de tool
                texto, es_resultado = texto_usuario(msg)
                if es_resultado:
                    for b in msg.get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                            c = b.get("content")
                            if isinstance(c, list):
                                c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                            m = re.sub(r"\?[^\s\"']*", "", str(c or ""))  # sin query de URLs
                            m = re.sub(r"\d+", "N", " ".join(m.split()))
                            m = corto(redactar(m), 60)
                            errores[(tool_por_id.get(b.get("tool_use_id"), "?"), m)] += 1
                    continue
                if sub or r.get("isMeta"):
                    continue
                origen = r.get("origin")
                if isinstance(origen, dict) and origen.get("kind") != "human":
                    continue  # subagentes, notificaciones de tareas
                if "[Request interrupted" in texto:
                    interrupciones[proyecto] += 1
                    continue
                cmd = re.search(r"<command-name>/?([^<]+)</command-name>", texto)
                if cmd:
                    comandos[cmd.group(1).strip()] += 1
                    continue
                if not texto.strip() or texto.lstrip().startswith(ETIQUETAS_SISTEMA):
                    continue
                limpio = redactar(texto)
                sin_pegado = re.sub(r"<pasted_content.*", "", limpio, flags=re.S)
                es_corr = bool(CORRECCION.search(sin_pegado[:300]))
                palabras = sin_pegado.lower().split()
                if n_prompts == 0 and len(palabras) >= 4 and palabras[0].strip(".,!") not in APROBACIONES:
                    aperturas[" ".join(palabras[:5])] += 1
                n_prompts += 1
                n_correcciones += es_corr
                prompts[proyecto].append((ts[:10], corto(sin_pegado, 320 if es_corr else 160), es_corr))
        coste[proyecto] += coste_sesion
        if n_prompts:
            sesiones.append((proyecto, titulo, n_prompts, n_correcciones))

    out = []
    w = out.append
    w(f"# Digest de sesiones desde {desde:%Y-%m-%d %H:%M}\n")
    w(f"{len(sesiones)} sesiones con mensajes tuyos. Secretos, emails y teléfonos redactados.\n")

    w("## Sesiones por proyecto (título · nº mensajes · nº correcciones)")
    por_p = collections.defaultdict(list)
    for p, t, n, c in sesiones:
        por_p[p].append((t, n, c))
    for p in sorted(por_p, key=lambda x: -sum(n for _, n, _ in por_p[x])):
        w(f"- **{p}**: " + "; ".join(f"{corto(redactar(t or 'sin título'), 60)} ({n}/{c})" for t, n, c in por_p[p][:12]))

    w("\n## Correcciones tuyas (señal de que algo se repite o sale mal)")
    for p, lista in prompts.items():
        corr = [x for x in lista if x[2]]
        if corr:
            w(f"### {p}")
            for fecha, t, _ in corr[:25]:
                w(f"- {fecha}: {t}")

    w("\n## Sesiones que arrancan con la misma petición (≥2)")
    for k, n in aperturas.most_common(40):
        if n >= 2:
            w(f"- {n}× «{k}…»")

    if interrupciones:
        w("\n## Interrupciones tuyas (Claude se iba por las ramas)")
        w(", ".join(f"{k} ({n})" for k, n in interrupciones.most_common()))

    w("\n## Coste por proyecto (USD, sesiones del periodo)")
    w(", ".join(f"{k} ({v:,.0f})" for k, v in coste.most_common(15) if v >= 1))

    w("\n## Errores de tools repetidos (≥2)")
    for (t, m), n in errores.most_common(40):
        if n >= 2:
            w(f"- {n}× `{t}`: {m}")

    w("\n## Permisos denegados (tool · causa)")
    for (t, causa), n in denegaciones.most_common(20):
        w(f"- {n}× `{t}` · {causa}")

    w("\n## Skills y comandos usados")
    w("- Skills: " + ", ".join(f"{k} ({n})" for k, n in skills.most_common(30)))
    w("- Comandos: " + ", ".join(f"/{k} ({n})" for k, n in comandos.most_common(30)))

    w("\n## Tools más usadas")
    w(", ".join(f"{k} ({n})" for k, n in tools.most_common(40)))

    if compactaciones:
        w("\n## Sesiones tan largas que se compactaron")
        w(", ".join(f"{k} ({n})" for k, n in compactaciones.most_common()))

    w("\n## Resto de mensajes (muestra, para contexto)")
    for p, lista in prompts.items():
        normales = [x for x in lista if not x[2]]
        if normales:
            w(f"### {p}")
            for fecha, t, _ in normales[-15:]:
                w(f"- {fecha}: {t}")

    texto = "\n".join(out)
    if len(texto) > MAX_DIGEST:
        texto = texto[:MAX_DIGEST] + "\n\n…(recortado: usa un rango de fechas más corto para ver el resto)"

    fugas = [p for p in INFALIBLES if re.search(p, texto)]
    if fugas:
        sys.exit(f"ABORTADO: el digest aún contiene algo con forma de secreto ({len(fugas)} patrones). No se ha escrito nada.")

    salida = ESTADO_DIR / f"digest-{dt.date.today()}.md"
    ESTADO_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    salida.chmod(0o600)
    print(f"{salida}  ({len(texto):,} caracteres, {len(sesiones)} sesiones)")


if __name__ == "__main__":
    main()
