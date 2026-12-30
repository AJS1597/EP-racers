import * as THREE from '../vendor/three/three.module.min.js';

export const CAR_SPECS = [
  {
    id: 'riverside', name: 'Riverside GT', tag: 'Balanced tuner',
    color: 0x2f7bff, neon: 0x2fb8ff,
    maxSpeed: 56, accel: 15.5, brake: 26, grip: 5.2, turn: 2.05, drag: 0.35,
  },
  {
    id: 'trail', name: 'Wampanoag RS', tag: 'Top speed, loose rear',
    color: 0xff6a1a, neon: 0xff8a2a,
    maxSpeed: 64, accel: 14.0, brake: 24, grip: 4.2, turn: 1.8, drag: 0.3,
  },
  {
    id: 'willett', name: 'Willett Drift', tag: 'Grip + handbrake drift',
    color: 0xff3fa4, neon: 0xff3fd0,
    maxSpeed: 51, accel: 16.5, brake: 27, grip: 6.0, turn: 2.4, drag: 0.38,
  },
];

function box(w, h, d, color, x, y, z, opts = {}) {
  const g = new THREE.BoxGeometry(w, h, d);
  if (opts.rx) g.rotateX(opts.rx);
  if (opts.rz) g.rotateZ(opts.rz);
  const m = new THREE.MeshStandardMaterial({
    color: opts.color || color,
    roughness: opts.rough ?? 0.45,
    metalness: opts.metal ?? 0.55,
    emissive: opts.emissive || 0x000000,
    emissiveIntensity: opts.ei ?? 1,
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.position.set(x, y, z);
  return mesh;
}

export function buildCarMesh(spec) {
  const g = new THREE.Group();
  // body: front is +z
  g.add(box(1.86, 0.5, 4.3, spec.color, 0, 0.58, 0, { metal: 0.6, rough: 0.35 }));
  // nose/wedge
  g.add(box(1.78, 0.26, 1.3, spec.color, 0, 0.86, 1.42, { rx: 0.1, metal: 0.6, rough: 0.35 }));
  // cabin
  g.add(box(1.58, 0.5, 1.9, 0x0b1020, 0, 1.08, -0.15, { metal: 0.2, rough: 0.15 }));
  g.add(box(1.62, 0.1, 1.5, spec.color, 0, 1.36, -0.2, { metal: 0.6, rough: 0.35 }));
  // windshield
  g.add(box(1.5, 0.42, 0.08, 0x1a2340, 0, 1.08, 0.86, { rx: -0.55, metal: 0.3, rough: 0.1 }));
  // spoiler
  g.add(box(1.7, 0.07, 0.42, 0x111622, 0, 1.16, -2.02, { metal: 0.5, rough: 0.4 }));
  g.add(box(0.12, 0.32, 0.2, 0x111622, 0.6, 0.98, -2.0, {}));
  g.add(box(0.12, 0.32, 0.2, 0x111622, -0.6, 0.98, -2.0, {}));
  // side skirts
  g.add(box(0.1, 0.18, 2.6, 0x0c0f17, 0.95, 0.36, 0, {}));
  g.add(box(0.1, 0.18, 2.6, 0x0c0f17, -0.95, 0.36, 0, {}));
  // headlights
  const hl = new THREE.MeshStandardMaterial({ color: 0xfff6d8, emissive: 0xfff0c0, emissiveIntensity: 2.5, roughness: 0.2 });
  for (const sx of [-0.62, 0.62]) {
    const h = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.16, 0.08), hl);
    h.position.set(sx, 0.72, 2.16);
    g.add(h);
  }
  // tail lights
  const tl = new THREE.MeshStandardMaterial({ color: 0xff2020, emissive: 0xff1414, emissiveIntensity: 2.2, roughness: 0.3 });
  for (const sx of [-0.62, 0.62]) {
    const t = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.13, 0.06), tl);
    t.position.set(sx, 0.74, -2.16);
    g.add(t);
  }
  // wheels
  const wheelGeo = new THREE.CylinderGeometry(0.36, 0.36, 0.28, 14);
  wheelGeo.rotateZ(Math.PI / 2);
  const wheelMat = new THREE.MeshStandardMaterial({ color: 0x0a0a0c, roughness: 0.85, metalness: 0.1 });
  const rimMat = new THREE.MeshStandardMaterial({ color: 0xbfc8d8, roughness: 0.3, metalness: 0.9 });
  const wheels = [];
  for (const [sx, sz] of [[0.87, 1.32], [-0.87, 1.32], [0.87, -1.35], [-0.87, -1.35]]) {
    const w = new THREE.Mesh(wheelGeo, wheelMat);
    w.position.set(sx, 0.36, sz);
    g.add(w);
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.3, 10).rotateZ(Math.PI / 2), rimMat);
    rim.position.copy(w.position);
    g.add(rim);
    wheels.push(w);
  }
  // underglow (soft radial blob)
  const gc = document.createElement('canvas');
  gc.width = 128; gc.height = 128;
  const gg = gc.getContext('2d');
  const grd = gg.createRadialGradient(64, 64, 4, 64, 64, 62);
  grd.addColorStop(0, 'rgba(255,255,255,0.95)');
  grd.addColorStop(0.45, 'rgba(255,255,255,0.55)');
  grd.addColorStop(1, 'rgba(255,255,255,0)');
  gg.fillStyle = grd; gg.fillRect(0, 0, 128, 128);
  const gtex = new THREE.CanvasTexture(gc);
  const glowMat = new THREE.MeshBasicMaterial({
    color: spec.neon, map: gtex, transparent: true, opacity: 0.75,
    blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 5.8), glowMat);
  glow.rotation.x = -Math.PI / 2;
  glow.position.y = 0.07;
  g.add(glow);
  const under = new THREE.PointLight(spec.neon, 10, 9, 2);
  under.position.set(0, 0.25, 0);
  g.add(under);

  // headlight spot
  const spot = new THREE.SpotLight(0xfff0cf, 180, 75, 0.55, 0.55, 1.5);
  spot.position.set(0, 0.85, 1.9);
  spot.target.position.set(0, 0.1, 22);
  g.add(spot);
  g.add(spot.target);

  return { group: g, wheels, glow, glowMat, spot, under };
}

