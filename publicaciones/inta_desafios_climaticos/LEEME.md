# Publicación INTA: base de consulta del bot

Fragmentos de texto del libro **"El sector agropecuario frente a los desafíos climáticos y productivos"**
(Romaniuk, R. I.; Costantini, A. O.; Taboada, M. A., comps. Ediciones INTA, Colección Divulgación, 2026.
ISBN 978-987-679-409-1). Publicación del INTA financiada por el Estado Nacional (Ley 26.899 de acceso abierto).
Todos los derechos y la autoría son de sus autores y del INTA; acá solo se guarda el texto partido en
fragmentos para que el bot pueda buscarlo y citarlo con capítulo y página.

## Archivo

`fragmentos.json`:
- `publicacion`: datos bibliográficos y cita sugerida.
- `capitulos`: id (`c01` a `c17`), título, autores y eje temático.
- `fragmentos`: `id`, `capitulo`, `pag` (páginas impresas del libro, desde-hasta) y `texto` (~1.100 caracteres). Son 746 fragmentos de los 17 capítulos (págs. 17 a 378, sin la bibliografía).
- `paginas_pdf_faltantes`: páginas del PDF que todavía no están cargadas.

El bot lo usa con la herramienta `publicacion_inta` (workflow de n8n "Publicación INTA - búsqueda de
fragmentos"), que hace una búsqueda por palabras clave (BM25, sin embeddings ni servicios pagos) y le
devuelve al modelo los 4 fragmentos más relevantes.

## Cómo se regenera

```
pdftotext libro.pdf libro.txt   # luego marcar cada página (separador \f) con [**Page N**]()
python scripts/publicacion_inta/paginas.py libro_marcado.txt -o paginas.json
python scripts/publicacion_inta/fragmentos.py paginas.json scripts/publicacion_inta/capitulos.json -o publicaciones/inta_desafios_climaticos/fragmentos.json
node scripts/publicacion_inta/probar.js scripts/publicacion_inta/buscar.js publicaciones/inta_desafios_climaticos/fragmentos.json "heladas en trigo"
```
