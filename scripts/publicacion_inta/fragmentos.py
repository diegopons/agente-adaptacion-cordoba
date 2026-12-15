"""Arma los fragmentos buscables de la publicación INTA a partir de paginas.json.

Uso: python fragmentos.py paginas.json capitulos.json -o fragmentos.json
Cada fragmento tiene unas 180 palabras (~1.100 caracteres), corta en fin de
oración y repite la última oración del anterior para no perder contexto.
"""
import json, re, argparse

ap = argparse.ArgumentParser()
ap.add_argument("paginas")
ap.add_argument("capitulos")
ap.add_argument("-o", "--salida", default="fragmentos.json")
ap.add_argument("--max", type=int, default=1100, help="caracteres por fragmento")
a = ap.parse_args()

P = {int(k): v for k, v in json.load(open(a.paginas, encoding="utf-8")).items()}
C = json.load(open(a.capitulos, encoding="utf-8"))
caps = C["capitulos"]
saltar = set(C["paginas_divisoras"])
ORAC = re.compile(r"(?<=[.!?:;])\s+(?=[A-ZÁÉÍÓÚÑ¿¡•(\d])")

frags, faltan = [], []
for i, c in enumerate(caps):
    fin = (caps[i + 1]["pdf_ini"] - 1) if i + 1 < len(caps) else C["pdf_fin"]
    oraciones = []  # (texto, pagina_pdf)
    for pg in range(c["pdf_ini"], fin + 1):
        if pg in saltar:
            continue
        if pg not in P:
            faltan.append(pg)
            continue
        for o in ORAC.split(P[pg]):
            o = o.strip()
            if len(o) > 1:
                oraciones.append((o, pg))
    j, n = 0, 0
    while j < len(oraciones):
        trozo, k = [], j
        while k < len(oraciones) and (not trozo or sum(len(t) + 1 for t, _ in trozo) + len(oraciones[k][0]) <= a.max):
            trozo.append(oraciones[k]); k += 1
        texto = " ".join(t for t, _ in trozo)
        if len(texto) >= 120 or not frags or frags[-1]["capitulo"] != c["id"]:
            n += 1
            frags.append({
                "id": f"{c['id']}_{n:03d}",
                "capitulo": c["id"],
                "pag": [trozo[0][1] - 1, trozo[-1][1] - 1],  # páginas impresas
                "texto": texto,
            })
        else:  # resto muy corto: se suma al anterior
            frags[-1]["texto"] += " " + texto
            frags[-1]["pag"][1] = trozo[-1][1] - 1
        j = k - 1 if k - j > 1 and k < len(oraciones) else k  # solapa 1 oración

pub = dict(C["publicacion"])
salida = {
    "publicacion": pub,
    "capitulos": [{k: c[k] for k in ("id", "num", "titulo", "autores", "eje")} for c in caps],
    "paginas_pdf_faltantes": sorted(set(faltan)),
    "fragmentos": frags,
}
json.dump(salida, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(frags)} fragmentos; páginas faltantes: {len(set(faltan))}")
