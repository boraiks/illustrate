// Put into a page's own scope by tests/flicker.py. What a reader sees of each part: which labels are black, pale or have a line with the
// cutaway shut and open, and which parts stand in a step's close-up at a moment of the clock
const SHOWN = (() => {
  const labels = cut => { applyCut(cutS = cut); updateCamera(); linesReady = false; placeLines(); return Object.fromEntries(LABELS.map(L => [L.id, {pale:L.el.classList.contains('hid'), line:!!L.line.getAttribute('d') && L.line.style.display !== 'none'}])); };
  function closeUp(step, play){
    goStep(step - 1); HOLD = {play}; settleQuantities(); updateMovers(0); fadeParts(); LENS.jump(step - 1);
    const draw = renderer.render, seen = {}; renderer.render = function (s, c){ if (s === scene && c !== camera) scene.traverse(o => { if (o.isMesh && o.visible && o.userData.lens && o.userData.part) seen[o.userData.part] = Math.max(seen[o.userData.part] || 0, ...[].concat(o.material).map(m => m.uniforms && m.uniforms.opacity ? m.uniforms.opacity.value : 1)); }); return draw.call(this, s, c); };
    try { LENS.render(); } finally { renderer.render = draw; } return seen;
  }
  return views => ({shut:labels(0), open:labels(1), close:views.map(v => closeUp(...v))});
})();
