/* ================= inside the wall of a body, and limbs tied to moving parts =================
   An inlay is a second tissue in the wall of a body (scripts/inner.py checks and measures the same): it shows on the cut face,
   as a flat piece whose border is worked out where the plane of the cut meets it, and its grain runs along its own limbs. */
const INLAY_GRAIN = {fibres:'fibre', lines:'strands', lobes:'lobes', sponge:'sponge', cords:'bundles', dots:'dots'};
// the flat sides that a cut leaves when it stands open by cf: [a point, two ways along it, the way out of what stays, the room along both]
function cutFaces(layer, cf){
  const out = [], b = CUT_BOX[layer];
  if (b){ const z = b.lo[2] === null ? 0 : b.lo[2] + (1.02*EXTENT.R - b.lo[2])*(1 - cf), lo = [b.lo[0], b.lo[1], b.lo[2] === null ? null : z], e = (k, f) => V3(k === 0 ? f : 0, k === 1 ? f : 0, k === 2 ? f : 0);
    [2, 0, 1].forEach(k => { const [i, j] = [[1, 2], [0, 2], [0, 1]][k]; [[lo[k], 1], [b.hi[k], -1]].forEach(([x, s]) => { if (x === null || Math.abs(x) > 5e4) return; out.push({o:e(k, x), u:e(i, 1), v:e(j, 1), n:e(k, s), room:[[lo[i], b.hi[i]], [lo[j], b.hi[j]]]}); }); }); return out; }
  cutRange(layer, cf).forEach((a, i) => { const s = i ? -1 : 1; out.push({o:V3(), u:V3(Math.sin(a), 0, Math.cos(a)), v:V3(0, 1, 0), n:V3(s*Math.cos(a), 0, -s*Math.sin(a)), room:[[0, null], [null, null]]}); }); return out;
}
// how far a point lies outside an inlay: its own limbs, or the body so much smaller; not in a hollow (body.Solid.inlay is the twin)
function inlayAt(F, h, x, y, z){ if (F.ownEnds && F.kept(x, y, z) < 0) return 1; let d = h.limbs.length ? 1e9 : -1e9; for (const l of h.limbs) d = Math.min(d, l.at(x, y, z)); d = Math.max(d, F.out(x, y, z) + (h.inset || 0)); for (const q of F.hollows){ if (d > 0) break; d = Math.max(d, -F.hollow(q, x, y, z, true)); } return d; }
// the piece of the faces that lies inside: a net of small squares, cut exactly where its border runs
function inlayGeo(B, h, layer, cf, fine, along){
  const F = B.F[''], L = h.limbs.length ? h.limbs : F.limbs, lift = 0.0014*EXTENT.R*(1 + F.inlays.indexOf(h)), pos = [], aw = [], idx = [], p = V3();
  cutFaces(layer, cf).forEach(f => {
    const C = L.flatMap(l => l.C.map(q => { const d = q.c.clone().sub(f.o); return [d.dot(f.u), d.dot(f.v), Math.max(q.r, q.d)]; })), lo = [0, 1].map(k => Math.max(f.room[k][0] ?? -1e9, Math.min(...C.map(q => q[k] - q[2])))), hi = [0, 1].map(k => Math.min(f.room[k][1] ?? 1e9, Math.max(...C.map(q => q[k] + q[2])))); if (hi[0] <= lo[0] || hi[1] <= lo[1]) return;
    const s = Math.max(hi[0] - lo[0], hi[1] - lo[1])/fine, nx = Math.ceil((hi[0] - lo[0])/s), ny = Math.ceil((hi[1] - lo[1])/s), sx = (hi[0] - lo[0])/nx, sy = (hi[1] - lo[1])/ny, V = new Float32Array((nx + 1)*(ny + 1)), at = (a, b) => p.copy(f.o).addScaledVector(f.u, a).addScaledVector(f.v, b), val = (a, b) => { at(a, b); return inlayAt(F, h, p.x, p.y, p.z); };
    for (let j=0;j<=ny;j++) for (let i=0;i<=nx;i++) V[i + j*(nx + 1)] = val(lo[0] + i*sx, lo[1] + j*sy);
    const known = new Map(), put = (key, a, b) => { let k = known.get(key); if (k !== undefined) return k; k = pos.length/3; known.set(key, k); at(a, b);
      let w = [a, b]; if (h.limbs.length && along){ let best = 1e9, l = null; for (const q of h.limbs){ const d = q.at(p.x, p.y, p.z); if (d < best){ best = d; l = q; } } const t = l.f, A = l.C[l.k], Z = l.C[l.k + 1] || A, c = A.c.clone().lerp(Z.c, t), r = A.r + (Z.r - A.r)*t, dir = Z.c.clone().sub(A.c), side = V3().crossVectors(f.n, dir).normalize(); if (!l.long){ l.long = [0]; for (let i=1;i<l.C.length;i++) l.long.push(l.long[i-1] + l.C[i].c.distanceTo(l.C[i-1].c)); } w = [l.long[l.k] + dir.length()*t + 7.3*h.limbs.indexOf(l), p.clone().sub(c).dot(side)/Math.max(r, 1e-4)*l.top]; }
      pos.push(p.x + f.n.x*lift, p.y + f.n.y*lift, p.z + f.n.z*lift); aw.push(w[0], w[1]); return k; };
    const way = V3().crossVectors(f.u, f.v).dot(f.n) > 0, ed = (i, j, i2, j2) => { const a = V[i + j*(nx + 1)], b = V[i2 + j2*(nx + 1)], t = a/(a - b); return put('e' + (i + j*(nx + 1)) + ',' + (i2 + j2*(nx + 1)), lo[0] + (i + (i2 - i)*t)*sx, lo[1] + (j + (j2 - j)*t)*sy); }, no = (i, j) => put(i + j*(nx + 1), lo[0] + i*sx, lo[1] + j*sy);
    for (let j=0;j<ny;j++) for (let i=0;i<nx;i++){ const Q = [[i, j], [i+1, j], [i+1, j+1], [i, j+1]], on = Q.map(q => V[q[0] + q[1]*(nx + 1)] < 0); if (!on.some(Boolean)) continue; const P = [];
      Q.forEach((q, k) => { const r = Q[(k + 1) % 4], b = on[(k + 1) % 4]; if (on[k]) P.push(no(...q)); if (on[k] !== b){ const [c, d] = q[0] + q[1]*(nx + 1) < r[0] + r[1]*(nx + 1) ? [q, r] : [r, q]; P.push(ed(c[0], c[1], d[0], d[1])); } });
      for (let k=1;k<P.length-1;k++) if (way) idx.push(P[0], P[k], P[k+1]); else idx.push(P[0], P[k+1], P[k]); } });
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('aw', new T.Float32BufferAttribute(aw, 2)); g.setAttribute('aT', new T.Float32BufferAttribute(new Float32Array(pos.length/3).fill(-1), 1)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
function buildInlay(sh, X){
  const {id, N, parent} = X, B = bodyOf(sh.of), k = B.sh.inlays.findIndex(h => h.name === sh.name), h = B.F[''].inlays[k], role = roleOf(sh.material), along = /^(fibre|strands|bundles|lamella)$/, own = B.sh.inlays[k].pattern, grain = own ? INLAY_GRAIN[own] : FLAT_GRAIN[role];
  const o = new T.Mesh(inlayGeo(B, h, sh.clip, 1, 150, along.test(grain)), capOf(id, {c:(ROLES[role] || {}).cap || (ROLES[role] || {}).c || LOOK.cut.color, grain})), full = o.geometry; o.userData.part = id; o.userData.outer = true; o.frustumCulled = false; parent.add(o); pickables.push(o); N.meshes.push(o); if (o.geometry.index.count === 0) o.userData.gone = true;
  goesWith(B, F => F.limbs, full, sh.name); let was = 1, part = null;
  vaneSets.push({build(cf){ if (Math.abs(cf - was) < 1e-3) return; was = cf; if (part){ part.dispose(); part = null; } o.visible = cf > 0.02; o.geometry = cf > 0.985 || !o.visible ? full : (part = inlayGeo(B, h, sh.clip, cf, 60, along.test(grain))); }});
}
// what lies on the face of a cut is there when that cut stands open
function onFace(m){ vaneSets.push({build(cf){ m.visible = cf > 0.97; }}); }
/* ---------------- limbs tied to moving parts ----------------
   every place along the limb goes a share of the way of the part that holds either end (joint.py is the twin) */
function tieLimb(sh, meshes){
  const t = sh.tied, W = t.share, K = W.length - 1, curve = pathCurve(sh), n = sh.path.length - 1, straight = t.straight, C = W.map((_, i) => { if (!straight) return curve.getPoint(i/K); const a = curve.getPoint(0); return a.lerp(curve.getPoint(1), i/K); });
  const rows = k => k ? (M0 => M0.mv.each || [M0.mv])(MOVERS[k]) : [], A = rows(t.from), Z = rows(t.to); let c = 0; while (c < Math.min(A.length, Z.length) && JSON.stringify(A[c]) === JSON.stringify(Z[c])) c++;
  const partly = (E, v, w) => { const m = new T.Matrix4(); E.forEach(e => { if (!e.turns) m.multiply(moverPose({turn:e.turn, line:e.line, way:e.way || [0, 0, 0]}, partWay(e, v)*w)); }); return m; };
  const S = meshes.map(m => { const q = m.geometry.attributes.position, P = q.array.slice(), n0 = m.geometry.attributes.normal, R = n0 ? n0.array.slice() : null, at = new Uint8Array(q.count), f = new Float32Array(q.count), p = V3(), d = V3(); m.frustumCulled = false; m.userData.flex = true;
    for (let i=0;i<q.count;i++){ p.set(P[3*i], P[3*i+1], P[3*i+2]); let best = 1e9; for (let k=0;k<K;k++){ d.copy(C[k+1]).sub(C[k]); const u = clamp(p.clone().sub(C[k]).dot(d)/(d.lengthSq() || 1), 0, 1), e = p.distanceTo(d.multiplyScalar(u).add(C[k])); if (e < best - 1e-9){ best = e; at[i] = k; f[i] = u; } } } return {m, P, R, at, f}; });
  let was = null; const a0 = C[0], b0 = C[K], w0 = b0.clone().sub(a0), p = V3(), q = V3(), nm = V3();
  const set = () => { const va = t.from ? Math.max(0, MOVERS[t.from].v) : 0, vb = t.to ? Math.max(0, MOVERS[t.to].v) : 0, key = va.toFixed(4) + vb.toFixed(4); if (key === was) return; was = key; let M;
    if (straight){ const a = a0.clone().applyMatrix4(partly(A, va, 1)), b = b0.clone().applyMatrix4(partly(Z, vb, 1)), w = b.clone().sub(a), r = new T.Matrix4().makeRotationFromQuaternion(new T.Quaternion().setFromUnitVectors(w0.clone().normalize(), w.clone().normalize()));
      M = W.map((x, i) => { const c0 = C[i]; return new T.Matrix4().makeTranslation(a.x + w.x*i/K, a.y + w.y*i/K, a.z + w.z*i/K).multiply(r).multiply(new T.Matrix4().makeTranslation(-c0.x, -c0.y, -c0.z)); }); }
    else { const base = partly(A.slice(0, c), va, 1); M = W.map(x => base.clone().multiply(partly(A.slice(c), va, 1 - x)).multiply(partly(Z.slice(c), vb, x))); }
    S.forEach(s => { const g = s.m.geometry, X = g.attributes.position.array, Y = s.R ? g.attributes.normal.array : null; for (let i=0;i<s.at.length;i++){ const k = s.at[i], u = s.f[i], j = 3*i; p.set(s.P[j], s.P[j+1], s.P[j+2]); q.copy(p).applyMatrix4(M[k+1]); p.applyMatrix4(M[k]).lerp(q, u); X[j] = p.x; X[j+1] = p.y; X[j+2] = p.z; if (Y){ nm.set(s.R[j], s.R[j+1], s.R[j+2]).transformDirection(M[u > 0.5 ? k+1 : k]); Y[j] = nm.x; Y[j+1] = nm.y; Y[j+2] = nm.z; } } g.attributes.position.needsUpdate = true; if (Y) g.attributes.normal.needsUpdate = true; g.boundingSphere = g.boundingBox = null; }); };
  [t.from, t.to].filter((k, i, L) => k && L.indexOf(k) === i).forEach(k => MOVERS[k].each.push(set));
}
