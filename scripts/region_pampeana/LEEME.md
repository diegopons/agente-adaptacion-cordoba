# Scripts de la región pampeana (datos v0.6)

Orden de ejecución:

1. `fetch_ar.py 16`: baja NEX-GDDP-CMIP6 (5 modelos; pr, tasmax, tasmin en años continuos y hurs en años impares) y guarda un recorte de toda Argentina en int16 (`/tmp/p/sub`). Sirve también para extender al resto del país.
2. `siga_pamp.py`: baja los datos diarios 1995-2014 de las estaciones convencionales INTA desde la API pública de SIGA (el nombre del `.php` cambia; se busca en `https://siga.inta.gob.ar/js/urlserver.js`).
3. Límites: capa `ign:departamento` del WFS del IGN (`https://wms.ign.gob.ar/geoserver/ows`), un pedido por provincia con `CQL_FILTER=in1 LIKE '06%'` (BA), `82%` (SF), `30%` (ER), `42%` (LP) y `14%` (Córdoba), guardado en `/tmp/p/geo/d_<código>.json`.
4. `pesos_pamp.py`: fracción de área de cada celda de 0,25° en cada departamento.
5. `off_estaciones.py`: corrimiento mensual de Tmáx y Tmín por modelo y estación, interpolado por distancia inversa, con validación cruzada (`validacion/estaciones_pampeana_vs_nex.json`).
6. `proc.py`: todos los índices por celda y modelo (los de `indices.py`/`aggregate.py`, `anomalias.py`, `frio_gdd.py` y `spei.py` de Córdoba) con la corrección aplicada a los datos diarios.
7. `deptos_pamp.py <repo>/amenazas`: promedios por departamento, ensamble, clases y JSON (mismo formato que Córdoba v0.5).
8. `graf_pamp.py <repo>/amenazas <repo>/graficos`: gráficos por departamento (copia de `graficos.py`).
9. `indice_region.py <repo>/amenazas` y `geo_bot.py <repo>/geo/departamentos_region.json`: índice y límites simplificados para el bot.
10. `patch_bot.py`: adapta los workflows vigentes de n8n para elegir provincia y departamento.
