/* ================= strips and rows, and the machine itself as a prop =================
   A strip is one thing drawn two to four times in changing states; a row is two to four kinds side by side. Both are the
   second box of a page, made wide (layout.json, wide). The frames of a strip share one view, so that only what changes
   moves; the things of a row share one scale and one ground line, so that their sizes compare. */

/* ---------------- the machine, for the side pictures ----------------
   The subject's own solids as the opening page shows them, cut open, handed to the pen and wash painter: white paper with
   ink lines, and only the parts a picture is about in colour. Its longest side is `size` metres (1 unless told), and it
   stands on the ground like any other prop. Parts that move are kept apart, so that a picture can put them either way. */
const MACHINE = (function(){
  let made = null;
  const M4 = () => new T.Matrix4();
  // one triangle list per part and kind, in world directions, cut the way the hero's clip planes cut it
  function bake(m, toWorld, planes, out){
    const src = m.geometry, g = src.index ? src.toNonIndexed() : src; if (!g.attributes.position || !g.attributes.position.count) return; if (!g.attributes.normal) g.computeVertexNormals();
    const p = g.attributes.position, n = g.attributes.normal, nm = new T.Matrix3().getNormalMatrix(toWorld), a = new T.Vector3(), b = new T.Vector3(), flip = toWorld.determinant() < 0;
    const vert = i => { a.fromBufferAttribute(p, i).applyMatrix4(toWorld); b.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); return [a.x, a.y, a.z, b.x, b.y, b.z]; };
    const side = (P, q, sg) => { const r = [], d = v => sg*(q.normal.x*v[0] + q.normal.y*v[1] + q.normal.z*v[2] + q.constant); for (let i=0;i<P.length;i++){ const u = P[i], w = P[(i+1)%P.length], du = d(u), dw = d(w); if (du >= 0) r.push(u); if ((du > 0 && dw < 0) || (du < 0 && dw > 0)){ const t = du/(du - dw); r.push(u.map((x, k) => x + (w[k] - x)*t)); } } return r; };
    const put = P => { for (let i=1;i<P.length-1;i++) (flip ? [P[0], P[i+1], P[i]] : [P[0], P[i], P[i+1]]).forEach(v => { out.pos.push(v[0], v[1], v[2]); out.nor.push(v[3], v[4], v[5]); }); };
    for (let i=0;i+2<p.count;i+=3){ const P = [vert(i), vert(i+1), vert(i+2)]; if (!planes || planes.length < 2){ put(P); continue; }
      const keep = side(P, planes[0], 1); if (keep.length > 2) put(keep); const rest = side(P, planes[0], -1); if (rest.length > 2){ const r2 = side(rest, planes[1], 1); if (r2.length > 2) put(r2); } }   // what lies behind both planes is the open wedge
  }
  function get(){
    if (made) return made; engine.updateMatrixWorld(true); const sets = new Map(), tmp = M4(), world = engine.matrixWorld;
    const seen = o => { for (let q = o; q && q !== engine; q = q.parent) if (!q.visible) return false; return true; };
    engine.traverse(o => { if (!o.isMesh || !o.geometry || !o.geometry.attributes.position || !seen(o)) return; const id = o.userData.part, mt = Array.isArray(o.material) ? o.material[0] : o.material;
      if (!id || !mt || mt === rimMat || mt.visible === false || o.userData.air || (mt.uniforms && mt.uniforms.core)) return; if (o.isInstancedMesh && o.userData.noInk) return;
      const kind = mt === P(id).capMat ? 'cut' : mt.userData.glass ? 'glass' : mt.userData.clear ? 'liquid' : 'body', mv = MOVERS[id], key = id + '|' + kind, S = sets.get(key) || sets.set(key, {id, kind, pos:[], nor:[]}).get(key), planes = mt.clippingPlanes;
      // a part that moves is taken in the pose it has at rest, and put into place when it is drawn
      const base = mv ? world.clone().multiply(mv.g.matrixWorld.clone().invert()).multiply(o.matrixWorld) : o.matrixWorld;
      if (o.isInstancedMesh) for (let i=0;i<o.count;i++){ o.getMatrixAt(i, tmp); bake(o, base.clone().multiply(tmp), planes, S); } else bake(o, base, planes, S); });
    const box = new T.Box3(), v = new T.Vector3(), L = [...sets.values()].filter(S => S.pos.length);
    L.forEach(S => { for (let i=0;i<S.pos.length;i+=3) box.expandByPoint(v.set(S.pos[i], S.pos[i+1], S.pos[i+2])); });
    const sz = box.getSize(new T.Vector3()); return made = {sets:L, box, long:Math.max(sz.x, sz.y, sz.z, 1e-6)};
  }
  const geoOf = (pos, nor) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); return g; };
  // a liquid or a gas standing in the machine: between two radii along the axis, cut by the same wedge as a layer
  function filling(f){
    const R = x => typeof x === 'number' ? () => x : typeof x === 'string' ? s => wallAt(x, s) : s => interp(x, s), out = R(f.outer), inn = R(f.inner || 0), N = 28, gap = 0.004*EXTENT.R, o = [], i = [];
    const at = new Set([f.from, f.to]); for (let k=0;k<=N;k++) at.add(f.from + (f.to - f.from)*k/N); if (Array.isArray(f.outer)) f.outer.forEach(q => { if (q[0] > f.from && q[0] < f.to) at.add(q[0]); });
    [...at].sort((a, b) => a - b).forEach(s => { o.push([Math.max(gap*2, out(s) - gap), s]); i.push([Math.max(0, inn(s)), s]); });
    const loop = orient(i.concat(o.reverse()), true), r = f.layer && LAYER[f.layer] ? cutRange(f.layer, 1) : [0, 0], cut = r[1] - r[0], open = cut > 0.002, a0 = open ? r[1] : 0, da = open ? TAU - cut : TAU, L = [revolveGeo(loop, a0, da, 64)];
    if (open) L.push(capGeo(loop, a0, a0 + da)); return L.map(g => { g.applyMatrix4(engine.matrixWorld); return g; });
  }
  return {get, geoOf, filling, reset:() => { made = null; }};
})();
Object.assign(PROPS, {
  machine(P, o){
    const M = MACHINE.get(), k = (o.size || 1)/M.long, c = M.box.getCenter(new T.Vector3()), paint = o.paint || {}, hide = new Set(o.hide || []), W = engine.matrixWorld, moved = o.move || {};
    P.in({at:[-c.x*k, -M.box.min.y*k, -c.z*k], sc:k}, P => {
      M.sets.forEach(S => { if (hide.has(S.id)) return; const col = paint[S.id], g = MACHINE.geoOf(S.pos, S.nor), mv = MOVERS[S.id];
        if (mv){ const m = moverPose(mv.mv, clamp(moved[S.id] ?? 0, 0, 1)); g.applyMatrix4(W.clone().multiply(m).multiply(W.clone().invert())); }
        if (S.kind === 'glass') P.add(g, col || 'glass', {s:'glass', id:'m' + S.id});
        else if (S.kind === 'liquid') P.add(g, col || 'water', {s:'glass', id:'l' + S.id});
        else P.add(g, S.kind === 'cut' && !col ? 'cream' : col || 'white', {s:S.kind === 'cut' ? 'matte' : 'satin', id:(S.kind === 'cut' ? 'c' : 'm') + S.id, line:S.kind === 'cut' ? 0.2 : 0.5}); });
      (o.fill || []).forEach((f, i) => MACHINE.filling(f).forEach(g => P.add(g, f.color || 'water', {s:'matte', id:'fill' + i, line:0.1})));
      (o.arrows || []).forEach(a => PROPS.flowArrow(P, {points:a.points.map(q => { const v = eWorld(radius(q[0], q[1]), q[1], (q[2] || 0)*D2R); return [v.x, v.y, v.z]; }), width:a.width || M.long*0.06, color:a.color, tail:a.tail, face:a.face})); });
  }
});

/* ---------------- the pictures of a strip's or a row's frames ---------------- */
const isWide = b => !!b && (b.kind === 'strip' || b.kind === 'row');
const FRAME_H = 84;
// each frame as a picture of its own: the shared drawing with that frame's changes, or a row's own things
function framePics(b){
  const base = b.bookPicture || {}, own = base.items || [];
  return b.frames.map(f => { let items = f.items || [];
    if (b.kind === 'strip'){ const gone = new Set(f.remove || []), ch = f.change || {}; items = own.filter(i => !gone.has(i.id)).map(i => ch[i.id] ? Object.assign({}, i, ch[i.id]) : i).concat(f.add || []); }
    return Object.assign({}, base, {items, notes:f.notes, height:base.height || FRAME_H}); });
}
// the widths of the frames, page px
const frameW = n => (LAYOUT.wide.box[2] - 30 - LAYOUT.wide.gap[n]*(n - 1))/n;
