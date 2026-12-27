// Runs four small pieces of the page's own code without a page, for a file as the build has worked it out.
//   node tests/running.mjs chain built.json     the links of a chain after its first wheel has turned 0, 50 and 400 degrees: [[x, y, z], ...] each time
//   node tests/running.mjs whirl built.json     how far the bits in each stirred liquid go round in a tenth of a second, in degrees, at full speed on and back
//   node tests/running.mjs sources built.json   what the page writes in its list of sources (null: it has no such control)
//   node tests/running.mjs leave built.json     what happens to the lines when the reader lets go of each step: [were they last laid for the plain cut, come to rest, how often they were laid], at first with motion, then without
import {readFileSync} from 'node:fs';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {dirname, join} from 'node:path';
const root = join(dirname(fileURLToPath(import.meta.url)), '..'), T = await import(pathToFileURL(join(root, 'assets/three/three.module.min.js')).href);
const read = f => readFileSync(join(root, 'assets/runtime', f), 'utf8'), DATA = JSON.parse(readFileSync(process.argv[3], 'utf8')), out = [];
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), shapes = (DATA.parts || []).flatMap(p => p.shapes.map(s => [p, s]));
if (process.argv[2] === 'chain'){
  const SOLID = new Function('T', 'clamp', 'D2R', 'V3', read('solid.js') + '\nreturn SOLID;')(T, clamp, Math.PI/180, (x, y, z) => new T.Vector3(x, y, z));
  shapes.filter(q => q[1].runs && q[1].runs.link).forEach(([, sh]) => {
    const mesh = new T.Mesh(SOLID.geo(sh)), W = new T.Vector3(...sh.runs.axis), at = {a:0}, set = SOLID.running(sh, mesh, () => new T.Matrix4().makeRotationAxis(W, at.a)), q = mesh.geometry.attributes.position, n = q.count/sh.runs.count;
    const now = () => Array.from({length:sh.runs.count}, (_, k) => { const c = [0, 1, 2].map(j => { let lo = 1e9, hi = -1e9; for (let i=0;i<2*192;i++){ const v = q.array[3*(k*n + i) + j]; lo = Math.min(lo, v); hi = Math.max(hi, v); } return (lo + hi)/2; }); return c; });
    set(); const L = [now()]; for (let i=1;i<=400;i++){ at.a = i*Math.PI/180; set(); if (i === 50 || i === 400) L.push(now()); }
    out.push({links:L, sound:q.array.every(Number.isFinite)}); });
} else if (process.argv[2] === 'leave'){
  const p2 = read('player-2.js'), p3 = read('player-3.js'), part = (t, a, b) => t.slice(t.indexOf(a), t.indexOf(b, t.indexOf(a)) + b.length), D2R = Math.PI/180;
  const base = Object.fromEntries(Object.entries(DATA.cut.layers).map(([k, v]) => [k, v.map(a => a*D2R)]));
  const src = part(p2, 'function release(){', '\n}') + '\n' + part(p2, 'const cutAnim = {', 'if (k >= 1) cutAnim.to = null;\n}') + '\n' + part(p3, '  const still = now - lastMotion', '\n').replace('const still', 'still') + part(p3, "  if (!still){ linesA", 'linesA + dt/0.3); }');
  const [fns, loop] = [src.slice(0, src.indexOf('  still = now')), src.slice(src.indexOf('  still = now'))];
  const run = new Function('STEPS', 'LAYER_BASE', 'D2R', 'clamp', 'ease', 'RM', `let t = 0, lastMotion = -1e9, still, stepIdx = 0, overview = false, pinned = null, pinnedSpool = null, linesA = 1, linesReady = true, drag = null, cutS = 1; const LAYER = {}, laid = [], even = L => JSON.stringify(L, (k, v) => typeof v === 'number' ? Math.round(v*1e6) : v), clock = () => t, bump = () => { lastMotion = t; }, applyCut = () => {}, atRest = () => true, placeLines = () => { linesReady = true; laid.push(even(LAYER)); };
    ${fns}
    return i => { stepIdx = i; overview = false; linesA = 1; linesReady = true; setStepCut(i, true); laid.length = 0; t += 5000; release(); for (let k=0;k<200;k++){ const dt = 0.016, now = t += 16; stepCut(now); ${loop} } return [laid[laid.length-1] === even(stepCutTarget(-1)) && laid[laid.length-1] === even(LAYER), laid.length]; };`);
  [false, true].forEach(RM => { const leave = run(DATA.steps, base, D2R, clamp, x => x*x*(3 - 2*x), RM); DATA.steps.forEach((_, i) => out.push(leave(i))); });
} else if (process.argv[2] === 'sources'){
  const esc = new Function(/^function esc\(.*$/m.exec(read('player-2.js'))[0] + '\nreturn esc;')();
  const el = () => ({hidden:true, style:{}, remove(){ this.gone = true; }, setAttribute(){}, addEventListener(){}, appendChild(){}}), body = el(), panel = Object.assign(el(), {querySelector:() => body}), row = el(), btn = Object.assign(el(), {parentNode:row});
  const LANG = DATA.meta && DATA.meta.language || 'en', TABLE = JSON.parse(read('words.json')), word = new Function('WORDS', /^const word = .*$/m.exec(read('base.js'))[0] + '\nreturn word;')(TABLE[LANG] || TABLE.en);
  new Function('$', 'DATA', 'esc', 'clamp', 'scale', 'stageY', 'window', 'document', 'addEventListener', 'word', 'LANG', read('sources.js'))(id => id === 'sources' ? btn : panel, DATA, esc, clamp, 1, 0, {matchMedia:() => ({matches:false, addEventListener(){}}), addEventListener(){}}, {body:el(), addEventListener(){}}, () => {}, word, LANG);
  out.push(btn.gone ? null : body.innerHTML);
} else {
  const src = read('player-1.js'), cut = src.slice(src.indexOf('const CLEAR_VS'), src.indexOf('function updateContents'));
  const wallAt = (w, s) => { const P = DATA.walls[w]; for (let i=1;i<P.length;i++) if (s <= P[i][0]) return P[i-1][1] + (P[i][1] - P[i-1][1])*(s - P[i-1][0])/(P[i][0] - P[i-1][0]); return P[P.length-1][1]; };
  shapes.filter(q => q[1].type === 'contents').forEach(([p, sh]) => { const by = sh.by, Q = {}, QDEF = {[by]:{type:'abs', of:'_spin'}}, bits = [];
    const make = new Function('T', 'clamp', 'TAU', 'PAPER', 'P', 'Q', 'QDEF', 'WALLS', 'EXTENT', 'wallAt', 'clipFor', 'engine', 'pickables', cut + '\nreturn [makeContents, CONTENTS];');
    const [makeContents, ALL] = make(T, clamp, 2*Math.PI, new T.Color('#fff'), () => ({mats:[]}), Q, QDEF, DATA.walls, {R:5}, wallAt, () => ({planes:[], mats:[]}), {add(o){ if (o.isInstancedMesh) bits.push(o); }}, []);
    makeContents(p, sh, {meshes:[]});
    const far = v => { Q[by] = Math.abs(v); Q._spin = v; ALL[0].update(0); const a = where(); ALL[0].update(0.1); const b = where(); return a.map((x, i) => Math.atan2(Math.sin(b[i] - x), Math.cos(b[i] - x))*180/Math.PI); };
    const where = () => bits.flatMap(m => Array.from({length:m.count}, (_, i) => Math.atan2(m.instanceMatrix.array[16*i + 12], m.instanceMatrix.array[16*i + 14])));
    out.push([far(1), far(-1)]); });
}
console.log(JSON.stringify(out));
