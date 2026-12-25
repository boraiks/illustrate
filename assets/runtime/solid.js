/* ================= solids placed freely in space =================
   A `solid` is a few plain pieces (a box, a plan with a depth, a turned shape, a tube, a spring, a ball), each in its own
   measures u, v, w, and the places it stands at. The build has worked them out from what the author wrote (scripts/free.py is
   the twin of these rules). Every piece is a closed surface, so a cut through it shows a filled face. */
// openings through a solid's walls: what lies in them is not drawn. Each: its middle, how deep it goes each way; its axis, its
// radius (0: it is square); a direction across it, half its width; half its height
const HOLED_GLSL = `
uniform vec4 holeC[HOLED]; uniform vec4 holeA[HOLED]; uniform vec4 holeU[HOLED]; uniform float holeV[HOLED];
bool inHole(vec3 p){ for (int i=0; i<HOLED; i++){ vec3 d = p - holeC[i].xyz; if (abs(dot(d, holeA[i].xyz)) > holeC[i].w) continue; float u = dot(d, holeU[i].xyz), v = dot(d, cross(holeA[i].xyz, holeU[i].xyz));
  if (holeA[i].w > 0.0 ? u*u + v*v < holeA[i].w*holeA[i].w : abs(u) < holeU[i].w && abs(v) < holeV[i]) return true; } return false; }`;
