import json
F={
 "PNA":{"titulo":"Plan Nacional de Adaptación y Mitigación al CC (2022)","url":"https://drive.google.com/file/d/17ZCvD5RSQW41Duc7ZadXldqx7UIVxN4m/view"},
 "CAF":{"titulo":"Fortalecimiento de la resiliencia de la agricultura familiar, NO de Córdoba (propuesta CAF)","url":"https://drive.google.com/file/d/1UvdUz3rJLa7YyG18WcicREIAW_r49mwP/view"},
 "TALLER":{"titulo":"Impactos y adaptación - agricultura (taller, priorización de medidas)","url":"https://drive.google.com/file/d/1--s3qVnY2IHme4F-is-7bgrI3ceN5usg/view"},
 "RESIL":{"titulo":"Proyecto Resilientes INTA (Argentina UC Davis - Adaptación)","url":"https://drive.google.com/file/d/1kCPJ8v3busHxLjtN29ADbwXrh789BQXj/view"},
 "SOL8":{"titulo":"Solución 8: riesgos climáticos en horticultura y ganadería (INTA-CIPAV, 2021)","url":"https://drive.google.com/file/d/1OSG_gNNIZA-fxGlQv8KChpnkW78F84Po/view"},
 "PONS":{"titulo":"Mitigación y adaptación de la producción agrícola, ganadera y forestal (Pons, INTA Manfredi)","url":"https://drive.google.com/file/d/1LJ9UMrjNIJAWv-tcwPRIIjUBDb28panT/view"},
 "CEPAL":{"titulo":"Medidas de adaptación y mitigación frente al CC en ALC (CEPAL)","url":"https://drive.google.com/file/d/12mmvw7HxKJfGsO6ZtwWVqmAF57ZzmDPv/view"},
}
# amenazas: sequia, calor, estres_termico_ganado, lluvias_intensas, heladas, granizo, incendios
M=[
("Ajustar fecha de siembra y elección de cultivo/variedad según pronóstico estacional",["sequia","calor","heladas"],["agricultura","mani"],"corto","bajo","Usar pronósticos y proyecciones para mover la fecha de siembra, elegir ciclo y cultivo y rotar con ganadería.",[("CEPAL","cuadro Argentina, sector agropecuario, p. 41"),("CEPAL","medidas de adaptación en la agricultura")]),
("Variedades tolerantes a calor y sequía",["sequia","calor"],["agricultura","mani","horticultura"],"medio","bajo","Adoptar variedades y ajustar paquetes tecnológicos a las condiciones futuras.",[("CEPAL","cuadro Argentina, p. 41"),("CEPAL","medidas de adaptación en la agricultura")]),
("Cultivos de cobertura y rotaciones con gramíneas",["sequia","lluvias_intensas"],["agricultura","mani"],"corto","medio","Cubierta vegetal entre cultivos para infiltración, menos erosión y más carbono; rotaciones soja-maíz-trigo frente a monocultivo.",[("PONS","manejo de cultivos"),("TALLER","priorización")]),
("Siembra directa y cobertura de rastrojos",["sequia","lluvias_intensas","calor"],["agricultura","mani"],"corto","bajo","Reducir o eliminar laboreo para conservar agua y suelo. En maní, ver manejo de rastrojo antes y después del arrancado.",[("PONS","laboreo"),("CEPAL","uso e incorporación de residuos agrícolas")]),
("Riego complementario con evaluación de agua subterránea",["sequia","calor"],["agricultura","horticultura","ganaderia"],"medio","alto","Cuantificar cantidad y calidad del agua subterránea antes de regar pasturas o cultivos en sequía.",[("CEPAL","cuadro Argentina, p. 41")]),
("Riego por goteo o subterráneo",["sequia","calor"],["horticultura"],"corto","medio","Mayor eficiencia de uso del agua en huertas y frutales.",[("CAF","componente de prácticas"),("RESIL","medidas implementadas")]),
("Cosecha y almacenamiento de agua (cisternas de placa, reservorios)",["sequia"],["horticultura","ganaderia"],"corto","medio","Captar lluvia de techos y escorrentía para consumo, animales y riego.",[("RESIL","medidas implementadas")]),
("Bombeo solar",["sequia"],["ganaderia","horticultura"],"corto","medio","Bombas fotovoltaicas para aguadas y riego en campos sin red eléctrica.",[("RESIL","medidas implementadas")]),
("Mulching y aumento de materia orgánica",["sequia","calor"],["horticultura"],"corto","bajo","Cobertura del suelo y compost para retener humedad y bajar la temperatura del suelo.",[("CAF","componente de prácticas"),("RESIL","medidas implementadas"),("CEPAL","compostaje")]),
("Malla antigranizo e invernaderos",["granizo","heladas","calor"],["horticultura"],"corto","alto","Protección física de cultivos intensivos.",[("CAF","componente de prácticas"),("RESIL","medidas implementadas")]),
("Seguro agrícola contra granizo y sequía",["granizo","sequia","heladas"],["agricultura","mani"],"corto","medio","Transferir el riesgo. Revisar cobertura multirriesgo disponible en la zona.",[("TALLER","priorización")]),
("Sombra y agua para el ganado (forestación de potreros, media sombra)",["estres_termico_ganado","calor"],["ganaderia"],"corto","medio","Reducir el estrés por calor (ITH alto) con sombra, aguadas suficientes y manejo horario.",[("PONS","agroforestación"),("CAF","agroforestería")]),
("Sistemas silvopastoriles y cortinas forestales",["estres_termico_ganado","calor","sequia","lluvias_intensas"],["ganaderia","agricultura"],"largo","medio","Árboles en potreros o franjas: sombra, menos viento y erosión, más retención de agua.",[("PONS","agroforestación"),("CAF","agroforestería"),("CEPAL","diversificación")]),
("Ajuste de carga animal y reservas forrajeras",["sequia","incendios"],["ganaderia"],"corto","bajo","Bajar la carga ante sequía, guardar reservas y manejar el pasto para reducir combustible y riesgo de incendio.",[("CAF","carga ganadera y prevención de incendios"),("CEPAL","rebrote de pasturas, p. 41")]),
("Cortafuegos y quemas controladas o evitar quemas",["incendios"],["ganaderia","agricultura"],"corto","bajo","Evitar la quema no controlada como práctica de manejo.",[("PNA","riesgo de incendios, todas las regiones")]),
("Conservación de suelos en microcuencas (terrazas, canales, cultivos en contorno)",["lluvias_intensas"],["agricultura","mani"],"medio","medio","Manejar escurrimientos y erosión hídrica a escala de lote y cuenca.",[("CAF","restauración de microcuencas"),("CEPAL","obras de conducción y retención de excedentes, p. 41")]),
("Diversificación: policultivos, cultivos intercalados, integración agrícola-ganadera",["sequia","calor","granizo"],["agricultura","horticultura","ganaderia"],"medio","bajo","Repartir el riesgo entre actividades y fechas.",[("CEPAL","medidas de adaptación en la agricultura"),("RESIL","policultivos"),("CAF","intercropping")]),
("Monitoreo de plagas y enfermedades",["calor","lluvias_intensas"],["agricultura","mani","horticultura"],"corto","bajo","Más calor y humedad cambian la presión de plagas: monitorear y usar umbrales.",[("CAF","monitoreo de plagas"),("CEPAL","plagas y enfermedades, p. 41")]),
("Alerta temprana y mesas técnicas agroclimáticas",["sequia","heladas","granizo","lluvias_intensas","calor"],["todas"],"corto","bajo","Recibir alertas y participar en mesas locales con INTA, municipio y productores.",[("CAF","alerta temprana y mesas agroclimáticas"),("PNA","sistemas de alerta temprana")]),
("Protección contra heladas tardías (riego por aspersión, coberturas, elección de lote)",["heladas"],["horticultura","agricultura"],"corto","medio","Evitar bajos fríos y proteger en noches de riesgo.",[("TALLER","priorización")]),
("Análisis participativo del riesgo climático del campo",["todas"],["todas"],"corto","bajo","Recorrer amenazas, exposición, sensibilidad y capacidad con la familia y el técnico para elegir medidas.",[("SOL8","metodología")]),
("Maní: fecha de siembra y ciclo según balance hídrico de feb-mar",["sequia","calor"],["mani"],"corto","bajo","El llenado de granos en feb-mar es el período crítico de agua. Ubicar el ciclo para que no coincida con el déficit proyectado.",[("TALLER","priorización")]),
("Maní: planificar arrancado y secado ante lluvias intensas y heladas tempranas",["lluvias_intensas","heladas"],["mani"],"corto","bajo","Anticipar ventanas de arrancado y secado en andana para evitar pérdidas por lluvias o una helada antes del 20/4.",[("TALLER","priorización")]),
]
out={"version":"0.1","fecha":"2026-12-10","nota":"Borrador para revisión de Diego. Las páginas solo figuran cuando se pudieron verificar.","fuentes":F,"medidas":[]}
for i,(n,a,act,pl,c,d,fu) in enumerate(M,1):
    out["medidas"].append({"id":f"M{i:02d}","medida":n,"amenazas":a,"actividad":act,"plazo":pl,"costo":c,"descripcion":d,"fuentes":[{"fuente":k,"ubicacion":u} for k,u in fu]})
json.dump(out,open("/mnt/project-files/agente-climatico/catalogo_medidas.json","w"),ensure_ascii=False,indent=1)
print(len(M))
