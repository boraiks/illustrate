// The colour of a machine's cut faces, from assets/runtime/player-1.js alone.
//   node tests/cuts.mjs     {pale: the pale cut colour, tones: {role: colour}, own: [roles that show a colour of their own]}
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, join} from 'node:path';
const read = f => readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'assets/runtime', f), 'utf8'), base = read('base.js'), src = read('player-1.js');
const block = (t, a, end) => t.slice(t.indexOf(a), t.indexOf(end, t.indexOf(a)) + end.length);
const [LOOK, ROLES, cutTone] = new Function('clamp', block(base, 'function mixHex(', '\n}') + block(src, 'const LOOK = {', '\n};') + block(src, 'const ROLES = {', '\n};') + block(src, 'function cutTone(', '\n}') + '\nreturn [LOOK, ROLES, cutTone];')((x, a, b) => Math.max(a, Math.min(b, x)));
console.log(JSON.stringify({pale:LOOK.cut.color, tones:Object.fromEntries(Object.entries(ROLES).filter(q => !q[1].cap).map(([k, sp]) => [k, cutTone(sp)])), own:Object.keys(ROLES).filter(k => ROLES[k].cap)}));
