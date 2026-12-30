import * as THREE from '../vendor/three/three.module.min.js';

const SPEED_BY_CLASS = { 0: 21, 1: 17, 2: 14, 3: 12, 4: 9.5, 5: 7 };
const COLORS = [0xdddddd, 0x2a2d33, 0x8a1c1c, 0x1c3f8a, 0x9aa0a8, 0x1f6b3a, 0xc9b04a, 0x5b2d7a, 0xe8e8e8];

export class Traffic {
  constructor(scene, paths, maxCars = 70) {
    this.paths = paths;
    this.cars = [];
    // simple car geometry (body + cabin) merged as boxes
    const body = new THREE.BoxGeometry(1.8, 0.55, 4.1);
    body.translate(0, 0.55, 0);
    const cabin = new THREE.BoxGeometry(1.55, 0.5, 1.9);
    cabin.translate(0, 1.05, -0.15);
    const geo = mergeSimple([body, cabin]);
    const mat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    this.mesh = new THREE.InstancedMesh(geo, mat, maxCars);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.maxCars = maxCars;

    this.usable = paths.filter(p => p.p.length > 3);
    this._repathAcc = 0;
    for (let i = 0; i < maxCars; i++) {
      const car = { path: null, acc: [0], total: 1, dir: 1, s: 0, speed: 10, lane: 1.7, color: COLORS[Math.floor(Math.random() * COLORS.length)] };
      this._assignPath(car, 0, 0, true);
      const c = new THREE.Color(car.color);
      this.mesh.setColorAt(i, c);
      this.cars.push(car);
    }
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
    scene.add(this.mesh);
    this._m = new THREE.Matrix4();
    this._q = new THREE.Quaternion();
    this._p = new THREE.Vector3();
    this._s = new THREE.Vector3(1, 1, 1);
    this._up = new THREE.Vector3(0, 1, 0);
  }

  _assignPath(car, px, pz, any = false) {
    const usable = this.usable;
    let path = null;
    for (let tries = 0; tries < 40; tries++) {
      const cand = usable[Math.floor(Math.random() * usable.length)];
      if (any && tries > 0) { path = cand; break; }
      // need a vertex near the player, and not right on top of the player
      let near = false, tooNear = false;
      for (const [x, z] of cand.p) {
        const d = Math.hypot(x - px, z - pz);
        if (d < 380) near = true;
        if (d < 45 && d > 0) tooNear = true;
      }
      if (near && !tooNear) { path = cand; break; }
    }
    if (!path) path = usable[Math.floor(Math.random() * usable.length)];
    const acc = [0];
    for (let k = 1; k < path.p.length; k++) {
      acc.push(acc[k - 1] + Math.hypot(path.p[k][0] - path.p[k - 1][0], path.p[k][1] - path.p[k - 1][1]));
    }
    car.path = path;
    car.acc = acc;
    car.total = acc[acc.length - 1] || 1;
    car.dir = path.one ? 1 : (Math.random() < 0.5 ? 1 : -1);
    car.speed = (SPEED_BY_CLASS[path.c] || 10) * (0.85 + Math.random() * 0.3);
    car.s = Math.random() * car.total;
  }

  _sample(path, acc, s) {
    // binary search
    let lo = 0, hi = acc.length - 1;
    while (lo + 1 < hi) {
      const mid = (lo + hi) >> 1;
      if (acc[mid] <= s) lo = mid; else hi = mid;
    }
    const a = path.p[lo], b = path.p[hi];
    const seg = acc[hi] - acc[lo] || 1;
    const t = (s - acc[lo]) / seg;
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, b[0] - a[0], b[1] - a[1]];
  }

  update(dt, playerX, playerZ) {
    const m = this._m, q = this._q, p = this._p, s = this._s, up = this._up;
    this._repathAcc += dt;
    const doRepath = this._repathAcc > 1.2;
    if (doRepath) this._repathAcc = 0;
    for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i];
      if (doRepath) {
        const [cx, cz] = this._sample(c.path, c.acc, c.s);
        const dd = Math.hypot(cx - playerX, cz - playerZ);
        if (dd > 520) { this._assignPath(c, playerX, playerZ); }
      }
      c.s += c.speed * c.dir * dt;
      if (c.s > c.total) c.s -= c.total;
      if (c.s < 0) c.s += c.total;
      const [x, z, dx, dz] = this._sample(c.path, c.acc, c.s);
      const len = Math.hypot(dx, dz) || 1;
      const ux = dx / len * c.dir, uz = dz / len * c.dir;
      // right lane offset: right vector = (uz, -ux)? forward=(ux,uz), right in xz (z south) -> (uz, -ux)? test: forward north (0,-1): right should be east (1,0): (uz,-ux)=(-1,0) wrong sign; use (-uz, ux)
      const off = c.lane;
      const px = x + (-uz) * off + 0;
      const pz = z + (ux) * off + 0;
      p.set(px, 0, pz);
      const yaw = Math.atan2(ux, uz);
      q.setFromAxisAngle(up, yaw);
      m.compose(p, q, s);
      this.mesh.setMatrixAt(i, m);
    }
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  collide(player) {
    // simple push-away collision against nearest traffic cars
    let hit = false;
    for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i];
      const [x, z] = this._sample(c.path, c.acc, c.s);
      const dx = player.x - x, dz = player.z - z;
      const d2 = dx * dx + dz * dz;
      if (d2 < 3.2 * 3.2) {
        const d = Math.sqrt(d2) || 0.01;
        player.x += (dx / d) * (3.2 - d) * 0.6;
        player.z += (dz / d) * (3.2 - d) * 0.6;
        player.vx *= 0.55; player.vz *= 0.55;
        hit = true;
      }
    }
    return hit;
  }
}

function mergeSimple(geos) {
  const pos = [];
  for (const g of geos) {
    const ng = g.toNonIndexed();
    const a = ng.getAttribute('position').array;
    for (let i = 0; i < a.length; i++) pos.push(a[i]);
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  out.computeVertexNormals();
  return out;
}
