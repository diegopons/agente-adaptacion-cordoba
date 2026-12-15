# Adapta los workflows vigentes del bot para Córdoba + región pampeana (provincia + departamento).
# Uso: python3 patch_bot.py <workflow_principal.json> <workflow_smn.json> <carpeta_salida>
import json, sys, os, re
from collections import defaultdict
WP,WS,OUT=sys.argv[1:4]
META=json.load(open("/tmp/p/deptos_meta.json"))
PN={"cordoba":"Córdoba","buenos_aires":"Buenos Aires","santa_fe":"Santa Fe","entre_rios":"Entre Ríos","la_pampa":"La Pampa"}
ids=defaultdict(list)
for k,v in META.items(): ids[v["provincia_id"]].append(v["id"])
def rep(s,a,b,count=1):
    assert a in s, ("no encontrado", a[:80]); return s.replace(a,b,count)
# ---------------- workflow principal ----------------
W=json.load(open(WP)); w=W[0] if isinstance(W,list) else W
w["name"]="Agente climático Córdoba y región pampeana - Telegram (polling)"
N={n["name"]:n for n in w["nodes"]}
# consultar_amenazas: id "provincia/departamento"; Córdoba sigue funcionando con el id solo
ca=N["consultar_amenazas"]["parameters"]
ca["toolDescription"]=("Devuelve las amenazas climáticas de un departamento (o partido) de Córdoba, Buenos Aires, Santa Fe, Entre Ríos o La Pampa: nivel (muy baja a muy alta) por escenario (ssp245, ssp585) "
 "y horizonte (corto, medio, largo) frente al histórico, con los índices que usa cada amenaza (indices_usados), y los indicadores (incluido SPEI-3 y SPEI-12) con valor, cambio, rango_cambio "
 "(percentiles 10-90 entre modelos) y modelos_de_acuerdo. Usalo con el id completo provincia/departamento, por ejemplo cordoba/rio_cuarto, buenos_aires/pergamino o santa_fe/general_lopez.")
ca["url"]=("={{ $('Config').first().json.datos_url }}/amenazas/{{ $fromAI('departamento_id', 'id completo provincia/departamento en minúsculas y con guiones bajos, por ejemplo cordoba/rio_cuarto o buenos_aires/pergamino', 'string')"
 ".trim().toLowerCase().replace(/^cordoba\\//, '').replace(/^([a-z_]+)\\/([a-z0-9_]+)$/, '$1/amenazas_$2').replace(/^([a-z0-9_]+)$/, 'amenazas_$1') }}.json")
# pronóstico y alertas
pa=N["pronostico_y_alertas"]["parameters"]
pa["description"]=rep(pa["description"],"para un departamento de Córdoba","para un departamento de Córdoba, Buenos Aires, Santa Fe, Entre Ríos o La Pampa")
pa["description"]=rep(pa["description"],"Parámetro: departamento_id (por ejemplo rio_segundo).","Parámetro: departamento_id con el id completo provincia/departamento (por ejemplo cordoba/rio_segundo o la_pampa/maraco).")
pa["workflowInputs"]["value"]["departamento_id"]="={{ $fromAI('departamento_id', 'id completo provincia/departamento, por ejemplo cordoba/rio_segundo o buenos_aires/azul', 'string') }}"
# Separar mensajes: ubicación compartida fuera de Córdoba -> busca en los límites de la región publicados en GitHub Pages
sm=N["Separar mensajes"]["parameters"]
c=sm["jsCode"]
c=rep(c,"function departamento(lat, lon) { for (const [id, polys] of Object.entries(DEPTOS)) for (const pol of polys) if (dentro(lon, lat, pol[0]) && !pol.slice(1).some((h) => dentro(lon, lat, h))) return id; return null; }",
"function departamento(lat, lon) { for (const [id, polys] of Object.entries(DEPTOS)) for (const pol of polys) if (dentro(lon, lat, pol[0]) && !pol.slice(1).some((h) => dentro(lon, lat, h))) return id; return null; }\n"
"// Región pampeana: límites simplificados del IGN publicados con los datos (geo/departamentos_region.json). Se bajan solo si hace falta.\n"
"let REGION = null;\n"
"async function departamentoRegion(lat, lon) {\n"
"  if (!REGION) { try { REGION = await this.helpers.httpRequest({ url: $('Config').first().json.datos_url + '/geo/departamentos_region.json', json: true, timeout: 20000 }); } catch (e) { REGION = {}; } }\n"
"  for (const [key, d] of Object.entries(REGION)) for (const pol of d.poligonos) if (dentro(lon, lat, pol[0]) && !pol.slice(1).some((h) => dentro(lon, lat, h))) return { key, nombre: d.nombre, provincia: d.provincia };\n"
"  return null;\n"
"}")
c=rep(c,"""    const id = departamento(m.location.latitude, m.location.longitude);
    texto = id
      ? '[ubicación compartida] Por la ubicación que compartí, el campo queda en el departamento ' + NOMBRES[id] + ' (id ' + id + ').'
      : '[ubicación compartida] La ubicación que compartí queda fuera de la provincia de Córdoba.';""",
"""    const id = departamento(m.location.latitude, m.location.longitude);
    const reg = id ? null : await departamentoRegion.call(this, m.location.latitude, m.location.longitude);
    texto = id
      ? '[ubicación compartida] Por la ubicación que compartí, el campo queda en el departamento ' + NOMBRES[id] + ', Córdoba (id cordoba/' + id + ').'
      : reg
        ? '[ubicación compartida] Por la ubicación que compartí, el campo queda en ' + (reg.provincia === 'Buenos Aires' ? 'el partido ' : 'el departamento ') + reg.nombre + ', ' + reg.provincia + ' (id ' + reg.key + ').'
        : '[ubicación compartida] La ubicación que compartí queda fuera de Córdoba, Buenos Aires, Santa Fe, Entre Ríos y La Pampa.';""")
