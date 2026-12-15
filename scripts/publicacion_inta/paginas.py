"""Convierte el texto de la publicación (formato de Google Drive, con marcas
"[**Page N**]()") en un JSON {pagina_pdf: texto_limpio}.

Uso: python paginas.py texto1.txt [texto2.txt ...] -o paginas.json
Si hay varias partes, las páginas repetidas se toman de la primera.
"""
import json, re, sys, argparse

ap = argparse.ArgumentParser()
ap.add_argument("textos", nargs="+")
ap.add_argument("-o", "--salida", default="paginas.json")
ap.add_argument("--desfase", type=int, default=0,
                help="sumar a N si la parte empieza en otra página del PDF")
a = ap.parse_args()

MARCA = re.compile(r"\[\*\*Page (\d+)\*\*\]\(\)")


def limpiar(t):
    lineas = []
    for l in t.splitlines():
        s = l.strip()
        if not s or s in ("-----", "|  |", "| :-: |", "[^](#8)", "^"):
            continue
        if re.fullmatch(r"\d{1,3}", s):  # número de página impreso
            continue
        if s.startswith("|") and s.endswith("|"):
            continue
        lineas.append(s)
    txt = "\n".join(lineas)
    txt = re.sub(r"(\w)-\n(\w)", r"\1\2", txt)        # palabras cortadas
    txt = txt.replace("\n", " ")
    txt = re.sub(r"\*+", "", txt)                     # cursivas/negritas
    txt = re.sub(r"\[([^\]]*)\]\(#?\d*\)", r"\1", txt)  # enlaces internos
    txt = txt.replace("\\-", "-")
    return re.sub(r"\s+", " ", txt).strip()


paginas = {}
for f in a.textos:
    t = open(f, encoding="utf-8").read()
    partes = MARCA.split(t)
    for i in range(1, len(partes), 2):
        n = int(partes[i]) + a.desfase
        if n not in paginas:
            paginas[n] = limpiar(partes[i + 1])
json.dump({str(k): v for k, v in sorted(paginas.items())}, open(a.salida, "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)
print(f"{len(paginas)} páginas ({min(paginas)}-{max(paginas)}) -> {a.salida}")
