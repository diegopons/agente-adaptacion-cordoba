# Amenazas climáticas por departamento (Córdoba)

Versión 0.5 (0.1 del 10/12/2026; SPEI, anomalías, heladas, olas de calor, horas de frío y grados-día agregados el 11/12/2026; temperaturas corregidas con estaciones INTA el 11/12/2026). Es un borrador para revisar antes de usarlo con productores.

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

- **Anomalías (v0.3):** `tmedia_*`, `tmax_*`, `tmin_*` (°C) y `lluvia_*` (mm), con sufijo `anual`, `djf` (verano, dic del año anterior), `mam`, `jja` o `son`. El cambio es respecto de 1995-2014; la lluvia trae además `cambio_pct` y `rango_cambio_pct`. Usan los 20 años continuos de cada período.
- **Heladas (v0.3):** Tmín < 0 °C. `helada_primera_doy` y `helada_ultima_doy` (día del año, promedio de los años con helada; el campo `fecha` da dd/mm), `periodo_libre_heladas` (días desde la última helada hasta la primera del año siguiente, máx. 365) y `anios_con_helada` (%). `fd` y `fd_late` siguen como antes.
- **Olas de calor (v0.3):** al menos 3 días seguidos con Tmáx y Tmín sobre el percentil 90 del día (ventana de 15 días, 1995-2014, de cada modelo), entre octubre y marzo, criterio tipo SMN. `olas_calor_n` (olas por temporada), `olas_calor_dias` (días en ola por temporada) y `olas_calor_duracion` (días por ola). Cada JSON tiene un bloque `definiciones` con estos criterios.
- **Gráficos (v0.3):** `graficos/<id>_temperatura.png`, `_lluvia.png`, `_heladas.png`, `_olas_calor.png` y `_amenazas.png` (1080 × 1350 px), generados con `scripts/graficos.py`.

- **Frío y grados-día (v0.4):** temperatura horaria estimada con Tmáx y Tmín (medio coseno, mínima a las 6 h y máxima a las 15 h). `horas_frio` (< 7,2 °C, 1/5 al 31/8), `horas_frio_0_7` (0 a 7,2 °C) y `unidades_frio_utah` (Utah modificado, sumas diarias negativas a 0). Grados-día con Tmedia: `gd10_anual`, `gd10_sep_abr` (verano y plagas), `gd5_anual` y `gd5_may_nov` (cultivos de invierno). Gráfico `graficos/<id>_frio_gdd.png`. Scripts `frio_gdd.py` y `deptos_frio.py`.

- **Corrección con estaciones INTA (v0.5):** NEX daba máximas de verano ~1,3 °C más altas y mínimas ~1,3 °C más altas que 6 estaciones INTA (Marcos Juárez, Manfredi, Villa Mercedes, Gral. Villegas, Las Rosas y Rafaela, 1995-2014, datos de SIGA). Por eso duplicaba los días > 35 °C y subestimaba las heladas. Se corrigen Tmáx y Tmín diarias con un corrimiento mensual por modelo (mediana de las 6 estaciones), igual en todos los períodos. Se recalcularon: `tx35_djf`, `tx35`, `txx`, `fd`, `fd_late`, `frost_before_apr20`, `gdd10`, `mani_tx35_dj`, `mani_frost_oct` y las clases de **calor** y **heladas**. Las temperaturas medias (`tmax_*`, `tmin_*`, `tmedia_*`), las fechas de helada, el período libre, `anios_con_helada`, las horas y unidades de frío y los grados-día `gd*` se ajustaron sumando el efecto de la corrección estimado con los años impares. **Sin corregir:** ITH y estrés térmico (con la corrección no mejoraba contra las estaciones), olas de calor (umbral relativo a cada modelo), SPEI y balance hídrico. Sierras y noroeste no tienen estaciones de control. Tablas en `validacion/estaciones_vs_nex.json` y scripts en `scripts/correccion_estaciones/`. De los gráficos solo se regeneró `_amenazas.png`; los de heladas y frío muestran valores absolutos sin corregir (los cambios valen igual).

## Pendientes de validación
- ERA5 resultó frío en máximas (sobre todo en sierras y Capital) y cálido en mínimas: no sirve como referencia para corregir. Falta validar con estaciones del oeste y las sierras (SMN Villa Dolores, Córdoba Obs., Pilar) y el ITH con humedad horaria.
- Regenerar los gráficos de heladas y frío con los valores corregidos.
- La clase de sequía se mueve mucho entre horizontes porque mezcla rangos de varios índices con señal débil. Conviene leerla junto con el cambio y el acuerdo entre modelos.
- Granizo y viento solo se tratan de forma cualitativa.
