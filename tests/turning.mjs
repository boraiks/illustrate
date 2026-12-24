// Drives assets/runtime/mech.js alone, without a page: how far every turning body goes in each frame of a long run.
//   node tests/turning.mjs subject.json [seconds]     prints {body: [turns in all, smallest and largest step of a frame in degrees]}
// The first line of the output is for the run at one speed; the second for a run on, back and on again as by hand.
import {readFileSync} from 'node:fs';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {dirname, join} from 'node:path';
const root = join(dirname(fileURLToPath(import.meta.url)), '..'), T = await import(pathToFileURL(join(root, 'assets/three/three.module.min.js')).href);
const DATA = JSON.parse(readFileSync(process.argv[2], 'utf8')), seconds = +(process.argv[3] || 60);
const make = () => new Function('T', 'DATA', readFileSync(join(root, 'assets/runtime/mech.js'), 'utf8') + '\nreturn MECH;')(T, DATA);
function run(frames, move){
  const M = make(); M.mount(new T.Group()); const G = {}, out = {};
  Object.keys(DATA.spools).filter(s => DATA.spools[s].axis).forEach(s => { G[s] = M.group('spool ' + s); out[s] = [0, 1e9, -1e9]; });
  for (let i=0;i<frames;i++){ const was = {}; for (const s in G) was[s] = G[s].matrix.clone(); move(M, i); M.place();
    for (const s in G){ const e = was[s].invert().multiply(G[s].matrix).elements, d = Math.atan2(e[8], e[10])*180/Math.PI, o = out[s]; o[0] += d/360; o[1] = Math.min(o[1], d); o[2] = Math.max(o[2], d); } }
  return out;
}
const n = Math.round(seconds/0.016), w = DATA.spools[DATA.cycle.crank].max;
console.log(JSON.stringify(run(n, M => M.advance(null, 0.016, w))));
console.log(JSON.stringify(run(n, (M, i) => M.to(M.theta() + (i % 900 < 600 ? 5 : -5)))));