sm["jsCode"]=c
# Partir respuesta: gráfico según "📍 Departamento (Provincia) ·"
pr=N["Partir respuesta"]["parameters"]; c=pr["jsCode"]
c=rep(c,"""  const m = t.match(/📍\\s*([^·\\n]+)·/);
  if (!m) return null;
  const nom = norm(m[1].trim());
  const id = Object.keys(NOMBRES).find((k) => norm(NOMBRES[k]) === nom);
  if (!id) return null;""",
"""  const m = t.match(/📍\\s*([^·\\n(]+?)\\s*(?:\\(([^)\\n]+)\\))?\\s*·/);
  if (!m) return null;
  const slug = (s) => norm(s).replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
  const prov = m[2] ? slug(m[2]) : 'cordoba';
  let id;
  if (prov === 'cordoba') { const nom = norm(m[1].trim()); id = Object.keys(NOMBRES).find((k) => norm(NOMBRES[k]) === nom); if (!id) return null; }
  else { if (!['buenos_aires', 'santa_fe', 'entre_rios', 'la_pampa'].includes(prov)) return null; id = prov + '/' + slug(m[1].replace(/^(partido|departamento)\\s+(de\\s+)?/i, '')); }""")
pr["jsCode"]=c
# calcular_vulnerabilidad: actividad cultivos de invierno (trigo, cebada)
cv=N["calcular_vulnerabilidad"]["parameters"]; c=cv["jsCode"]
c=rep(c,"  mani:            { sequia: 1.0, calor: 1.0, heladas: 1.0, lluvias_intensas: 1.0, exceso_hidrico: 0.7, estres_termico_ganado: 0.0 },",
"  mani:            { sequia: 1.0, calor: 1.0, heladas: 1.0, lluvias_intensas: 1.0, exceso_hidrico: 0.7, estres_termico_ganado: 0.0 },\n  cultivos_invierno: { sequia: 0.9, calor: 0.8, heladas: 1.0, lluvias_intensas: 0.6, exceso_hidrico: 0.8, estres_termico_ganado: 0.0 },")
c=c.replace("Usá claves agricultura, mani, ganaderia_carne, tambo con 1 si la hace.","Usá claves agricultura, mani, cultivos_invierno, ganaderia_carne, tambo con 1 si la hace.")
cv["jsCode"]=c
# prompt
ag=N["Agente climático"]["parameters"]["options"]; s=ag["systemMessage"]
s=rep(s,"ayuda a productores agropecuarios de la provincia de Córdoba a entender","ayuda a productores agropecuarios de Córdoba y de la región pampeana (Buenos Aires, Santa Fe, Entre Ríos y La Pampa) a entender")
s=rep(s,"Son la versión v0.5: las temperaturas máximas y mínimas diarias de los modelos están corregidas con 6 estaciones del INTA (Marcos Juárez, Manfredi, Villa Mercedes, General Villegas, Las Rosas y Rafaela, 1995-2014).",
 "Son la versión v0.6: las temperaturas máximas y mínimas diarias de los modelos están corregidas con estaciones del INTA (1995-2014). En Córdoba, con 6 estaciones (Marcos Juárez, Manfredi, Villa Mercedes, General Villegas, Las Rosas y Rafaela); en Buenos Aires, Santa Fe, Entre Ríos y La Pampa, con las estaciones INTA de la región y una corrección que cambia según la zona. El oeste de La Pampa no tiene estaciones cerca, así que ahí los datos son menos seguros.")
i=s.index("DEPARTAMENTOS (id: nombre)"); j=s.index("UBICACIÓN COMPARTIDA")
cord=s[i:j].strip().split("\n")[1:]
lines=["DEPARTAMENTOS Y PARTIDOS (el id completo es provincia/departamento; en Buenos Aires se dicen partidos)",
 "Córdoba (cordoba/...): "+", ".join(f"{l.split(':')[0].strip()}" for l in cord if ":" in l)]
for p in ["buenos_aires","santa_fe","entre_rios","la_pampa"]:
    lines.append(f"{PN[p]} ({p}/...): "+", ".join(sorted(ids[p])))
