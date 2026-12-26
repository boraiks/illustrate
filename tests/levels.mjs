// Runs assets/runtime/levels.js alone, for a file as the build has worked it out: which gauges the reader can set, and where the control goes.
//   node tests/levels.mjs built.json     [null, or {words} or {places: [[wanted value, place of the control, value there], ...]}, ...], one for each gauge
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, join} from 'node:path';
const read = f => readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'assets/runtime', f), 'utf8'), MO = JSON.parse(readFileSync(process.argv[2], 'utf8')).motion;
const base = read('base.js'), from = base.indexOf('function interp('), LEVELS = new Function(base.slice(from, base.indexOf('\n}', from) + 2) + '\n' + read('levels.js') + '\nreturn LEVELS;')();
console.log(JSON.stringify((MO.gauges || []).map(g => { const S = LEVELS.of(MO, g); return !S ? null : S.words ? {words:true} : {places:Array.from({length:21}, (_, i) => { const c = S.to(i/20); return [i/20, c, S.at(c)]; })}; })));
