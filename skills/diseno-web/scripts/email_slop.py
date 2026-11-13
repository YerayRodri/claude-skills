"""Detector de «olor a IA» para emails HTML (skill diseno-web).

Por qué existe: sloplint (Hallmark) está hecho para webs. En un email da ~90 % de falsos positivos (colores en línea,
:focus-visible, overflow-x, sello de Hallmark, meta description…) que son obligatorios o no aplican, y no comprueba
la anatomía de plantilla que delata un email generado. Este script:
  1. ejecuta sloplint y se queda solo con los avisos que sí valen en email;
  2. añade comprobaciones de estructura y de copy propias de email.

Uso: python3 email_slop.py <email.html> [...]      (sale con código 1 si hay algún FAIL)
"""
import html as H
import json, re, subprocess, sys, pathlib

SLOPLINT = pathlib.Path.home() / ".claude/skills/hallmark/scripts/sloplint.mjs"
# Gates de sloplint que en email no aplican o son obligatorios
IGNORE = {"48", "7a", "20", "26a", "26b", "34", "F18", "F23", "F22", "41"}
IGNORE_TXT = ("colour literal", "focus-visible", ":active", "overflow-x", "Hallmark stamp", "meta description")

COPY = [
    (r"→|->|»", "flecha pegada a un enlace o botón: el texto ya dice adónde lleva"),
    (r"…|\.\.\.", "puntos suspensivos retóricos"),
    (r"\b(no se olvida|inolvidable|experiencia única|vive la experiencia|lleva tu \w+ al siguiente nivel|"
     r"no es solo|más que un|se recuerdan? (toda la vida|siempre)|que no ocupa sitio|"
     r"descubre|sumérgete|déjate llevar|el plan perfecto|magia)\b", "frase hecha de copy generado"),
    (r"<h[12][^>]*>[^<]*\?</h[12]>", "titular en forma de pregunta (¿Para quién? ¿Y los peques?)"),
    (r"<h2[^>]*>\s*(Cómo funciona|Así es|Cómo lo organizamos|Para quién|Por qué)", "titular de plantilla"),
]
STRUCT = [
    (r"border-radius:\s*1[0-9]px[^\"]*\">\s*\d\s*</div>", "pasos con círculo numerado (anatomía «3 pasos»)"),
    # Mayúsculas grandes pueden ser de la marca (titulares de la web); lo que delata es la etiqueta pequeña y espaciada
    (r"font-size:\s*1[0-3]px;[^\"]*letter-spacing:\s*[1-9][^\"]*text-transform:\s*uppercase|"
     r"font-size:\s*1[0-3]px;[^\"]*text-transform:\s*uppercase[^\"]*letter-spacing:\s*[1-9]",
     "etiquetas pequeñas en versalitas espaciadas"),
    (r"(Recomendado|Más popular|Más vendido|Gomendatua|Best value)", "insignia de tarjeta de precios estilo SaaS"),
    (r">\s*[\U0001F300-\U0001FAFF☀-➿]\s*[^<]{2,30}</div>", "tile que empieza por emoji"),
    (r"<a [^>]*>\s*[\U0001F300-\U0001FAFF☀-➿]", "emoji dentro de un botón o enlace"),
]


def text_of(src):
    s = re.sub(r"(?s)<(style|script)[^>]*>.*?</\1>", "", src)
    return H.unescape(re.sub(r"<[^>]+>", " ", s))


def own_checks(src):
    out = []
    for rx, msg in STRUCT + COPY:
        hits = re.findall(rx, src, flags=re.I)
        if hits:
            out.append(("FAIL", msg, len(hits)))
    # tira de cifras: fila de 3+ celdas cortas en fondo oscuro justo bajo la foto
    if len(re.findall(r'<td width="33%" align="center" style="padding:18px', src)) >= 3:
        out.append(("FAIL", "tira de 3 cifras/datos bajo el hero (stat strip)", 1))
    n_btn = len(re.findall(r'border-radius:\d+px;[^"]*"><a ', src))
    words = len(text_of(src).split())
    if n_btn > 4:
        out.append(("WARN", f"{n_btn} botones: un email pide una acción, dos como mucho por idioma", n_btn))
    emojis = len(re.findall(r"[\U0001F300-\U0001FAFF]", text_of(src)))
    if emojis > 4:
        out.append(("WARN", f"{emojis} emojis en el cuerpo", emojis))
    bands = len(re.findall(r"background:#FFD54F;padding:16px", src))
    if bands > 2:
        out.append(("WARN", f"{bands} bandas de énfasis: si todo destaca, nada destaca", bands))
    out.append(("INFO", f"{words} palabras", 0))
    return out


def sloplint(path):
    if not SLOPLINT.exists():
        return []
    r = subprocess.run(["node", str(SLOPLINT), str(path)], capture_output=True, text=True)
    keep = []
    for line in (r.stdout + r.stderr).splitlines():
        m = re.match(r"\s+(FAIL|WARN|REFLEX)\s+(\S+)\s+:\d+\s+(.*)", line)
        if m and m.group(2) not in IGNORE and not any(t in m.group(3) for t in IGNORE_TXT):
            keep.append((m.group(1), "sloplint " + m.group(2) + ": " + m.group(3).split(" | fix")[0], 1))
    return keep


if __name__ == "__main__":
    bad = False
    for p in sys.argv[1:]:
        src = pathlib.Path(p).read_text()
        res = own_checks(src) + sloplint(p)
        print(f"\n{p}")
        for lvl, msg, n in res:
            print(f"  {lvl:5} {msg}" + (f"  (×{n})" if n > 1 else ""))
            bad |= lvl == "FAIL"
        fails = sum(1 for r in res if r[0] == "FAIL")
        print(f"  → {fails} FAIL")
    sys.exit(1 if bad else 0)