export class PlayerCar {
  constructor(spec, spawnX, spawnZ, dirX, dirZ) {
    this.spec = spec;
    this.x = spawnX;
    this.z = spawnZ;
    this.yaw = Math.atan2(dirX, dirZ);
    this.vx = 0; this.vz = 0;
    this.steer = 0;
    this.nitro = 1;
    this.driftScore = 0;
    this.driftTimer = 0;
    this.speed = 0;
    this.vf = 0; this.vl = 0;
    this.collided = 0;
  }

  place(x, z, yaw) {
    this.x = x; this.z = z; this.yaw = yaw; this.vx = 0; this.vz = 0; this.steer = 0;
    this.speed = 0; this.vf = 0; this.vl = 0;
  }

  update(dt, input, world) {
    const s = this.spec;
    const sinY = Math.sin(this.yaw), cosY = Math.cos(this.yaw);
    // forward = (sin, cos), right = (cos, -sin)? right-hand: right = (cos, -sin)
    const fx = sinY, fz = cosY;
    const rx = cosY, rz = -sinY;

    let vf = this.vx * fx + this.vz * fz;
    let vl = this.vx * rx + this.vz * rz;

    const offroad = !world.onRoad(this.x, this.z);
    const onRoadMul = offroad ? 0.62 : 1;

    const throttling = input.gas;
    const braking = input.brake;
    const boosting = input.nitro && this.nitro > 0.02 && throttling;
    const maxSpeed = s.maxSpeed * (boosting ? 1.22 : 1) * (offroad ? 0.72 : 1);

    // engine
    if (throttling && vf < maxSpeed) {
      const a = s.accel * (boosting ? 1.55 : 1) * onRoadMul * (1 - Math.max(0, vf) / maxSpeed * 0.75);
      vf += a * dt;
    }
    // brake / reverse
    if (braking) {
      if (vf > 0.6) vf -= s.brake * dt;
      else if (vf > -11) vf -= s.accel * 0.55 * dt;
    }
    // handbrake: strong forward decel, low lateral grip
    const hand = input.hand;
    if (hand) vf -= Math.sign(vf) * Math.min(Math.abs(vf), 12 * dt);

    if (boosting) this.nitro = Math.max(0, this.nitro - 0.38 * dt);
    else this.nitro = Math.min(1, this.nitro + 0.085 * dt);

    // steering
    const targetSteer = (input.left ? 1 : 0) - (input.right ? 1 : 0);
    const steerSpeed = 5.5;
    this.steer += (targetSteer - this.steer) * Math.min(1, steerSpeed * dt);
    const speedRatio = Math.min(1, Math.abs(vf) / s.maxSpeed);
    const turnRate = s.turn * (1 - 0.45 * speedRatio) * (hand ? 1.35 : 1);
    if (Math.abs(vf) > 0.4) {
      this.yaw += this.steer * turnRate * Math.min(1, Math.abs(vf) / 7) * Math.sign(vf) * dt;
    }

    // lateral grip
    const grip = s.grip * (hand ? 0.22 : 1) * (offroad ? 0.55 : 1);
    vl *= Math.exp(-grip * dt);

    // drag
    const drag = s.drag + (offroad ? 1.4 : 0);
    vf *= Math.exp(-drag * dt * 0.35);
    if (!throttling && !braking) vf *= Math.exp(-0.55 * dt);
    if (Math.abs(vf) < 0.05 && !throttling && !braking) vf = 0;

    this.vf = vf; this.vl = vl;
    this.vx = fx * vf + rx * vl;
    this.vz = fz * vf + rz * vl;

    // integrate with collision
    let nx = this.x + this.vx * dt;
    let nz = this.z + this.vz * dt;
    if (world.blocked(nx, nz)) {
      // slide along axes
      if (!world.blocked(nx, this.z)) {
        nz = this.z; this.vz *= -0.15;
      } else if (!world.blocked(this.x, nz)) {
        nx = this.x; this.vx *= -0.15;
      } else {
        nx = this.x; nz = this.z; this.vx *= -0.2; this.vz *= -0.2;
      }
      this.collided = 1;
    } else {
      this.collided = Math.max(0, this.collided - dt * 2);
    }
    this.x = nx; this.z = nz;
    this.speed = Math.hypot(this.vx, this.vz);

    // drift scoring
    const drifting = Math.abs(vl) > 3.2 && Math.abs(vf) > 7 && !offroad;
    if (drifting) {
      this.driftScore += Math.abs(vl) * dt * 4;
      this.driftTimer = 1.4;
    } else if (this.driftTimer > 0) {
      this.driftTimer -= dt;
      if (this.driftTimer <= 0) this.driftScore = 0;
    }
  }
}
