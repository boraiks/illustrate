/* ================= organs that are no turned shape =================
   A body is one solid blended from limbs, with hollows in it; what is left between two hollows is one wall. It is worked out here
   as a field (how far a point lies outside the tissue), then as a net of triangles that beats: a second place of every point for
   each quantity its limbs follow. scripts/body.py is the twin that the build measures with (the ridges of a hollow are drawn
   here only). */
const smin2 = (a, b, k) => { const h = k - Math.abs(a - b); return Math.min(a, b) - (h > 0 && k > 0 ? h*h/(4*k) : 0); };
class LimbField {
  constructor(sh, step, on){     // on: the quantity whose second shape it has
    const w = sh.swells && sh.swells.by === on ? sh.swells : null, pair = v => [v.map(x => Array.isArray(x) ? x[0] : x), Array.isArray(v[0]) ? v.map(x => x[1]) : null], [A, D] = pair(w ? w.radius : sh.radius), path = w ? w.path : sh.path;
    const curve = pathCurve({path}), n = path.length - 1, P = []; this.moves = !!w; this.top = Math.max(...A, ...(D || []));
    const ends = path.map(q => { const a = pointOf(q); return eLocal(a[0], a[1], a[2]*D2R); });
    for (let i=0;i<n;i++){ const m = clamp(Math.ceil(ends[i].distanceTo(ends[i+1])/step), 3, 40); for (let j=0;j<m;j++) P.push(i + j/m); } P.push(n);
    let was = null; const a = (sh.roll || 0)*D2R;
    this.C = P.map(u => { const c = curve.getPoint(u/n), t = curve.getTangent(u/n), o = V3(c.x, 0, c.z); if (o.length() < 1e-3) o.copy(was || V3(0, 0, 1)); o.normalize().addScaledVector(t, -o.dot(t)); if (o.length() < 0.15) o.copy(was || V3(1, 0, 0)).addScaledVector(t, -(was || V3(1, 0, 0)).dot(t)); o.normalize(); if (was && o.dot(was) < 0) o.negate(); was = o.clone();
      const x = V3().crossVectors(t, o), d = o.clone().multiplyScalar(Math.cos(a)).addScaledVector(x, -Math.sin(a)); return {c, t, r:limbAt(A, u), d:D ? limbAt(D, u) : 0, o:d, x:V3().crossVectors(t, d)}; });
    const S = []; let l = 0; for (let i=0;i<this.C.length-1;i++){ const p = this.C[i], q = this.C[i+1], v = q.c.clone().sub(p.c); S.push(p.c.x, p.c.y, p.c.z, v.x, v.y, v.z, 1/(v.lengthSq() || 1e-12), p.r, q.r - p.r, p.d, q.d - p.d, p.o.x, p.o.y, p.o.z, l, v.length()); l += v.length(); }
    this.S = new Float64Array(S); this.long = l; this.oval = !!D; const box = new T.Box3().setFromPoints(this.C.map(q => q.c)), m = box.getCenter(V3()); this.m = m; this.far = Math.max(...this.C.map(q => q.c.distanceTo(m) + Math.max(q.r, q.d)));
    const G = []; for (let i=0;i<S.length;i+=128){ const j = Math.min(S.length, i + 128) - 16, A = this.C[i/16], Z = this.C[j/16 + 1], c = A.c.clone().add(Z.c).multiplyScalar(0.5); let far = 0; for (let k=i/16;k<=j/16+1;k++) far = Math.max(far, c.distanceTo(this.C[k].c) + Math.max(this.C[k].r, this.C[k].d)); G.push(c.x, c.y, c.z, far); } this.G = new Float64Array(G);      // eight stretches at a time: most of a long vessel is far from most places
    this.flat = (sh.ends || []).map((e, i) => { if (e !== 'cut') return null; const q = this.C[i ? this.C.length - 1 : 0]; return [q.c.x, q.c.y, q.c.z, ...(i ? q.t.toArray() : q.t.clone().negate().toArray()), Math.max(q.r, q.d)]; }).filter(Boolean); this.k = 0; this.f = 0;
  }
  below(x, y, z){ const m = this.m, a = x - m.x, b = y - m.y, c = z - m.z; return Math.sqrt(a*a + b*b + c*c) - this.far; }
  at(x, y, z){
    const S = this.S; let best = 1e9;
    const G = this.G; for (let g=0;g<G.length;g+=4){ const p = x - G[g], q = y - G[g+1], s = z - G[g+2], u = best + G[g+3]; if (g && (u < 0 || p*p + q*q + s*s > u*u)) continue;
    for (let i=32*g, e=Math.min(S.length, 32*g + 128);i<e;i+=16){ let a = x - S[i], b = y - S[i+1], c = z - S[i+2], t = (a*S[i+3] + b*S[i+4] + c*S[i+5])*S[i+6]; t = t < 0 ? 0 : t > 1 ? 1 : t; a -= t*S[i+3]; b -= t*S[i+4]; c -= t*S[i+5]; const L = Math.sqrt(a*a + b*b + c*c); let r = S[i+7] + S[i+8]*t;
      if (this.oval){ const w = a*S[i+11] + b*S[i+12] + c*S[i+13], e = Math.sqrt(Math.max(0, L*L - w*w)/(r*r) + (w/(S[i+9] + S[i+10]*t))**2); r = e > 1e-9 ? L/e : Math.min(r, S[i+9] + S[i+10]*t); }
      if (L - r < best){ best = L - r; this.k = i/16; this.f = t; } } }
    return best;
  }
}
function unionAt(L, x, y, z, k){ let best = 1e9; for (const q of L) if (q.below(x, y, z) < best + k) best = best < 1e8 ? smin2(best, q.at(x, y, z), k) : q.at(x, y, z); return best; }
class BodyField {
  constructor(sh, host, on){
    const size = Math.max(...sh.limbs.map(q => Math.max(...q.radius.flat()))), step = size/5, F = q => new LimbField(q, step, on); this.size = size; this.k = sh.blend ?? 0.25*size; this.host = host; this.limbs = sh.limbs.map(F);
    this.hollows = (sh.hollows || []).map(h => ({name:h.name, limbs:h.limbs.map(F), beside:(h.beside || []).map(n => this.limbs[sh.limbs.findIndex(q => q.name === n)]), pillars:(h.pillars || []).map(F), ridges:h.ridges}));
  }
  out(x, y, z){ return unionAt(this.limbs, x, y, z, this.k); }
  // inside of the flat ends of its limbs (above 0), or beyond one of them
  kept(x, y, z){ let d = 1e9; for (const l of this.limbs) for (const e of l.flat){ const a = x - e[0], b = y - e[1], c = z - e[2]; if (a*a + b*b + c*c < 2*e[6]*e[6]) d = Math.min(d, -(a*e[3] + b*e[4] + c*e[5])); } return d; }
  skin(x, y, z){ return this.host ? Math.min(this.out(x, y, z), this.host.out(x, y, z)) : this.out(x, y, z); }
  hollow(h, x, y, z, plain){
    let d = unionAt(h.limbs, x, y, z, 0.3*this.k);
    if (d < 2*this.k) for (const q of h.beside) d = -smin2(-d, q.at(x, y, z), 0.3*this.k);
    if (h.ridges && !plain && Math.abs(d) < 3*h.ridges.height){ if (!h.cords) h.cords = this.cords(h); const k = 0.5*h.ridges.height; let m = 1e9; for (const q of h.cords){ const a = x - q[0], b = y - q[1], c = z - q[2]; if (a*a + b*b + c*c < q[3]) m = Math.min(m, q[4].at(x, y, z)); } if (m < 1e8) d = -smin2(-d, m, k); }
    if (d < 2*this.k) for (const q of h.pillars) d = -smin2(-d, q.at(x, y, z), 0.3*this.k);
    return d;
  }
  // cords of muscle that run along the wall of a hollow, wander, and are tied to their neighbours here and there
  cords(h){
    const R = h.ridges, C = h.limbs[0].C, n = R.count, M = 8, [b0, b1] = R.between, r = R.height*0.62, out = [], f = p => this.hollow(h, p.x, p.y, p.z, true), wall = (th, u) => { const i = u*(C.length - 1), q = C[Math.min(C.length - 1, Math.round(i))], d = q.o.clone().multiplyScalar(Math.sin(th)).addScaledVector(q.x, Math.cos(th)); if (i > C.length - 2) d.addScaledVector(q.t, (i - C.length + 2)*0.8).normalize(); let lo = 0, hi = 2.5*h.limbs[0].top; for (let t=0;t<12;t++){ const m = (lo + hi)/2; if (f(q.c.clone().addScaledVector(d, m)) < -0.25*r) lo = m; else hi = m; } return q.c.clone().addScaledVector(d, lo); };
    const add = (P, w) => { const path = P.map(p => [Math.hypot(p.x, p.z), p.y, Math.atan2(p.x, p.z)/D2R]), l = new LimbField({path, radius:w}, 0.8*h.limbs[0].top); out.push([l.m.x, l.m.y, l.m.z, (l.far + 2*R.height)**2, l]); }, N = [];
    for (let k=0;k<n;k++){ const row = []; N.push(row); const w0 = hash1(k + 1)*6, from = b0 + (b1 - b0)*0.22*hash1(k + 5), to = b1 - (b1 - b0)*0.1*hash1(k + 9); for (let i=0;i<=M;i++){ const u = from + (to - from)*i/M; row.push(wall(TAU*(k + 0.3*Math.sin(w0 + 3.1*i/M + k) + 0.18*Math.sin(w0*2 + 7*i/M))/n, u)); } add(row, row.map((_, i) => r*(i === 0 ? 0.35 : i === M ? 0.6 : 0.82 + 0.3*hash1(k*7 + i)))); }
    for (let k=0;k<n;k++) for (const i of [2, 4, 6]){ if (hash1(k*3 + i*11) < 0.42) continue; const A = N[k], B = N[(k+1) % n], up = hash1(k + i) > 0.5 ? 1 : -1, p = A[i], q = B[clamp(i + up, 0, M)], m = p.clone().lerp(q, 0.5); if (p.distanceTo(q) > 5*R.height + 1.2*h.limbs[0].top) continue; add([p, m, q], [0.7*r, 0.55*r, 0.7*r]); }
    return out;
  }
  allHollows(x, y, z, plain){ let d = 1e9; this.who = -1; for (let i=0;i<this.hollows.length;i++){ const e = this.hollow(this.hollows[i], x, y, z, plain); if (e < d){ d = e; this.who = i; } } return d; }
  at(x, y, z){ let d = this.out(x, y, z); if (this.host) d = Math.max(d, 0.02*this.host.size - this.host.out(x, y, z)); if (d > 3*this.size || !this.hollows.length) return d; return Math.max(d, -this.allHollows(x, y, z)); }
}
/* the net: one point for each small cube that the surface passes through, drawn onto the surface along the field's slope */
function netOf(f, lo, hi, cell){
  const N = [0, 1, 2].map(k => Math.ceil((hi[k] - lo[k])/cell) + 1), [nx, ny, nz] = N, V = new Float32Array(nx*ny*nz).fill(9), id = (i, j, k) => i + nx*(j + ny*k), B = 4;
  for (let k=0;k<nz;k+=B) for (let j=0;j<ny;j+=B) for (let i=0;i<nx;i+=B){      // a block of cubes far from the surface is asked once
    const v = f(lo[0] + (i + B/2)*cell, lo[1] + (j + B/2)*cell, lo[2] + (k + B/2)*cell), far = Math.abs(v) > 1.35*cell*B*0.87;
    for (let c=k;c<Math.min(nz, k + B);c++) for (let b=j;b<Math.min(ny, j + B);b++) for (let a=i;a<Math.min(nx, i + B);a++) V[id(a, b, c)] = far ? v : f(lo[0] + a*cell, lo[1] + b*cell, lo[2] + c*cell); }
  const at = new Int32Array(nx*ny*nz).fill(-1), pos = [], idx = [];
  for (let k=0;k<nz-1;k++) for (let j=0;j<ny-1;j++) for (let i=0;i<nx-1;i++){
    let m = 0; const g = [0, 0, 0, 0, 0, 0, 0, 0]; for (let c=0;c<8;c++){ g[c] = V[id(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2))]; if (g[c] < 0) m |= 1 << c; } if (m === 0 || m === 255) continue;
    let x = 0, y = 0, z = 0, n = 0; for (let a=0;a<8;a++) for (const bit of [1, 2, 4]){ const b = a | bit; if (b === a || (g[a] < 0) === (g[b] < 0)) continue; const t = g[a]/(g[a] - g[b]); x += (a & 1) + (bit === 1 ? t : 0); y += (a >> 1 & 1) + (bit === 2 ? t : 0); z += (a >> 2) + (bit === 4 ? t : 0); n++; }
    at[id(i, j, k)] = pos.length/3; pos.push(lo[0] + (i + x/n)*cell, lo[1] + (j + y/n)*cell, lo[2] + (k + z/n)*cell); }
  for (let k=1;k<nz-1;k++) for (let j=1;j<ny-1;j++) for (let i=1;i<nx-1;i++){ const a = V[id(i, j, k)] < 0;
    const quad = (p, q, r, s, way) => { if (p < 0 || q < 0 || r < 0 || s < 0) return; if (way) idx.push(p, q, r, p, r, s); else idx.push(p, r, q, p, s, r); };
    if (a !== V[id(i+1, j, k)] < 0) quad(at[id(i, j-1, k-1)], at[id(i, j, k-1)], at[id(i, j, k)], at[id(i, j-1, k)], a);
    if (a !== V[id(i, j+1, k)] < 0) quad(at[id(i-1, j, k-1)], at[id(i-1, j, k)], at[id(i, j, k)], at[id(i, j, k-1)], a);
    if (a !== V[id(i, j, k+1)] < 0) quad(at[id(i-1, j-1, k)], at[id(i, j-1, k)], at[id(i, j, k)], at[id(i-1, j, k)], a); }
  return {pos:new Float32Array(pos), idx};
}
// draws the points of a list onto the surface f = 0, and gives the way out at each. Those marked in `edge` go to the line where the
// surface meets g = 0
function onto(f, P, times, most, g, edge, far, still){
  const n = P.length/3, out = new Float32Array(P), nor = new Float32Array(P.length), e = 0.015*most; let x = 0, y = 0, z = 0, a = 0, b = 0, c = 0;
  const go = (f, share) => { const v = f(x, y, z); a = f(x + e, y, z) - v; b = f(x, y + e, z) - v; c = f(x, y, z + e) - v; const l = Math.sqrt(a*a + b*b + c*c) || 1; a /= l; b /= l; c /= l; const s = clamp(v*e/l, -0.3*most, 0.3*most)*share; x -= a*s; y -= b*s; z -= c*s; return Math.abs(v); };
  for (let i=0;i<n;i++){ x = P[3*i]; y = P[3*i+1]; z = P[3*i+2]; const on = edge && edge[i]; if (still && (!on ? !times || Math.abs(f(x, y, z)) < 2e-4*most : times && Math.abs(f(x, y, z)) < 2e-4*most && Math.abs(g(x, y, z)) < 2e-4*most)){ for (let k=0;k<3;k++) nor[3*i+k] = still[3*i+k]; continue; }      // (nothing moves here: the slope is known)
    if (on){ const x0 = x, y0 = y, z0 = z; go(g, 1); const x1 = x, y1 = y, z1 = z; go(f, 1); for (let t=0;t<6;t++){ go(g, 1); go(f, 1); } if ((x - x0)**2 + (y - y0)**2 + (z - z0)**2 > far*far){ x = x1; y = y1; z = z1; } } else for (let t=0;t<times;t++) if (go(f, 1) < 1e-3*most) break; go(f, 0);
    out[3*i] = x; out[3*i+1] = y; out[3*i+2] = z; nor[3*i] = a; nor[3*i+1] = b; nor[3*i+2] = c; }
  return {pos:out, nor};
}
// where the points of a hollow go as its limbs swell: each goes along with the limbs, the neighbour and the pillars whose surface it is
// near, so that ridges stay ridges
function carriedBy(L0, L1, P){
  const n = P.length/3, out = new Float32Array(P.length), one = (a, b, x, y, z) => { const i = a.k, f = a.f, A = a.C[i], B = a.C[Math.min(i + 1, a.C.length - 1)], A1 = b.C[i], B1 = b.C[Math.min(i + 1, b.C.length - 1)], m = (p, q) => p + (q - p)*f, r0 = m(A.r, B.r), r1 = m(A1.r, B1.r), cx = m(A.c.x, B.c.x), cy = m(A.c.y, B.c.y), cz = m(A.c.z, B.c.z), k = r1/r0; return [m(A1.c.x, B1.c.x) + (x - cx)*k - x, m(A1.c.y, B1.c.y) + (y - cy)*k - y, m(A1.c.z, B1.c.z) + (z - cz)*k - z]; };
  for (let i=0;i<n;i++){ const x = P[3*i], y = P[3*i+1], z = P[3*i+2]; let w = 0, a = 0, b = 0, c = 0; L0.forEach((l, j) => { const d = Math.abs(l.at(x, y, z)), q = 1/(d*d + 0.02*l.top*l.top)**1.5, m = one(l, L1[j], x, y, z); w += q; a += q*m[0]; b += q*m[1]; c += q*m[2]; }); out[3*i] = x + a/w; out[3*i+1] = y + b/w; out[3*i+2] = z + c/w; }
  return out;
}
const turnedRound = I => I.map((_, i) => I[i % 3 ? i + (i % 3 === 1 ? 1 : -1) : i]);
function slopes(pos, idx){ const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g.attributes.normal.array; }
// one side of a body: the outside, or the wall of one hollow, without what lies in another hollow. A wall may be far thinner than the
// cubes of the net, since either side has a net of its own
function sheet(f, g, limbs, cell, size, inward){
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; limbs.forEach(l => l.C.forEach(q => { const r = Math.max(q.r, q.d); ['x', 'y', 'z'].forEach((c, k) => { lo[k] = Math.min(lo[k], q.c[c] - r); hi[k] = Math.max(hi[k], q.c[c] + r); }); })); lo.forEach((_, k) => { lo[k] -= 2.2*cell; hi[k] += 2.2*cell; });
  const net = netOf(f(''), lo, hi, cell), n = net.pos.length/3, edge = new Uint8Array(n), keep = []; let R = onto(f(''), net.pos, 2, size);
  if (g){ const G = g(''), v = new Float32Array(n); for (let i=0;i<n;i++) v[i] = G(R.pos[3*i], R.pos[3*i+1], R.pos[3*i+2]); for (let i=0;i<net.idx.length;i+=3){ const T3 = [net.idx[i], net.idx[i+1], net.idx[i+2]], bad = T3.filter(k => v[k] < 0); if (bad.length === 3) continue; keep.push(...T3); bad.forEach(k => { edge[k] = 1; }); } R = onto(f(''), R.pos, 0, size, G, edge, 2.5*cell, R.nor); } else for (const k of net.idx) keep.push(k);
  return {R, edge, idx:keep, inward, cell};
}
// a piece with a second place for each of several quantities: it goes to all of them at once, each by its own share
function morphs(g, rest, goals, name, after){
  const keys = Object.keys(goals), v = {}, put = (at, k) => { const q = g.attributes[at]; if (!q || !rest[k]) return; const a = q.array, A = rest[k], n = a.length; a.set(A); keys.forEach(m => { const w = v[m]; if (!w) return; const B = goals[m][k]; for (let i=0;i<n;i++) a[i] += (B[i] - A[i])*w; }); q.needsUpdate = true; };
  let stale = false; keys.forEach((n, i) => { v[n] = 0; SWELLS.push({by:n, name, now:() => v[n], set(x){ x = clamp(x, 0, 1); if (Math.abs(x - v[n]) >= 2e-3 || x !== v[n] && (x === 0 || x === 1)){ v[n] = x; stale = true; } if (!stale || i < keys.length - 1) return; stale = false; put('position', 'pos'); put('normal', 'nor'); if (after) after(v); }}); });      // (all its quantities are set one after another: it is worked out once, after the last)
}
// the flat ends of a body's limbs: a ring from the hollow to the outside, or a whole face
function rimsOf(F){
  const pos = [], nor = [], idx = [], K = 40, n0 = V3(), u = V3(), w = V3();
  F.limbs.forEach(l => l.flat.forEach(e => { n0.set(e[3], e[4], e[5]); u.set(0, 0, 1); if (Math.abs(n0.z) > 0.8) u.set(1, 0, 0); u.addScaledVector(n0, -u.dot(n0)).normalize(); w.crossVectors(n0, u); const row = pos.length/3;
    for (let i=0;i<=K;i++){ const a = i/K*TAU, d = [0, 1, 2].map(k => u.getComponent(k)*Math.cos(a) + w.getComponent(k)*Math.sin(a)), at = r => [e[0] + d[0]*r, e[1] + d[1]*r, e[2] + d[2]*r], find = f => { let lo = 0, hi = 1.15*e[6]; for (let t=0;t<14;t++){ const m = (lo + hi)/2; if (f(...at(m)) < 0) lo = m; else hi = m; } return lo; }; const ro = find((x, y, z) => F.out(x, y, z)), ri = F.hollows.length ? Math.min(ro, find((x, y, z) => F.allHollows(x, y, z))) : 0; pos.push(...at(ri), ...at(ro)); nor.push(e[3], e[4], e[5], e[3], e[4], e[5]); }
    for (let i=0;i<K;i++){ const a = row + 2*i; idx.push(a, a+1, a+2, a+1, a+3, a+2); } }));
  return {pos:new Float32Array(pos), nor:new Float32Array(nor), idx};
}
const BODIES = {}, BODY_OF = {}, HOLLOW_OF = {};
DATA.parts.forEach(p => (p.shapes || []).forEach(sh => { if (sh.type === 'body'){ BODY_OF[sh.name] = sh; (sh.hollows || []).forEach(h => { HOLLOW_OF[h.name] = sh.name; }); } }));
function bodyOf(name){
  if (BODIES[name]) return BODIES[name];
  const sh = BODY_OF[name], host = sh.over ? bodyOf(sh.over) : null, by = [...new Set([...(sh.by || []), ...(host ? host.by : [])])], F = {}, B = BODIES[name] = {sh, by, F};
  const field = q => new BodyField(sh, host ? host.F[q] || host.F[''] : null, q); F[''] = field(''); by.forEach(q => { F[q] = field(q); });
  const F0 = F[''], size = F0.size, box = F0.limbs.flatMap(l => l.C.map(q => [q.c, Math.max(q.r, q.d)])), lo = ['x', 'y', 'z'].map(c => Math.min(...box.map(([p, r]) => p[c] - r))), hi = ['x', 'y', 'z'].map(c => Math.max(...box.map(([p, r]) => p[c] + r))), thin = L => Math.min(...L.map(q => Math.min(...q.radius.flat()))), fine = L => clamp(thin(L)/(sh.hollows ? 2.1 : 1.5), EXTENT.R/42, EXTENT.R/26); B.lo = lo; B.hi = hi;
  const outer = q => (x, y, z) => F[q].out(x, y, z), ends = F0.limbs.some(l => l.flat.length), around = q => (x, y, z) => { let d = ends ? F[q].kept(x, y, z) : 1e9; if (host && d > 0) d = Math.min(d, F[q].host.out(x, y, z)); return d > 0 && F[q].hollows.length ? Math.min(d, F[q].allHollows(x, y, z)) : d; }, sides = [sheet(outer, F0.hollows.length || ends || host ? around : null, F0.limbs, fine(sh.limbs), size, false)];
  F0.hollows.forEach((_, i) => { const own = q => (x, y, z) => F[q].hollow(F[q].hollows[i], x, y, z), rest = q => (x, y, z) => { let d = -F[q].out(x, y, z); if (ends) d = Math.min(d, F[q].kept(x, y, z)); if (d > 0) F[q].hollows.forEach((h, k) => { if (k !== i && d > 0) d = Math.min(d, F[q].hollow(h, x, y, z)); }); return d; }; sides.push(sheet(own, rest, F0.hollows[i].limbs, sh.hollows[i].ridges ? EXTENT.R/50 : fine(sh.hollows[i].limbs), size, true)); sides[i+1].f = own; sides[i+1].g = rest; const all = q => { const h = F[q].hollows[i]; return [...h.limbs, ...h.beside, ...h.pillars]; }; sides[i+1].ways = q => [all(''), all(q)]; sides[i+1].rough = !!sh.hollows[i].ridges; }); sides[0].f = outer; sides[0].g = around;
  const under = host ? sheet(q => (x, y, z) => F[q].host.out(x, y, z), q => (x, y, z) => -F[q].out(x, y, z), F0.limbs, fine(sh.limbs), size, true) : null; if (under){ under.f = q => (x, y, z) => F[q].host.out(x, y, z); under.g = q => (x, y, z) => -F[q].out(x, y, z); sides.push(under); }      // where it lies on the other: seen by nobody, but its cut face ends there
  const flip = (N, on) => { if (on) for (let i=0;i<N.length;i++) N[i] = -N[i]; return N; }, join = L => { const a = new Float32Array(L.reduce((s, q) => s + q.length, 0)); let o = 0; L.forEach(q => { a.set(q, o); o += q.length; }); return a; };
  sides.forEach(s => { s.slope = s.R.nor.slice(); flip(s.R.nor, s.inward); }); const rest = {pos:join(sides.map(s => s.R.pos)), nor:join(sides.map(s => s.R.nor))}, goals = {}; by.forEach(q => { const G = sides.map(s => { const at = s.ways ? carriedBy(...s.ways(q), s.R.pos) : s.R.pos; if (s.rough) return {pos:at, nor:slopes(at, s.inward ? turnedRound(s.idx) : s.idx)}; const r = onto(s.f(q), at, 2, size, s.g(q), s.edge, 2.5*s.cell, s.slope); flip(r.nor, s.inward); return r; }); goals[q] = {pos:join(G.map(r => r.pos)), nor:join(G.map(r => r.nor))}; });
  let from = 0; const sets = sides.map(s => { const o = from; from += s.R.pos.length/3; const I = s.idx.map(k => k + o); return s.inward ? turnedRound(I) : I; });
  if (ends){ const R0 = rimsOf(F0), at = rest.pos.length/3; [[rest, F0], ...by.map(q => [goals[q], F[q]])].forEach(([G, f]) => { const r = f === F0 ? R0 : rimsOf(f); G.pos = join([G.pos, r.pos]); G.nor = join([G.nor, r.nor]); }); const I = R0.idx.map(k => k + at); sets[0] = sets[0].concat(I); from += R0.pos.length/3; }
  B.pos = new T.BufferAttribute(rest.pos.slice(), 3); B.nor = new T.BufferAttribute(rest.nor.slice(), 3); B.uv = new T.BufferAttribute(new Float32Array(2*from), 2);
  const geo = idx => { const g = new T.BufferGeometry(); g.setAttribute('position', B.pos); g.setAttribute('normal', B.nor); g.setAttribute('uv', B.uv); g.setIndex(idx); return g; };
  B.all = geo([].concat(...sets)); B.sides = (host ? sets.slice(0, -1) : sets).map(geo); if (by.length) morphs(B.all, rest, goals, name, v => { by.forEach((q, i) => { if (B.map) B.map.beat.value.setComponent(i, v[q]); }); [B.all, ...B.sides].forEach(g => { g.boundingSphere = null; }); });
  return B;
}
/* the cut face: how far each place lies from the nearest hollow and from the outside, at rest and at each of the quantities, so that
   fibres follow the wall and a thin coat lies on either side of it, whatever the beat */
