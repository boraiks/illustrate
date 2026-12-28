// Put into a page's own scope by tests/flicker.py. It turns the drawing by hairs and looks for points that go one way and come back:
// two surfaces in one place that show by turns, lines that jump, patterns too fine for the canvas. Nothing that only moves does so.
const FLICKER = (() => {
  const cv = document.createElement('canvas'), g = cv.getContext('2d', {willReadFrequently:true});
  // what the reader's screen shows of the canvas, on white
  const grab = () => { const k = (window.devicePixelRatio || 1)*scale, w = Math.round(VR.w*k), h = Math.round(VR.h*k); if (cv.width !== w || cv.height !== h){ cv.width = w; cv.height = h; }
    g.globalCompositeOperation = 'copy'; g.drawImage(renderer.domElement, 0, 0, w, h); g.globalCompositeOperation = 'destination-over'; g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); return g.getImageData(0, 0, w, h); };
  // a view: {step, cut, az, el (degrees from the page's own view), z: how far enlarged}
  function state(s){
    viewAnim = null; hover = null; pinned = null; QORDER.forEach(k => { if (QDEF[k].type === 'clock') Q[k] = QDEF[k].start || 0; });
    if (s.step){ opening = false; overview = false; anew(s.step - 1); setStepUI(s.step - 1); prevStep = s.step - 1; setStepCut(s.step - 1, true); if (LENS) LENS.jump(s.step - 1); settleQuantities(); }
    else { opening = true; overview = true; settle(START_L); setStepUI(0); setStepCut(-1, true); if (LENS) LENS.jump(0); }
    stepBlend = 1; cutS = s.cut ?? 1; applyCut(cutS); for (let i=0;i<40;i++) updateEmphasis(0.1);
    const v = stepView(s.step ? s.step - 1 : -1), far = s.z || Math.abs(s.az || 0) > 22 || Math.abs(s.el || 0) > 6; az = v.az + (s.az || 0)*D2R; el = v.el + (s.el || 0)*D2R; pan = v.pan; ZM.home = far ? {az:v.az, el:v.el, pan:v.pan} : null; ZM.dist = viewDist(v.az, v.el);
    ZM.z = s.z || 1; ZM.x = ZM.y = 0; if (ZM.z !== 1){ ZM.x = W/2*(1 - 1/ZM.z); ZM.y = H*0.42*(1 - 1/ZM.z); } VR.still = false; ZM.on = ZM.z !== 1; cover(ZM.on); ZM.applied = 0; engine.updateMatrixWorld(true); updateMovers(0);
  }
  // of every thousand points of the drawing, how many flicker, each by how strongly it does
  function score(s){
    state(s); const F = []; for (let i=0;i<5;i++){ updateCamera(); renderFrame(); F.push(grab().data); az += 0.02*D2R; el += 0.008*D2R; }
    let sum = 0, drawn = 0; for (let p=0;p<F[0].length;p+=4){ if (F[0][p] + F[0][p+1] + F[0][p+2] < 750) drawn++; let v = 0; for (let i=1;i<4;i++) for (let c=0;c<3;c++){ const a = F[i][p+c] - F[i-1][p+c], b = F[i][p+c] - F[i+1][p+c]; if (a*b > 0) v = Math.max(v, Math.min(Math.abs(a), Math.abs(b))); } if (v > 24) sum += v; }
    return drawn ? 1000*sum/255/drawn : 0;
  }
  const VIEWS = [{}, {az:-12, el:-5}, {az:17, el:4}, {az:90, el:20}, {az:180}, {az:270, el:45}, {z:2.4}, {z:2.4, az:60, el:20}, {cut:0}, {cut:0.6, az:14}].concat(STEPS.map((_, i) => ({step:i + 1, az:8, el:2})));
  return () => VIEWS.map(s => [JSON.stringify(s), +score(s).toFixed(3)]);
})();
