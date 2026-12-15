// Búsqueda de fragmentos de la publicación INTA "El sector agropecuario frente a los
// desafíos climáticos y productivos" (2026). Es el código del nodo "Buscar fragmentos"
// del workflow publicacion_inta. Usa BM25 sobre palabras normalizadas (sin tildes,
// con raíz simple), sin embeddings ni APIs pagas.
// Entrada: consulta (texto libre), capitulo (opcional, por ejemplo c10), cantidad (opcional, 1 a 8).
const URL_DATOS = 'https://diegopons.github.io/agente-adaptacion-cordoba/publicaciones/inta_desafios_climaticos/fragmentos.json';

const entrada = $input.first().json;
const consulta = String(entrada.consulta || entrada.query?.consulta || entrada.query || '').trim();
const capFiltro = String(entrada.capitulo || entrada.query?.capitulo || '').trim().toLowerCase();
const cantidad = Math.max(1, Math.min(8, Number(entrada.cantidad || entrada.query?.cantidad) || 4));
if (!consulta) return [{ json: { error: 'Falta la consulta: pasá qué querés buscar, por ejemplo "sequía en maíz, fecha de siembra".' } }];

let datos = (typeof globalThis.__DATOS_INTA !== 'undefined') ? globalThis.__DATOS_INTA : null;
if (!datos) {
  datos = await this.helpers.httpRequest({ url: URL_DATOS, json: true, timeout: 20000 });
  if (typeof datos === 'string') datos = JSON.parse(datos);
}

const STOP = new Set('a al algo algun alguna algunas alguno algunos ante antes aqui asi aun bajo bien cada como con contra cual cuales cuando de del desde donde dos durante e el ella ellas ellos en entre era es esa esas ese eso esos esta estan estas este esto estos fue fueron ha han hasta hay la las le les lo los mas me mi muy no nos o otra otras otro otros para pero poco por porque puede pueden que se ser si sin sobre son su sus tambien tan tanto te tiene tienen todo todos tras tu un una uno unos y ya cual etc al. et al como mediante segun asimismo dicho dicha cuyo cuya'.split(' '));
const SIN = {
  sequia: ['deficit', 'hidric', 'seca'], seca: ['sequia'], helad: ['frio', 'temperatur', 'baj'],
  calor: ['temperatur', 'termic', 'golpe'], ola: ['calor', 'extrem'], granizo: ['tormenta', 'extrem'],
  inundacion: ['anegamient', 'exces', 'hidric', 'nap'], anegamient: ['inundacion', 'exces', 'nap'], nap: ['fre', 'agua', 'subterran'],
  lluvi: ['precipitacion'], precipitacion: ['lluvi'], erosion: ['suel', 'perdid'], plag: ['fitosanitari', 'enfermedad', 'insect'],
  enfermedad: ['patogen', 'fitosanitari'], vac: ['bovin', 'ganad', 'animal'], ganad: ['bovin', 'animal', 'pastoril'], tamb: ['lecher', 'vac', 'lech'],
  lecher: ['tamb', 'lech'], maiz: ['cultiv'], soj: ['cultiv'], trig: ['cultiv'], siembr: ['fech'], cobertur: ['cultiv', 'servici'],
  adaptacion: ['medid', 'estrategi'], medid: ['adaptacion'], riego: ['agua', 'regadi'], mani: ['cultiv', 'legumin'],
};
const norm = (s) => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9ñ ]+/g, ' ');
const raiz = (w) => {
  if (w.length <= 4) return w;
  for (const suf of ['amientos', 'amiento', 'imientos', 'imiento', 'aciones', 'iciones', 'mente', 'idades', 'idad', 'ciones', 'cion', 'ismos', 'ismo', 'istas', 'ista', 'ables', 'able', 'ibles', 'ible', 'osos', 'osas', 'oso', 'osa', 'ales', 'ar', 'er', 'ir', 'es', 'as', 'os', 'a', 'o', 'e', 's']) {
    if (w.endsWith(suf) && w.length - suf.length >= 4) return w.slice(0, -suf.length);
  }
  return w;
};
const tokens = (s) => norm(s).split(/\s+/).filter((w) => w.length > 2 && !STOP.has(w) && !/^\d+$/.test(w)).map(raiz);

