// Put into a page's own scope by tests/flicker.py. A squeeze runs along a body: is the cut face of what goes with it whole at every
// stage of its way?
const SQUEEZE = (() => {
  const cv = document.createElement('canvas'), g = cv.getContext('2d', {willReadFrequently:true});
  const grab = () => { renderFrame(); const w = Math.round(VR.w), h = Math.round(VR.h); cv.width = w; cv.height = h; g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); g.drawImage(renderer.domElement, 0, 0, w, h); return g.getImageData(0, 0, w, h); };
  const every = f => Object.entries(NAMED).forEach(([n, N]) => N.meshes.forEach(m => m.traverse(o => f(o, n))));
  // where two pictures differ, 1 for each point; and how many pieces that makes, without crumbs
  const unlike = (a, b) => { const out = new Uint8Array(a.width*a.height); for (let i=0;i<out.length;i++){ let v = 0; for (let c=0;c<3;c++) v = Math.max(v, Math.abs(a.data[4*i+c] - b.data[4*i+c])); out[i] = v > 14 ? 1 : 0; } return out; };
  const pieces = (M, w, least) => { const T = M.slice(); let n = 0; for (let i=0;i<T.length;i++) if (T[i]){ let many = 0; const L = [i]; T[i] = 0; while (L.length){ const p = L.pop(); many++; for (const q of [p - 1, p + 1, p - w, p + w, p - w - 1, p - w + 1, p + w - 1, p + w + 1]) if (T[q]){ T[q] = 0; L.push(q); } } if (many >= least) n++; } return n; };
  const stand = q => { HOLD = q; settleQuantities(); updateMovers(0); engine.updateMatrixWorld(true); updateCamera(); };
  // a body that lies loose in the way: {hidden: the share of it that something else covers, pieces: how many parts of it are seen}
  function loose(name){
    const w = () => cv.width, keep = new Map(); every(o => keep.set(o, o.layers.mask)); const show = f => every((o, n) => { o.layers.mask = f(n) ? keep.get(o) : 0; });
    show(() => true); const all = grab(); show(n => n !== name); const without = grab(); show(n => n === name); const alone = grab(); show(() => false); const none = grab(); show(() => true);
    const seen = unlike(all, without), whole = unlike(alone, none); let a = 0, b = 0; for (let i=0;i<whole.length;i++) if (whole[i]){ a++; b += seen[i]; } return {hidden:+(1 - b/a).toFixed(3), pieces:pieces(seen, w(), 0.004*a)};
  }
  // the flat face of a body: {off: how far a place of it has left the plane of the cut, turned: the share of it that lies folded over}, and
  // where along the way the squeeze moves it most
  function face(name){
    const m = NAMED[name].meshes.find(o => o.userData.face); if (!m) return {off:1, turned:1, at:null}; const G = m.geometry, P = G.attributes.position.array, N = G.attributes.normal.array, S = (G.attributes.still || G.attributes.position).array, I = G.index.array, plane = new Map(); let off = 0, turned = 0, all = 0, far = 0; const at = [0, 0, 0];
    for (let i=0;i<P.length;i+=3){ const k = [N[i], N[i+1], N[i+2]].map(v => v.toFixed(2)).join(), d = P[i]*N[i] + P[i+1]*N[i+1] + P[i+2]*N[i+2], L = plane.get(k) || [d, d]; plane.set(k, [Math.min(L[0], d), Math.max(L[1], d)]); const go = Math.hypot(P[i] - S[i], P[i+1] - S[i+1], P[i+2] - S[i+2]); far += go; for (let c=0;c<3;c++) at[c] += go*S[i+c]; }
    plane.forEach(([a, b]) => { off = Math.max(off, b - a); });
    for (let t=0;t<I.length;t+=3){ const [a, b, c] = [3*I[t], 3*I[t+1], 3*I[t+2]], u = [0, 1, 2].map(k => P[b+k] - P[a+k]), v = [0, 1, 2].map(k => P[c+k] - P[a+k]), s = ((u[1]*v[2] - u[2]*v[1])*N[a] + (u[2]*v[0] - u[0]*v[2])*N[a+1] + (u[0]*v[1] - u[1]*v[0])*N[a+2]); all += Math.abs(s); if (s < 0) turned -= s; }
    return {off:+(off/EXTENT.R).toFixed(4), turned:+(turned/all).toFixed(4), at:far > 1e-3 ? at.map(v => v/far) : null};
  }
  // runs: [{by, with: {quantity: value}, wall, loose (or none)}]
  return runs => { opening = true; overview = true; settle(START_L); applyCut(cutS = 1); return runs.map(r => Array.from({length:14}, (_, i) => { const v = (i + 0.5)/14; stand({...r.with, [r.by]:v}); const w = face(r.wall), out = {v:+v.toFixed(2), wall:[w.off, w.turned]}; if (r.loose){ const f = face(r.loose); Object.assign(out, loose(r.loose), {food:[f.off, f.turned], apart:f.at && w.at ? +(Math.hypot(...f.at.map((x, k) => x - w.at[k]))/EXTENT.R).toFixed(3) : null}); } return out; })); };
})();
