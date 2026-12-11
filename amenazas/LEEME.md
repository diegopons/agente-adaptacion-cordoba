# Amenazas climáticas por departamento (Córdoba)

Versión 0.1, generada el 10/12/2026. Es un borrador para revisar antes de usarlo con productores.

- **Datos:** NASA NEX-GDDP-CMIP6 (diarios, con corrección de sesgo, 0,25°). Modelos: ACCESS-CM2, GFDL-ESM4, MPI-ESM1-2-HR, MRI-ESM2-0 y NorESM2-MM. Variables: tasmax, tasmin, pr y hurs.
- **Períodos:** referencia 1995-2014. Horizontes: corto 2021-2040, medio 2041-2060 y largo 2081-2100. Escenarios: SSP2-4.5 y SSP5-8.5. Se usan años impares (10 por período).
- **Departamentos:** promedio ponderado por área de las celdas, con `departamentos_CBA_posgar2007_5345` del Drive de Diego.
- **Ensamble:** mediana de los 5 modelos. El rango del cambio va del percentil 10 al 90 entre modelos. "modelos_de_acuerdo" indica cuántos modelos coinciden en el signo del cambio.
- **ETP:** Hargreaves.
- **ITH:** se calcula con la temperatura media y la humedad relativa media diaria.
- **Frecuencias:** se cuentan los años bajo el percentil 20 de la referencia de cada modelo, por eso valen 20 % por construcción en el período histórico.
- **Niveles de amenaza (5 clases):** son los quintiles del puntaje de cada amenaza, con los 26 departamentos y los 7 períodos juntos. El puntaje es el rango percentil medio de sus índices. Así, el nivel sube cuando la amenaza crece en el tiempo.
- **Exceso hídrico:** se aproxima con la lluvia anual. Falta un SPEI-12 propiamente dicho.

## Pendientes de validación
- Comparar con ERA5 y estaciones (SMN/INTA). Los días con TX > 35 °C en el sudeste parecen altos para el período histórico.
- Calcular SPEI-3 y SPEI-12.
- Granizo y viento solo se tratan de forma cualitativa.