const DEEP = 2.0;
function wallMap(B){
  if (B.map) return B.map;
  const N = B.lo.map((l, k) => clamp(Math.round((B.hi[k] - l)/(0.5*GRAIN_UNIT())), 8, 56)), n = N[0]*N[1]*N[2], S = ['', ...B.by].slice(0, 4), far = DEEP*GRAIN_UNIT(), H = new Uint8Array(4*n), O = new Uint8Array(4*n), code = v => clamp(Math.round((v/far*0.5 + 0.5)*255), 0, 255); let i = 0;
  for (let c=0;c<N[2];c++) for (let b=0;b<N[1];b++) for (let a=0;a<N[0];a++, i+=4){ const x = B.lo[0] + (B.hi[0] - B.lo[0])*(a + 0.5)/N[0], y = B.lo[1] + (B.hi[1] - B.lo[1])*(b + 0.5)/N[1], z = B.lo[2] + (B.hi[2] - B.lo[2])*(c + 0.5)/N[2]; for (let k=0;k<4;k++){ const F = k < S.length ? B.F[S[k]] : null; H[i+k] = F ? code(F.allHollows(x, y, z, true)) : H[i]; O[i+k] = F ? code(-F.out(x, y, z)) : O[i]; } }
  const tex = d => { const t = new T.Data3DTexture(d, ...N); t.format = T.RGBAFormat; t.minFilter = t.magFilter = T.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return {value:t}; };
  return B.map = {hole:tex(H), rind:tex(O), beat:{value:new T.Vector3()}, lo:{value:V3(...B.lo)}, wide:{value:V3(...B.hi.map((h, k) => h - B.lo[k]))}};
}
const WALL_GRAIN = `
#ifdef WALLED
uniform highp sampler3D wHole; uniform highp sampler3D wRind; uniform vec3 wBeat; uniform vec3 wLo; uniform vec3 wWide; uniform vec4 wCoat; uniform vec3 wIn; uniform vec3 wOut;
vec3 walled(vec3 own, vec3 L){
  vec3 q = (L - wLo)/wWide; vec4 a = texture(wHole, q), b = texture(wRind, q); float far = ${(2*DEEP).toFixed(1)}*unit;
  float h = (a.r + dot(a.gba - vec3(a.r), wBeat) - 0.5)*far, o = (b.r + dot(b.gba - vec3(b.r), wBeat) - 0.5)*far, x = 0.62*L.x + 0.78*L.y + 0.4*L.z;
  vec3 c = grainOf(own, vec2(x, 0.5*(h - o)), -1.0); float f = max(fwidth(h), fwidth(o))*pxr;
  if (wCoat.x > 0.0 && h < wCoat.x + f){ c = mix(wIn, c, smoothstep(wCoat.x - f, wCoat.x, h)); c *= 1.0 - 0.6*pen(abs(h - wCoat.x), f, 1.0); }
  if (wCoat.y > 0.0 && o < wCoat.y + f){ c = mix(wOut, c, smoothstep(wCoat.y - f, wCoat.y, o)); c *= 1.0 - 0.5*pen(abs(o - wCoat.y), f, 1.0); }
  return c;
}
#endif
`;
const capOfRole = name => new T.Color((ROLES[roleOf(name)] || {}).cap || LOOK.cut.color);
/* ---------------- valves ----------------
   Leaves hang from a ring. Shut, they meet along the lines from its middle to its rim; open, they hang down the way through
   (leaves) or lie against the wall (pockets) */