const holeUniforms = L => ({holeC:{value:L.map(h => new T.Vector4(...h.at, h.deep))}, holeA:{value:L.map(h => new T.Vector4(...h.axis, h.r || 0))}, holeU:{value:L.map(h => new T.Vector4(...h.u, (h.half || [0, 0])[0]))}, holeV:{value:L.map(h => (h.half || [0, 0])[1])}});
const SOLID = (function(){
  const TA = Math.PI*2, plain = pos => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); return g; };
  function plan(p){
    const way = P => P.reduce((a, q, i) => { const r = P[(i + 1) % P.length]; return a + q[0]*r[1] - r[0]*q[1]; }, 0) > 0, up = way(p.outline), shp = new T.Shape(p.outline.map(q => new T.Vector2(q[0], q[1])));
    p.holes.forEach(h => shp.holes.push(new T.Path((way(h) === up ? h.slice().reverse() : h).map(q => new T.Vector2(q[0], q[1])))));
    const b = p.bevel || 0, d = p.w[1] - p.w[0], g = new T.ExtrudeGeometry(shp, {depth:Math.max(1e-4, d - 2*b), bevelEnabled:b > 0, bevelThickness:b, bevelSize:b, bevelOffset:-b, bevelSegments:3, curveSegments:24});
    g.translate(0, 0, p.w[0] + b); g.computeVertexNormals(); return smoothed(g, 24);
  }
  // a hollow body: its outside, its inside, and at each end a rim or a wall with holes
  function shell(p){
    const way = P => P.reduce((a, q, i) => { const r = P[(i + 1) % P.length]; return a + q[0]*r[1] - r[0]*q[1]; }, 0) > 0, ccw = P => way(P) ? P : P.slice().reverse(), O = ccw(p.outline), I = ccw(p.inner), list = [];
    const side = (P, a, b, out) => { const pos = []; P.forEach((q, i) => { const r = P[(i + 1) % P.length], A = [q[0], q[1], a], B = [r[0], r[1], a], C = [q[0], q[1], b], D = [r[0], r[1], b]; if (out) pos.push(...A, ...B, ...C, ...B, ...D, ...C); else pos.push(...A, ...C, ...B, ...B, ...C, ...D); }); list.push(plain(pos)); };
    const flat = (P, H, w, up) => { const s = new T.Shape(P.map(q => new T.Vector2(q[0], q[1]))); H.forEach(h => s.holes.push(new T.Path(ccw(h).slice().reverse().map(q => new T.Vector2(q[0], q[1]))))); let g = new T.ShapeGeometry(s); if (g.index) g = g.toNonIndexed(); const a = g.attributes.position.array;
      for (let i=0;i<a.length;i+=9){ a[i+2] = a[i+5] = a[i+8] = w; if (!up) for (let k=0;k<3;k++){ const t = a[i+3+k]; a[i+3+k] = a[i+6+k]; a[i+6+k] = t; } } list.push(plain(Array.from(a))); };
    const [w0, w1] = p.w, lo = p.open.includes('low'), hi = p.open.includes('high'), a = lo ? w0 : w0 + p.wall, b = hi ? w1 : w1 - p.wall;
    side(O, w0, w1, true); side(I, a, b, false);
    [[lo, p.holes.low, w0, a, false], [hi, p.holes.high, w1, b, true]].forEach(([open, H, out, inn, up]) => { if (open){ flat(O, [I], out, up); return; } flat(O, H, out, up); flat(I, H, inn, !up); H.forEach(h => side(ccw(h), Math.min(out, inn), Math.max(out, inn), false)); });
    return mergeGeos(list.map(g => smoothed(g, 24)));
  }
  // a section turned about w; its corners stay sharp, its soft lines are shaded as one
  function turned(p){
    let L = p.loop; if (L.reduce((a, q, i) => { const r = L[(i + 1) % L.length]; return a + q[0]*r[1] - r[0]*q[1]; }, 0) < 0) L = L.slice().reverse();
    const n = 72, pos = [];
    L.forEach((a, i) => { const b = L[(i + 1) % L.length]; if (a[0] < 1e-6 && b[0] < 1e-6 || Math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-9) return;
      for (let k=0;k<n;k++){ const c0 = Math.cos(k/n*TA), s0 = Math.sin(k/n*TA), c1 = Math.cos((k + 1)/n*TA), s1 = Math.sin((k + 1)/n*TA), A0 = [a[0]*c0, a[0]*s0, a[1]], A1 = [a[0]*c1, a[0]*s1, a[1]], B0 = [b[0]*c0, b[0]*s0, b[1]], B1 = [b[0]*c1, b[0]*s1, b[1]];
        if (a[0] > 1e-6) pos.push(...A0, ...A1, ...B0); if (b[0] > 1e-6) pos.push(...A1, ...B1, ...B0); } });
    return smoothed(plain(pos), 24);
  }
  // a round section carried along a line without twisting; hollow with a bore, and closed at its ends
  function along(P, r, m, bore){
    const V = P.map(q => V3(q[0], q[1], q[2])), pos = [], nor = [], idx = [], rows = R => { let N = null; return V.map((c, i) => { const t = V[Math.min(V.length - 1, i + 1)].clone().sub(V[Math.max(0, i - 1)]).normalize();
      if (!N){ N = Math.abs(t.z) > 0.8 ? V3(1, 0, 0) : V3(0, 0, 1); } N.addScaledVector(t, -N.dot(t)).normalize(); const B = t.clone().cross(N), row = [];
      for (let j=0;j<m;j++){ const a = j/m*TA, d = N.clone().multiplyScalar(Math.cos(a)).addScaledVector(B, Math.sin(a)); row.push([c.clone().addScaledVector(d, R), d]); } return row; }); };
    const wall = (G, sg) => { const o = pos.length/3; G.forEach(row => row.forEach(([p, d]) => { pos.push(p.x, p.y, p.z); nor.push(sg*d.x, sg*d.y, sg*d.z); }));
      for (let i=0;i<G.length-1;i++) for (let j=0;j<m;j++){ const a = o + i*m + j, b = o + i*m + (j + 1) % m, c = a + m, d = b + m; if (sg > 0) idx.push(a, b, c, b, d, c); else idx.push(a, c, b, b, c, d); } };
    const out = rows(r), inn = bore ? rows(bore) : null; wall(out, 1); if (inn) wall(inn, -1);
    [[0, -1], [V.length - 1, 1]].forEach(([i, sg]) => { const t = V[Math.min(V.length - 1, i + 1)].clone().sub(V[Math.max(0, i - 1)]).normalize().multiplyScalar(sg), o = pos.length/3, put = p => { pos.push(p.x, p.y, p.z); nor.push(t.x, t.y, t.z); };
      out[i].forEach(([p]) => put(p)); if (inn) inn[i].forEach(([p]) => put(p)); else put(V[i]);
      for (let j=0;j<m;j++){ const a = o + j, b = o + (j + 1) % m, c = inn ? a + m : o + m, d = inn ? b + m : c; if (sg > 0){ idx.push(a, b, c); if (inn) idx.push(b, d, c); } else { idx.push(a, c, b); if (inn) idx.push(b, c, d); } } });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); g.setIndex(idx); return g;
  }
  function piece(p){
    if (p.k === 'box') return new T.BoxGeometry(2*p.h[0], 2*p.h[1], 2*p.h[2]);
    if (p.k === 'plan') return plan(p);
    if (p.k === 'shell') return shell(p);
    if (p.k === 'turned') return turned(p);
    if (p.k === 'ball'){ const g = new T.SphereGeometry(1, 40, 24); g.scale(p.r[0], p.r[1], p.r[2]); g.computeVertexNormals(); return g; }
    if (p.k === 'coil'){ const n = Math.ceil(p.turns*24), P = []; for (let i=0;i<=n;i++){ const a = p.turns*TA*i/n; P.push([p.r*Math.cos(a), p.r*Math.sin(a), p.w[0] + (p.w[1] - p.w[0])*i/n]); } return along(P, p.wire, 8); }
    return along(p.path, p.r, p.r > 0.02*EXTENT.R ? 24 : 10, p.bore);
  }
  // a spring or a rod whose ends go with moving parts: turned and drawn longer or shorter between them; a spring's wire keeps its
  // thickness. at(part): the matrix of a part now (free.stretched is the twin)
  function stretch(sh, mesh, at){
    const p = sh.pieces[0], M = sh.places[0], coil = p.k === 'coil', L = coil ? p.w[1] + p.wire : Math.max(...p.loop.map(q => q[1])), a0 = V3(M[9], M[10], M[11]), w0 = V3(M[2], M[5], M[8]), b0 = a0.clone().addScaledVector(w0, L);
    const base = new T.Matrix4().set(M[0], M[1], M[2], M[9], M[3], M[4], M[5], M[10], M[6], M[7], M[8], M[11], 0, 0, 0, 1), g = mesh.geometry, q = g.attributes.position, n = g.attributes.normal, inv = base.clone().invert(), own = g.clone().applyMatrix4(inv), P = own.attributes.position.array.slice(), N = own.attributes.normal.array.slice();
    const rows = coil ? Math.ceil(p.turns*24) : 0, mid = i => { const k = i < (rows + 1)*8 ? Math.floor(i/8) : i < (rows + 1)*8 + 9 ? 0 : rows; return p.w[0] + (p.w[1] - p.w[0])*k/rows; };
    mesh.userData.flex = true; mesh.frustumCulled = false; const v = V3(), m = new T.Matrix4(), r = new T.Quaternion(), nm = new T.Matrix3(); let was = '';
    return () => { const e = sh.ends, a = e.from ? a0.clone().applyMatrix4(at(e.from)) : a0, b = e.to ? b0.clone().applyMatrix4(at(e.to)) : b0, key = [a, b].map(x => x.toArray().map(t => t.toFixed(4))).join(); if (key === was) return; was = key;
      const d = b.clone().sub(a), l = Math.max(1e-6, d.length()); r.setFromUnitVectors(w0, l > 1e-5 ? d.clone().divideScalar(l) : w0); m.makeRotationFromQuaternion(r).setPosition(a).multiply(new T.Matrix4().makeTranslation(-a0.x, -a0.y, -a0.z)).multiply(base).setPosition(a); nm.setFromMatrix4(m);
      const f = coil ? (Math.max(l, 2.1*p.wire) - 2*p.wire)/(L - 2*p.wire) : l/L;
      for (let i=0;i<q.count;i++){ const c = coil ? mid(i) : 0, z = P[3*i + 2]; v.set(P[3*i], P[3*i + 1], coil ? p.wire + (c - p.wire)*f + (z - c) : z*f).applyMatrix4(m); q.setXYZ(i, v.x, v.y, v.z); v.set(N[3*i], N[3*i + 1], N[3*i + 2]).applyMatrix3(nm); n.setXYZ(i, v.x, v.y, v.z); }
      q.needsUpdate = n.needsUpdate = true; g.boundingSphere = g.boundingBox = null; };
  }
  return {stretch, geo(sh){
    const own = mergeGeos(sh.pieces.map(piece)), at = M => { const g = own.clone(); g.applyMatrix4(new T.Matrix4().set(M[0], M[1], M[2], M[9], M[3], M[4], M[5], M[10], M[6], M[7], M[8], M[11], 0, 0, 0, 1)); return g; };
    return sh.places.length > 1 ? mergeGeos(sh.places.map(at)) : at(sh.places[0]);
  }};
})();