const caps = Object.fromEntries(datos.capitulos.map((c) => [c.id, c]));
let frags = datos.fragmentos;
if (capFiltro && caps[capFiltro]) frags = frags.filter((f) => f.capitulo === capFiltro);

// Índice BM25 (se arma en cada consulta: son unos cientos de fragmentos y tarda milisegundos)
const N = frags.length; const df = new Map(); const docs = []; let largoTot = 0;
for (const f of frags) {
  const tk = tokens(f.texto + ' ' + caps[f.capitulo].titulo);
  const tf = new Map(); for (const t of tk) tf.set(t, (tf.get(t) || 0) + 1);
  for (const t of tf.keys()) df.set(t, (df.get(t) || 0) + 1);
  docs.push({ f, tf, n: tk.length }); largoTot += tk.length;
}
const prom = largoTot / Math.max(1, N);
const qBase = [...new Set(tokens(consulta))];
const pesoQ = new Map(qBase.map((t) => [t, 1]));
for (const t of qBase) for (const [k, lista] of Object.entries(SIN)) if (t.startsWith(k)) for (const s of lista) if (!pesoQ.has(s)) pesoQ.set(s, 0.35);
const idf = (t) => { const d = df.get(t) || 0; return Math.log(1 + (N - d + 0.5) / (d + 0.5)); };
const k1 = 1.3, b = 0.75;
const res = [];
for (const d of docs) {
  let s = 0, hits = 0;
  for (const [t, w] of pesoQ) {
    // coincidencia por prefijo para raíces (helad -> heladas, heladitas)
    let tf = d.tf.get(t) || 0;
    if (!tf && t.length >= 5) for (const [k, v] of d.tf) if (k.startsWith(t)) tf += v;
    if (!tf) continue;
    if (w === 1) hits++;
    s += w * idf(t) * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * d.n / prom));
  }
  if (s > 0) res.push({ d, s: s * (1 + 0.15 * hits) });
}
res.sort((x, y) => y.s - x.s);
// No más de 2 fragmentos seguidos del mismo capítulo, para dar variedad
// y sin fragmentos casi repetidos (las tablas a veces se repiten en el PDF)
const parecido = (a, b) => { let c = 0; for (const k of a.tf.keys()) if (b.tf.has(k)) c++; return c / Math.min(a.tf.size, b.tf.size); };
const elegidos = []; const porCap = {};
for (const r of res) {
  const c = r.d.f.capitulo; if ((porCap[c] || 0) >= 2) continue;
  if (elegidos.some((e) => parecido(e.d, r.d) > 0.7)) continue;
  porCap[c] = (porCap[c] || 0) + 1; elegidos.push(r); if (elegidos.length >= cantidad) break;
}
const pub = datos.publicacion;
return [{ json: {
  consulta,
  fuente: `${pub.titulo} (${pub.editorial}, ${pub.anio}). Compiladores: ${pub.compiladores}.`,
  como_citar: 'Citá así: "según el libro del INTA El sector agropecuario frente a los desafíos climáticos y productivos (2026), cap. N, pág. X". Usá solo lo que dicen los fragmentos.',
  aviso_cobertura: (datos.paginas_pdf_faltantes || []).length ? 'Base parcial: faltan algunos capítulos del libro.' : undefined,
  sin_resultados: elegidos.length === 0,
  fragmentos: elegidos.map((r) => ({
    capitulo: `${caps[r.d.f.capitulo].num}. ${caps[r.d.f.capitulo].titulo}`,
    autores: caps[r.d.f.capitulo].autores,
    paginas: r.d.f.pag[0] === r.d.f.pag[1] ? `${r.d.f.pag[0]}` : `${r.d.f.pag[0]}-${r.d.f.pag[1]}`,
    relevancia: Math.round(r.s * 10) / 10,
    texto: r.d.f.texto,
  })),
} }];