function valveState(sh, open){
  const R = sh.radius, n = sh.leaves, L = sh.length, half = Math.PI/n, NU = 14, NV = 9, leaves = [], dir = (a, r, t) => [r*Math.cos(a), r*Math.sin(a), t], mix3 = (p, q, k) => p.map((v, i) => v + (q[i] - v)*k);
  for (let m=0;m<n;m++){ const mid = TAU*m/n, G = [];
    for (let i=0;i<=NU;i++){ const u = i/NU*2 - 1, a = mid + u*half, e = Math.abs(u), side = mid + Math.sign(u || 1)*half, row = []; G.push(row);
      for (let j=0;j<=NV;j++){ const v = j/NV; let shut, wide;
        if (sh.kind === 'leaves'){ const long = L*(0.5 + 0.5*Math.cos(u*Math.PI/2)**0.8), w = Math.min(1, v/0.78), meet = dir(side, e*R*0.98, 0.3*R*(1 - e*0.6));
          shut = mix3(dir(a, R, 0), meet, w); shut[2] -= 0.16*R*Math.sin(Math.PI*w)*(1 - 0.5*e*e); if (v > 0.78) shut[2] += (v - 0.78)/0.22*0.2*long;
          const r = R*(1 - 0.34*v + 0.12*v*v); wide = dir(a, r, long*v*0.96); }
        else { const foot = L*0.85*e*e, top = L*0.72, w = v, meet = dir(side, e*R*0.98, top + 0.06*L*(1 - e)); shut = mix3(dir(a, R, foot), meet, w); shut[2] -= 0.55*L*Math.sin(Math.PI*w)*(1 - e*e)*(1 - 0.35*w); if (v > 0.85) shut[2] += (v - 0.85)*0.5*L*(1 - e);
          wide = dir(a, R*(1 - 0.13*Math.sin(Math.PI*Math.min(1, v*0.62))*(1 - e**4)), foot + (L*(0.98 - 0.12*Math.cos(3*e)) - foot)*v); }
        row.push(mix3(shut, wide, open)); } }
    leaves.push(G); }
  return leaves;
}
function valveGeo(sh, open){
  const P = a => { const q = pointOf(a); return eLocal(q[0], q[1], q[2]*D2R); }, at = P(sh.at), t = P(sh.toward).sub(at).normalize(), a0 = V3(0, 0, 1).addScaledVector(t, -t.z); if (a0.length() < 0.15) a0.set(1, 0, 0).addScaledVector(t, -t.x); a0.normalize(); const b0 = V3().crossVectors(t, a0), c = Math.cos((sh.turn || 0)*D2R), s = Math.sin((sh.turn || 0)*D2R), a = a0.clone().multiplyScalar(c).addScaledVector(b0, s), b = b0.clone().multiplyScalar(c).addScaledVector(a0, -s), th = (sh.thickness || 0.07*sh.radius)/2;
  const world = q => at.clone().addScaledVector(a, q[0]).addScaledVector(b, q[1]).addScaledVector(t, q[2]), pos = [], idx = [], edges = [];
  valveState(sh, open).forEach(G => { const W = G.map(r => r.map(world)), nu = W.length, nv = W[0].length, N = W.map((r, i) => r.map((_, j) => { const du = W[Math.min(nu-1, i+1)][j].clone().sub(W[Math.max(0, i-1)][j]), dv = W[i][Math.min(nv-1, j+1)].clone().sub(W[i][Math.max(0, j-1)]), x = du.cross(dv), l = x.length(); return l > 1e-9 ? x.multiplyScalar(1/l) : V3(); })), base = pos.length/3, k2 = nu*nv;
    [1, -1].forEach(sg => W.forEach((r, i) => r.forEach((p, j) => { const w = th*sg*(j === nv - 1 ? 0.6 : 1); pos.push(p.x + N[i][j].x*w, p.y + N[i][j].y*w, p.z + N[i][j].z*w); }))); const id = (i, j, back) => base + (back ? k2 : 0) + i*nv + j, q4 = (p, q, r, s2) => idx.push(p, q, r, p, r, s2);
    for (let i=0;i<nu-1;i++) for (let j=0;j<nv-1;j++){ q4(id(i, j), id(i+1, j), id(i+1, j+1), id(i, j+1)); q4(id(i, j, 1), id(i, j+1, 1), id(i+1, j+1, 1), id(i+1, j, 1)); }
    for (let i=0;i<nu-1;i++){ q4(id(i, nv-1), id(i+1, nv-1), id(i+1, nv-1, 1), id(i, nv-1, 1)); q4(id(i, 0), id(i, 0, 1), id(i+1, 0, 1), id(i+1, 0)); } for (let j=0;j<nv-1;j++){ q4(id(0, j), id(0, j+1), id(0, j+1, 1), id(0, j, 1)); q4(id(nu-1, j), id(nu-1, j, 1), id(nu-1, j+1, 1), id(nu-1, j+1)); }
    edges.push(W); });
  return {pos, idx, edges};
}
// cords from the tips of the pillars to the free edge and the underside of every leaf, each parting in two or three near it
function cordsOf(sh, V, open){
  const C = sh.cords, tips = C.points.map(q => { const p = pointOf(q); return eLocal(p[0], p[1], p[2]*D2R); }), pos = [], idx = [], r = C.width/2, line = (P, w0, w1) => { const curve = new T.QuadraticBezierCurve3(...P), k = 6, row = pos.length/3; let N = null; for (let i=0;i<=k;i++){ const c = curve.getPoint(i/k), t = curve.getTangent(i/k); if (!N) N = Math.abs(t.z) > 0.8 ? V3(1, 0, 0) : V3(0, 0, 1); N.addScaledVector(t, -N.dot(t)).normalize(); const B = t.clone().cross(N), w = w0 + (w1 - w0)*i/k; for (let j=0;j<5;j++){ const a = j/5*TAU; pos.push(c.x + w*(N.x*Math.cos(a) + B.x*Math.sin(a)), c.y + w*(N.y*Math.cos(a) + B.y*Math.sin(a)), c.z + w*(N.z*Math.cos(a) + B.z*Math.sin(a))); } }
    for (let i=0;i<k;i++) for (let j=0;j<5;j++){ const a = row + i*5 + j, b = row + i*5 + (j+1)%5; idx.push(a, b, a + 5, b, b + 5, a + 5); } };
  V.edges.forEach((W, m) => { const nu = W.length - 1, nv = W[0].length - 1; for (let i=0;i<C.count;i++){ const f = (i + 0.5)/C.count, u = Math.round(f*nu), E = W[u][nv], rough = W[u][Math.round(nv*(0.62 + 0.2*hash1(i + 7*m)))], ends = [W[Math.max(0, u - 1)][nv], W[Math.min(nu, u + 1)][nv], rough];
      const near = tips.map((p, k) => [p.distanceTo(W[u][0]) + 0.02*k, p]).sort((x, y) => x[0] - y[0])[0][1], tip = near.clone().add(V3(hash1(i + m*31) - 0.5, 0, hash1(i*3 + m) - 0.5).multiplyScalar(5*r)), slack = open*0.1*near.distanceTo(E), fork = tip.clone().lerp(E, 0.55 + 0.2*hash1(i + 3)), bend = (p, q, s) => p.clone().lerp(q, 0.5).add(V3((hash1(i) - 0.5)*s, 0, (hash1(i + 9) - 0.5)*s));
      line([tip, bend(tip, fork, slack*2), fork], r*1.25, r); ends.forEach(e => line([fork, bend(fork, e, slack), e], r*0.8, r*0.6)); } });
  return {pos, idx};
}
function flatGeo(q){ const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(q.pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(new Float32Array(q.pos.length/3*2), 2)); g.setIndex(q.idx); g.computeVertexNormals(); return g; }
function steps01(make, by, name, g){      // a piece whose way is no straight one: its shape at five places of the way, and between two of them a mix
  const K = 4, at = []; for (let k=0;k<=K;k++) at.push(make(k/K)); const A = at.map(q => new Float32Array(q.attributes.position.array)), B = at.map(q => new Float32Array(q.attributes.normal.array)); let was = -1;
  const set = v => { v = clamp(v, 0, 1); if (Math.abs(v - was) < 2e-3) return; was = v; const i = Math.min(K - 1, Math.floor(v*K)), f = v*K - i; [['position', A], ['normal', B]].forEach(([n, S]) => { const q = g.attributes[n], a = q.array; for (let j=0;j<a.length;j++) a[j] = S[i][j] + (S[i+1][j] - S[i][j])*f; q.needsUpdate = true; }); g.boundingSphere = null; }; set(0); SWELLS.push({by, name, now:() => Math.max(0, was), set});
}
// draws the shapes of this file. True when it was one of them
function buildBody(part, sh, X){
  const {id, N, parent, C} = X, own = (g, m, name) => { const o = new T.Mesh(g, m); o.userData.part = id; o.userData.outer = !!C; o.userData.wall = true; o.userData.open = sh.clip; o.frustumCulled = false; parent.add(o); pickables.push(o); (name || N).meshes.push(o); if (C) outerParts.add(id); return o; };
  const dress = (name, o) => { const m = M(id, name, Object.assign(C ? {clip:true, grain:FLAT_GRAIN[roleOf(name)]} : {}, o)); if (C){ m.clippingPlanes = C.planes; m.clipIntersection = true; C.mats.push(m); } return m; };
  if (sh.type === 'body'){
    const B = bodyOf(sh.name), look = roleOf(sh.material) === 'muscle' ? {slant:[Math.round(TAU*B.F[''].size/(0.2*GRAIN_UNIT())), 1.4/GRAIN_UNIT()]} : {}; own(B.sides[0], dress(sh.material, Object.assign({side:T.FrontSide}, look)));
    if (C){ const walls = B.F[''].hollows.length ? {walls:wallMap(B), coats:[sh.lining, sh.skin]} : {}, m = own(B.all, dress(sh.material, Object.assign({side:T.BackSide}, walls))); vaneSets.push({build(cf){ m.visible = cf > 0; }}); }      // (shut, it has no cut face: seen through, its far side would show)
    return true;
  }
  if (sh.type === 'hollow'){ const B = bodyOf(sh.of), k = (B.sh.hollows || []).findIndex(h => h.name === sh.name); own(B.sides[k + 1], dress(sh.material, {side:T.FrontSide})); return true; }
  if (sh.type === 'valve'){
    const make = v => flatGeo(valveGeo(sh, v)), g = make(0); own(g, dress(sh.material)); steps01(make, sh.by, sh.name, g);
    if (sh.cords){ const mk = v => flatGeo(cordsOf(sh, valveGeo(sh, v), v)), c = mk(0); own(c, dress(sh.cords.material || 'tendon')); N.meshes[N.meshes.length - 1].userData.noInk = N.meshes[N.meshes.length - 1].userData.fine = true; steps01(mk, sh.by, sh.name + '-cords', c); }
    return true;
  }
  return false;
}
// what runs over a body goes along with it: every point keeps its height above the surface
function carriedOn(name, g){
  const B = bodyOf(name), q = g.attributes.position, F0 = B.F[''], e = 0.02*F0.size; const cell = 0.05*F0.size, idOf = (x, y, z) => Math.round(x/cell) + 512*(Math.round(y/cell) + 512*Math.round(z/cell)); { const a = q.array, least = 0.045*F0.size, known = new Map(); for (let i=0;i<a.length;i+=3){ const X = a[i], Y = a[i+1], Z = a[i+2], id = idOf(X, Y, Z); let k = known.get(id); if (!k){ const v = F0.skin(X, Y, Z), x = F0.skin(X + e, Y, Z) - v, y = F0.skin(X, Y + e, Z) - v, z = F0.skin(X, Y, Z + e) - v, l = Math.sqrt(x*x + y*y + z*z) || 1; known.set(id, k = [v, x/l, y/l, z/l, X, Y, Z]); }
    const v = k[0] + (X - k[4])*k[1] + (Y - k[5])*k[2] + (Z - k[6])*k[3]; if (v < least){ a[i] += k[1]*(least - v); a[i+1] += k[2]*(least - v); a[i+2] += k[3]*(least - v); } } q.needsUpdate = true; }      // (none of it sinks into the wall: it would show in the cut)
  if (!B.by.length) return; const P = q.array.slice(), n = P.length/3, goals = {};
  B.by.forEach(q => { const F = B.F[q], A = P.slice(), known = new Map(); for (let i=0;i<n;i++){ const id = idOf(A[3*i], A[3*i+1], A[3*i+2]), was = known.get(id); if (was){ A[3*i] += was[0]; A[3*i+1] += was[1]; A[3*i+2] += was[2]; continue; } let x = A[3*i], y = A[3*i+1], z = A[3*i+2]; const h = F0.skin(x, y, z); for (let t=0;t<2;t++){ const v = F.skin(x, y, z), a = F.skin(x + e, y, z) - v, b = F.skin(x, y + e, z) - v, c = F.skin(x, y, z + e) - v, s = (v - h)*e/((a*a + b*b + c*c) || 1); x -= a*s; y -= b*s; z -= c*s; } known.set(id, [x - A[3*i], y - A[3*i+1], z - A[3*i+2]]); A[3*i] = x; A[3*i+1] = y; A[3*i+2] = z; } goals[q] = {pos:A}; });
  morphs(g, {pos:P}, goals, name);
}
