# SPEI-3 y SPEI-12 en Córdoba: resumen

11/12/2026. Borrador para revisión.

## Qué se hizo
- Se calcularon SPEI-3 (sequía estacional) y SPEI-12 (sequía anual) con los mismos 5 modelos NEX-GDDP-CMIP6, SSP2-4.5 y SSP5-8.5, y horizontes 2021-40, 2041-60 y 2081-2100.
- Se usó P − ETP mensual (Hargreaves, igual que el balance que ya estaba), distribución logística generalizada por L-momentos y calibración en 1995-2014 de cada modelo.
- El SPEI necesita meses continuos, así que se bajaron los 20 años de cada período (antes había solo años impares).
- Los 26 JSON tienen 9 índices nuevos, con valor, cambio, rango entre modelos (p10-p90) y acuerdo de signo. Las amenazas "sequía" y "exceso hídrico" se reclasificaron con SPEI (50 % SPEI y 50 % los índices anteriores).

## Qué muestra (mediana de los 26 departamentos, cambio respecto de 1995-2014)

| Índice | Histórico | 4.5 corto | 4.5 largo | 8.5 medio | 8.5 largo |
|---|---|---|---|---|---|
| Meses con SPEI-12 ≤ −1 (%) | 18 | −2,9 | +0,3 | −1,5 | +3,5 |
| Meses con SPEI-12 ≤ −1,5, severa (%) | 5,2 | −1,6 | +0,9 | +1,6 | +0,8 |
| Meses con SPEI-3 ≤ −1 (%) | 16,8 | +2,5 | +5,4 | +5,4 | +5,7 |
| Meses con SPEI-12 ≥ 1, exceso (%) | 16,6 | −1,6 | +2,0 | −4,4 | +1,6 |

1. **La señal más firme es la sequía estacional (SPEI-3).** A fin de siglo sube unos 5 puntos (de 17 % a 22 % de los meses) y 4 o 5 modelos coinciden en 22 a 24 de los 26 departamentos. Es lo que más conviene usar en el chat.
2. **La sequía anual (SPEI-12) casi no cambia en promedio.** En el corto plazo incluso baja un poco, porque los modelos dan décadas algo más húmedas. A fin de siglo con SSP5-8.5 sube en el centro, norte y este (Capital, Colón, Totoral, Santa María, Río Primero: +6 a +10 puntos). Pero en general solo 3 de 5 modelos coinciden.
3. **Hay un gradiente espacial.** Los únicos departamentos donde los 5 modelos coinciden en más sequía anual a fin de siglo (SSP5-8.5) son Marcos Juárez y San Justo. En el sudoeste (General Roca, Río Cuarto y Pte. Roque Sáenz Peña) la sequía anual tiende a bajar.
4. **Sequías severas en SSP5-8.5 a mitad de siglo:** +1,6 puntos, con 4 o 5 modelos de acuerdo en 14 departamentos.
5. **Maní (SPEI-3 de ene-mar):** no hay una tendencia robusta. Lo más notorio es +5,6 puntos en el corto plazo SSP2-4.5, con acuerdo en 12 departamentos.

## Cuidado al usarlo
- La señal de sequía sigue siendo débil y depende del modelo. Conviene que el agente diga "más sequías estacionales" con confianza y "más sequías anuales" solo con el acuerdo entre modelos al lado.
- La clase de sequía (muy baja a muy alta) cambia en 119 de las 182 combinaciones de departamento y período, y salta bastante entre horizontes. Esto pasa porque es un ranking de índices con señal chica. Mejor mostrarla junto con el cambio y el acuerdo.
- En el histórico, la frecuencia de SPEI ≤ −1 vale entre 16 y 20 % por construcción (20 años de calibración).
- Falta validar contra ERA5 y estaciones.

Archivos: JSON en `datos/amenazas/` (índices `spei*`), método en `LEEME.md`, scripts `fetch_spei.py`, `spei.py` y `deptos_spei.py` en `datos/scripts/`. Los JSON anteriores (sin SPEI) quedaron en `v0.1_sin_spei/`.
