# Agente de adaptación climática – Córdoba y región pampeana

Datos que consume el bot (n8n + Telegram) del agente de adaptación para productores agropecuarios de Córdoba, Buenos Aires, Santa Fe, Entre Ríos y La Pampa.

- `amenazas/indice.json`: lista de los 26 departamentos de Córdoba (`departamentos`) y de todas las provincias (`provincias`).
- `amenazas/<provincia>/amenazas_<departamento>.json` y `graficos/<provincia>/<departamento>_<tema>.png`: región pampeana (v0.6).
- `geo/departamentos_region.json`: límites simplificados (IGN) para ubicar al productor y filtrar alertas del SMN.
- `amenazas/amenazas_<departamento>.json`: niveles de amenaza (5 clases) e índices climáticos por escenario (SSP2-4.5, SSP5-8.5) y horizonte (2021-40, 2041-60, 2081-2100). Ver `amenazas/LEEME.md`.
- `graficos/<departamento>_<tema>.png`: gráficos para enviar por Telegram (temperatura, lluvia, heladas, olas_calor, frio_gdd, amenazas).
- `medidas/catalogo_medidas.json`: catálogo de medidas de adaptación con fuentes (IPCC AR6, FAO, CEPAL, INTA).
- `scripts/`: descarga (NEX-GDDP-CMIP6), cálculo de índices y agregación por departamento. `scripts/region_pampeana/`: procesamiento de la región pampeana.

Córdoba v0.5 y región pampeana v0.6, borradores en validación. INTA EEA Manfredi.
