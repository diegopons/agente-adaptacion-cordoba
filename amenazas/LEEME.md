# Amenazas climáticas por departamento (Córdoba)

Versión 0.2 (0.1 del 10/12/2026, SPEI agregado el 11/12/2026). Es un borrador para revisar antes de usarlo con productores.

- **Datos:** NASA NEX-GDDP-CMIP6 (diarios, con corrección de sesgo, 0,25°). Modelos: ACCESS-CM2, GFDL-ESM4, MPI-ESM1-2-HR, MRI-ESM2-0 y NorESM2-MM. Variables: tasmax, tasmin, pr y hurs.
- **Períodos:** referencia 1995-2014. Horizontes: corto 2021-2040, medio 2041-2060 y largo 2081-2100. Escenarios: SSP2-4.5 y SSP5-8.5. Se usan años impares (10 por período).
- **Departamentos:** promedio ponderado por área de las celdas, con `departamentos_CBA_posgar2007_5345` del Drive de Diego.
- **Ensamble:** mediana de los 5 modelos. El rango del cambio va del percentil 10 al 90 entre modelos. "modelos_de_acuerdo" indica cuántos modelos coinciden en el signo del cambio.
- **ETP:** Hargreaves.
- **ITH:** se calcula con la temperatura media y la humedad relativa media diaria.
- **Frecuencias:** se cuentan los años bajo el percentil 20 de la referencia de cada modelo, por eso valen 20 % por construcción en el período histórico.
- **Niveles de amenaza (5 clases):** son los quintiles del puntaje de cada amenaza, con los 26 departamentos y los 7 períodos juntos. El puntaje es el rango percentil medio de sus índices. Así, el nivel sube cuando la amenaza crece en el tiempo.
- **SPEI (agregado el 11/12/2026):** SPEI-3 y SPEI-12 con P − ETP mensual (Hargreaves), distribución logística generalizada ajustada por L-momentos, calibrado en 1995-2014 de cada modelo. A diferencia del resto, usa los 20 años continuos de cada período (más el año previo para acumular). En el histórico, la frecuencia de SPEI ≤ −1 vale entre 16 y 20 % por construcción. Índices nuevos: `spei12_media`, `spei12_freq_seca`, `spei12_freq_severa`, `spei12_freq_humeda`, `spei12_dur_max`, `spei3_freq_seca`, `spei3_freq_humeda`, `spei3_feb`, `spei3_mar_mani_freq_seca`. Scripts: `fetch_spei.py`, `spei.py`, `deptos_spei.py`.
- **Sequía:** el puntaje es 50 % SPEI (frecuencia de SPEI-12 y SPEI-3 ≤ −1) y 50 % los índices anteriores (balance dic-mar, días secos, veranos secos).
- **Exceso hídrico:** 50 % frecuencia de SPEI-12 ≥ 1 y 50 % lluvia anual. Cada amenaza lista sus índices en `indices_usados`.

## Pendientes de validación
- Comparar con ERA5 y estaciones (SMN/INTA). Los días con TX > 35 °C en el sudeste parecen altos para el período histórico.
- La clase de sequía se mueve mucho entre horizontes porque mezcla rangos de varios índices con señal débil. Conviene leerla junto con el cambio y el acuerdo entre modelos.
- Granizo y viento solo se tratan de forma cualitativa.
