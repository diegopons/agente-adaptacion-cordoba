// Corre buscar.js fuera de n8n, imitando $input y this.helpers.
const fs = require('fs');
const [,, archivoCodigo, archivoDatos, ...q] = process.argv;
globalThis.__DATOS_INTA = JSON.parse(fs.readFileSync(archivoDatos, 'utf8'));
const codigo = fs.readFileSync(archivoCodigo, 'utf8');
const $input = { first: () => ({ json: { consulta: q.join(' ') } }) };
const f = new Function('$input', `return (async () => { ${codigo} })();`);
f.call({ helpers: {} }, $input).then((r) => {
  for (const x of r[0].json.fragmentos) console.log(`[${x.relevancia}] cap ${x.capitulo.slice(0, 50)} p${x.paginas}: ${x.texto.slice(0, 220)}\n`);
});
