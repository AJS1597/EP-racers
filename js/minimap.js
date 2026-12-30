export class Minimap {
  constructor(canvas, world, meta, data) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.world = world;
    this.meta = meta;
    this.scale = 0.28; // px per metre in prerender
    const b = meta.bounds;
    this.minx = b.minx - 30;
    this.minz = b.minz - 30;
    const W = Math.ceil((b.maxx - b.minx + 60) * this.scale);
    const H = Math.ceil((b.maxz - b.minz + 60) * this.scale);
    const off = document.createElement('canvas');
    off.width = W; off.height = H;
    const g = off.getContext('2d');
    const X = x => (x - this.minx) * this.scale;
    const Z = z => (z - this.minz) * this.scale;

    g.fillStyle = '#0a1420';
    g.fillRect(0, 0, W, H);

    // land
    g.beginPath();
    world.boundary.forEach(([x, z], i) => { if (i === 0) g.moveTo(X(x), Z(z)); else g.lineTo(X(x), Z(z)); });
    g.closePath();
    g.fillStyle = '#141d2b';
    g.fill();

    // green
    g.fillStyle = '#16281c';
    for (const gr of data.green) {
      g.beginPath();
      gr.p.forEach(([x, z], i) => { if (i === 0) g.moveTo(X(x), Z(z)); else g.lineTo(X(x), Z(z)); });
      g.closePath(); g.fill();
    }
    // water
    g.fillStyle = '#0d2b44';
    for (const w of data.water) {
      g.beginPath();
      w.p.forEach(([x, z], i) => { if (i === 0) g.moveTo(X(x), Z(z)); else g.lineTo(X(x), Z(z)); });
      g.closePath(); g.fill();
    }
    // roads
    g.lineCap = 'round'; g.lineJoin = 'round';
    for (const pass of [0, 1]) {
      for (const r of data.roads) {
        const major = r.c <= 2;
        const mid = r.c === 3;
        if (pass === 0 ? !major : (major || r.k === 'service')) continue;
        g.strokeStyle = major ? '#7e93b8' : mid ? '#5f7291' : '#3e4c63';
        g.lineWidth = Math.max(0.8, (major ? 2.2 : 1.2));
        g.beginPath();
        r.p.forEach(([x, z], i) => { if (i === 0) g.moveTo(X(x), Z(z)); else g.lineTo(X(x), Z(z)); });
        g.stroke();
      }
    }
    // boundary
    g.strokeStyle = '#ffd34d';
    g.lineWidth = 1.6;
    g.beginPath();
    world.boundary.forEach(([x, z], i) => { if (i === 0) g.moveTo(X(x), Z(z)); else g.lineTo(X(x), Z(z)); });
    g.closePath(); g.stroke();

    // landmarks
    for (const lm of meta.landmarks) {
      g.fillStyle = '#ff4fa8';
      g.beginPath(); g.arc(X(lm.x), Z(lm.z), 2.4, 0, Math.PI * 2); g.fill();
    }
    this.map = off;
  }

  draw(px, pz, yaw, zoom = 0.55) {
    const c = this.ctx;
    const W = this.canvas.width, H = this.canvas.height;
    const cx = W / 2, cy = H / 2;
    c.clearRect(0, 0, W, H);
    c.save();
    c.beginPath(); c.arc(cx, cy, cx - 1, 0, Math.PI * 2); c.clip();
    c.fillStyle = '#0a1420';
    c.fillRect(0, 0, W, H);
    const k = zoom / this.scale;
    const mx = (px - this.minx) * this.scale;
    const mz = (pz - this.minz) * this.scale;
    c.translate(cx, cy);
    c.rotate(yaw + Math.PI);
    c.scale(k, k);
    c.translate(-mx, -mz);
    c.drawImage(this.map, 0, 0);
    // view cone-ish arrow drawn in map space is not needed
    c.restore();

    // player arrow (heading up)
    c.save();
    c.translate(cx, cy);
    c.fillStyle = '#ffffff';
    c.strokeStyle = '#ff3fa4';
    c.lineWidth = 2;
    c.beginPath();
    c.moveTo(0, -9); c.lineTo(6.5, 7); c.lineTo(0, 3.5); c.lineTo(-6.5, 7);
    c.closePath(); c.fill(); c.stroke();
    c.restore();

    // north marker
    const nx = cx + Math.sin(yaw + Math.PI) * (cx - 14);
    const ny = cy - Math.cos(yaw + Math.PI) * (cy - 14);
    c.fillStyle = '#ffd34d';
    c.font = 'bold 11px sans-serif';
    c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('N', nx, ny);
  }
}