lines.append("El id del departamento es su nombre en minúsculas, sin tildes y con guiones bajos (Río Cuarto = rio_cuarto, 25 de Mayo = 25_de_mayo); usá siempre uno de esta lista. Hay nombres repetidos entre provincias (San Justo, Colón, General San Martín, 9 de Julio, San Javier, Capital, Belgrano): si no sabés la provincia, preguntala. Si el productor de Córdoba nombra solo el departamento, la provincia es Córdoba.")
lines.append("Encabezado: para Córdoba escribí el departamento solo (📍 Río Segundo · ...); para las otras provincias agregá la provincia entre paréntesis (📍 Pergamino (Buenos Aires) · ...).")
s=s[:i]+"\n".join(lines)+"\n"+s[j:]
s=rep(s,"Si quedó fuera de Córdoba, explicá que por ahora solo cubrís la provincia y pedí la localidad.","Si quedó fuera de la región, explicá que por ahora cubrís Córdoba, Buenos Aires, Santa Fe, Entre Ríos y La Pampa y pedí la localidad.")
s=rep(s,'por ejemplo "Manfredi queda en el departamento Río Segundo, ¿correcto?".','por ejemplo "Manfredi queda en el departamento Río Segundo, ¿correcto?" o "Tandil queda en el partido de Tandil, provincia de Buenos Aires, ¿correcto?".')
s=rep(s,"   - qué actividades hace (sí o no a cada una): agricultura, maní, ganadería de carne, tambo","   - qué actividades hace (sí o no a cada una): agricultura de verano, cultivos de invierno (trigo, cebada), maní, ganadería de carne, tambo")
s=rep(s,"dónde buscar apoyo (agencia de extensión del INTA, programas provinciales, Ley de Buenas Prácticas Agropecuarias de Córdoba).",
 "dónde buscar apoyo (agencia de extensión del INTA, programas provinciales; en Córdoba, la Ley de Buenas Prácticas Agropecuarias). En la región pampeana sumá las medidas M24 a M29 cuando correspondan: M24 si hace trigo o cebada (con trigo_tx30_on, días de más de 30 °C en oct-nov, y fd_late), M25 en ambientes secos o arenosos, M26 y M27 con napa alta o campos bajos que se anegan, M28 en el oeste de La Pampa y el sudoeste de Buenos Aires, M29 en tambo.")
s=rep(s,"(en actividades poné 1 en cada actividad que hace y 0 en las que no)","(en actividades poné 1 en cada actividad que hace y 0 en las que no; claves agricultura, cultivos_invierno, mani, ganaderia_carne, tambo)")
ag["systemMessage"]=s
os.makedirs(OUT,exist_ok=True)
json.dump(W,open(f"{OUT}/workflow_agente_climatico_telegram_pampeana.json","w"),ensure_ascii=False,indent=2)
# ---------------- herramienta SMN ----------------
W2=json.load(open(WS)); w2=W2[0] if isinstance(W2,list) else W2
n=[x for x in w2["nodes"] if x["name"]=="Pronóstico y alertas"][0]; c=n["parameters"]["jsCode"]
c=rep(c,"""const id = String($json.departamento_id || $json.query?.departamento_id || 'rio_segundo').toLowerCase();
if (!DEPTOS[id]) return [{ json: { error: 'departamento_id desconocido: ' + id } }];
const [lat, lon] = CENTRO[id];""",
"""// Acepta el id de Córdoba solo (rio_segundo) o provincia/departamento (cordoba/rio_segundo, buenos_aires/azul).
let id = String($json.departamento_id || $json.query?.departamento_id || 'rio_segundo').trim().toLowerCase().replace(/^cordoba\\//, '');
let PROVINCIA = 'Córdoba';
if (!DEPTOS[id]) {
  let REGION = {};
  try { REGION = await this.helpers.httpRequest({ url: 'https://diegopons.github.io/agente-adaptacion-cordoba/geo/departamentos_region.json', json: true, timeout: 20000 }); } catch (e) {}
  const d = REGION[id];
  if (!d) return [{ json: { error: 'departamento_id desconocido: ' + id + '. Usá provincia/departamento, por ejemplo buenos_aires/pergamino.' } }];
  DEPTOS[id] = d.poligonos; CENTRO[id] = d.centro; PROVINCIA = d.provincia;
}
const [lat, lon] = CENTRO[id];""")
c=rep(c,'l.push("🌡️ Temperatura: " + s.temperatura.categoria.replace(/ \\(.*\\)/, "") + " en Córdoba.");','l.push("🌡️ Temperatura: " + s.temperatura.categoria.replace(/ \\(.*\\)/, "") + " en " + PROVINCIA + " (revisá el mapa del SMN para tu zona).");')
c=rep(c,'(segunMapa ? " (el texto del SMN no nombra a Córdoba, pero en el mapa queda en esa zona)." : ".")','(segunMapa && PROVINCIA === "Córdoba" ? " (el texto del SMN no nombra a Córdoba, pero en el mapa queda en esa zona)." : ".")')
c=c.replace("para un departamento de Córdoba.","para un departamento de Córdoba o de la región pampeana.",1)
n["parameters"]["jsCode"]=c
json.dump(W2,open(f"{OUT}/workflow_pronostico_alertas_smn_pampeana.json","w"),ensure_ascii=False,indent=2)
print("ok", len(s))
