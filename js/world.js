import * as THREE from '../vendor/three/three.module.min.js';

export const DATA_FILES = ['meta', 'roads', 'buildings', 'water', 'green', 'traffic', 'pois'];

export async function loadAll(onProgress) {
  const out = {};
  let done = 0;
  await Promise.all(DATA_FILES.map(async (k) => {
    const r = await fetch(`./game-data/${k}.json`);
    if (!r.ok) throw new Error(`Failed to load game-data/${k}.json (${r.status})`);
    out[k] = await r.json();
    done++;
    if (onProgress) onProgress(done / DATA_FILES.length);
  }));
  return out;
}

// ---------- small geometry helpers ----------
export function mergeGeoms(list) {
  // list of {pos: number[], nor?: number[], uv?: number[]}
  const pos = [], nor = [], uv = [];
  let hasNor = list.every(g => g.nor), hasUv = list.every(g => g.uv);
  for (const g of list) {
    for (let i = 0; i < g.pos.length; i++) pos.push(g.pos[i]);
    if (hasNor) for (let i = 0; i < g.nor.length; i++) nor.push(g.nor[i]);
    if (hasUv) for (let i = 0; i < g.uv.length; i++) uv.push(g.uv[i]);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  if (hasNor) geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  if (hasUv) geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return geo;
}

function geomFromArrays(pos, col) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  if (col) geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.computeVertexNormals();
  return geo;
}

export function pointInRing(x, z, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], zi = ring[i][1];
    const xj = ring[j][0], zj = ring[j][1];
    if (((zi > z) !== (zj > z)) && (x < (xj - xi) * (z - zi) / (zj - zi) + xi)) inside = !inside;
  }
  return inside;
}

function flatRing(ring, y, mat) {
  const shape = new THREE.Shape();
  for (let i = 0; i < ring.length; i++) {
    const [x, z] = ring[i];
    if (i === 0) shape.moveTo(x, -z); else shape.lineTo(x, -z);
  }
  shape.closePath();
  const geo = new THREE.ShapeGeometry(shape);
  geo.rotateX(-Math.PI / 2);
  geo.translate(0, y, 0);
  return new THREE.Mesh(geo, mat);
}

function makeWindowTexture() {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#1b1e28';
  g.fillRect(0, 0, 256, 256);
  // subtle wall color tiles
  for (let ty = 0; ty < 4; ty++) {
    for (let tx = 0; tx < 4; tx++) {
      const r = Math.random();
      g.fillStyle = r < 0.3 ? '#232736' : r < 0.6 ? '#1a1d27' : '#20222c';
      g.fillRect(tx * 64, ty * 64, 64, 64);
    }
  }
  // windows: 4x4 cells of 64px; window 36x30 centred
  for (let ty = 0; ty < 4; ty++) {
    for (let tx = 0; tx < 4; tx++) {
      const x = tx * 64 + 14, y = ty * 64 + 17;
      const lit = Math.random();
      if (lit < 0.30) g.fillStyle = Math.random() < 0.7 ? '#ffd68a' : '#ffeec2';
      else if (lit < 0.40) g.fillStyle = '#9fd2ff';
      else g.fillStyle = '#0d1119';
      g.fillRect(x, y, 36, 30);
      g.fillStyle = 'rgba(0,0,0,0.45)';
      g.fillRect(x, y + 14, 36, 2);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function makeSignTexture(text, color) {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 128;
  const g = c.getContext('2d');
  g.clearRect(0, 0, 512, 128);
  let fs = 64;
  g.font = `italic 900 ${fs}px "Segoe UI", Arial, sans-serif`;
  const tw = g.measureText(text).width;
  if (tw > 470) {
    fs = Math.max(24, Math.floor(fs * 470 / tw));
    g.font = `italic 900 ${fs}px "Segoe UI", Arial, sans-serif`;
  }
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.shadowColor = color; g.shadowBlur = 26;
  g.fillStyle = color;
  g.fillText(text, 256, 68);
  g.shadowBlur = 8; g.fillStyle = '#ffffff';
  g.fillText(text, 256, 68);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function glowTexture() {
  const c = document.createElement('canvas');
  c.width = 64; c.height = 64;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, 'rgba(255,255,255,1)');
  grd.addColorStop(0.25, 'rgba(255,240,210,0.75)');
  grd.addColorStop(0.6, 'rgba(255,220,170,0.18)');
  grd.addColorStop(1, 'rgba(255,220,170,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
  const tex = new THREE.CanvasTexture(c);
  tex.generateMipmaps = false;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  return tex;
}

const ROAD_COLORS = {
  0: [0.33, 0.35, 0.41], 1: [0.32, 0.34, 0.4], 2: [0.3, 0.32, 0.38],
  3: [0.26, 0.28, 0.33], 4: [0.21, 0.23, 0.27], 5: [0.17, 0.18, 0.22],
};

export function buildWorld(scene, data) {
  const { meta, roads, buildings, water, green, pois } = data;
  const boundary = meta.boundary;
  const b = meta.bounds;
  const pad = 60;
  const minx = b.minx - pad, maxx = b.maxx + pad, minz = b.minz - pad, maxz = b.maxz + pad;

  // ---- water base plane (everything outside the land is dark water) ----
  {
    const geo = new THREE.PlaneGeometry(maxx - minx + 3000, maxz - minz + 3000);
    geo.rotateX(-Math.PI / 2);
    geo.translate((minx + maxx) / 2, -0.35, (minz + maxz) / 2);
    const mat = new THREE.MeshLambertMaterial({ color: 0x081726 });
    scene.add(new THREE.Mesh(geo, mat));
  }

  // ---- land polygon ----
  const groundMat = new THREE.MeshLambertMaterial({ color: 0x1c2430 });
  scene.add(flatRing(boundary, 0, groundMat));

  // ---- green areas ----
  for (const g of green) {
    const col = g.k === 'park' ? 0x0e1c14 : g.k === 'wood' ? 0x0b1710 : 0x10180f;
    const m = new THREE.MeshLambertMaterial({ color: col });
    scene.add(flatRing(g.p, 0.02, m));
  }

  // ---- internal water ----
  const waterMat = new THREE.MeshBasicMaterial({ color: 0x0c2a44 });
  const waterPolys = [];
  for (const w of water) {
    let wminx = 1e9, wmaxx = -1e9, wminz = 1e9, wmaxz = -1e9;
    for (const [x, z] of w.p) {
      if (x < wminx) wminx = x; if (x > wmaxx) wmaxx = x;
      if (z < wminz) wminz = z; if (z > wmaxz) wmaxz = z;
    }
    waterPolys.push({ p: w.p, bb: [wminx, wmaxx, wminz, wmaxz] });
    scene.add(flatRing(w.p, 0.04, waterMat));
  }

  // ---- roads (merged ribbons + markings) ----
  const rpos = [], rcol = [];
  const mpos = [], mcol = [];
  const bridgeSegs = [];
  const names = [''];
  const nameIdx = new Map();
  const lampPts = [];
  const treePts = [];

  function pushQuad(arrPos, arrCol, ax, az, bx, bz, cx, cz, dx, dz, y, c) {
    // quad a,b,c,d (a-b and c-d are cross edges) -> 2 tris
    arrPos.push(ax, y, az, bx, y, bz, cx, y, cz, ax, y, az, cx, y, cz, dx, y, dz);
    if (arrCol) for (let i = 0; i < 6; i++) arrCol.push(c[0], c[1], c[2]);
  }

  function ribbon(pts, w, y, arrPos, arrCol, c) {
    if (pts.length < 2) return;
    const hw = w / 2;
    let px = 0, pz = 0;
    let has = false;
    let lx = 0, lz = 0, rx = 0, rz = 0;
    for (let i = 0; i < pts.length; i++) {
      const [x, z] = pts[i];
      const a = pts[Math.max(0, i - 1)], bb = pts[Math.min(pts.length - 1, i + 1)];
      let dx = bb[0] - a[0], dz = bb[1] - a[1];
      const len = Math.hypot(dx, dz) || 1;
      dx /= len; dz /= len;
      const nx = -dz, nz = dx;
      const nlx = x + nx * hw, nlz = z + nz * hw;
      const nrx = x - nx * hw, nrz = z - nz * hw;
      if (i > 0) {
        pushQuad(arrPos, arrCol, lx, lz, rx, rz, nrx, nrz, nlx, nlz, y, c);
      }
      lx = nlx; lz = nlz; rx = nrx; rz = nrz;
    }
  }

  for (const r of roads) {
    const c = ROAD_COLORS[r.c] || ROAD_COLORS[4];
    const v = 0.9 + Math.random() * 0.2;
    const y = 0.05 + (5 - r.c) * 0.004;
    ribbon(r.p, r.w, y, rpos, rcol, [c[0] * v, c[1] * v, c[2] * v]);

    // name lookup
    if (r.n) {
      if (!nameIdx.has(r.n)) { nameIdx.set(r.n, names.length); names.push(r.n); }
    }

    // bridge segments for water collision
    if (r.b) {
      for (let i = 0; i < r.p.length - 1; i++) {
        bridgeSegs.push({ x1: r.p[i][0], z1: r.p[i][1], x2: r.p[i + 1][0], z2: r.p[i + 1][1], r: r.w / 2 + 1.2 });
      }
    }

    // markings
    if (r.c <= 3 && r.w >= 7.5 && r.p.length >= 2) {
      const isMajor = r.c <= 2;
      const dashLen = isMajor ? 5 : 3.2;
      const gapLen = isMajor ? 9 : 8;
      const mw = isMajor ? 0.34 : 0.24;
      const mc = isMajor ? [0.85, 0.66, 0.2] : [0.72, 0.72, 0.7];
      let carry = 0;
      for (let i = 0; i < r.p.length - 1; i++) {
        let ax = r.p[i][0], az = r.p[i][1];
        const bx = r.p[i + 1][0], bz = r.p[i + 1][1];
        let dx = bx - ax, dz = bz - az;
        const segLen = Math.hypot(dx, dz);
        if (segLen < 0.01) continue;
        const ux = dx / segLen, uz = dz / segLen;
        const nx = -uz, nz = ux;
        let t = carry;
        while (t < segLen) {
          const s0 = t, s1 = Math.min(t + dashLen, segLen);
          const x0 = ax + ux * s0, z0 = az + uz * s0, x1 = ax + ux * s1, z1 = az + uz * s1;
          pushQuad(mpos, mcol,
            x0 + nx * mw, z0 + nz * mw, x0 - nx * mw, z0 - nz * mw,
            x1 - nx * mw, z1 - nz * mw, x1 + nx * mw, z1 + nz * mw,
            0.085, mc);
          t += dashLen + gapLen;
        }
        carry = t - segLen;
      }
    }

    // street lamps along bigger roads (sparser on residential) and roadside trees
    if (r.c <= 4 && r.p.length >= 2) {
      let acc = 0, next = 15 + Math.random() * 15, side = 1;
      const lampGap = r.c <= 3 ? 34 : 58;
      const treeGap = r.c <= 3 ? 0 : 22;
      let nextTree = 8 + Math.random() * 10, treeSide = 1;
      for (let i = 0; i < r.p.length - 1; i++) {
        const ax = r.p[i][0], az = r.p[i][1];
        const bx = r.p[i + 1][0], bz = r.p[i + 1][1];
        const dx = bx - ax, dz = bz - az;
        const L = Math.hypot(dx, dz);
        if (L < 0.01) continue;
        const ux = dx / L, uz = dz / L, nx = -uz, nz = ux;
        while (next <= acc + L) {
          const s = next - acc;
          const x = ax + ux * s + nx * (r.w / 2 + 1.4) * side;
          const z = az + uz * s + nz * (r.w / 2 + 1.4) * side;
          lampPts.push(x, z);
          side = -side;
          next += lampGap + Math.random() * 10;
        }
        if (treeGap > 0) {
          while (nextTree <= acc + L) {
            const s = nextTree - acc;
            const off = r.w / 2 + 4 + Math.random() * 7;
            const x = ax + ux * s + nx * off * treeSide;
            const z = az + uz * s + nz * off * treeSide;
            treePts.push([x, z, 0.75 + Math.random() * 0.6]);
            treeSide = -treeSide;
            nextTree += treeGap + Math.random() * 14;
          }
        }
        acc += L;
      }
    }
  }

  const roadGeo = geomFromArrays(rpos, rcol);
  const roadMat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  scene.add(new THREE.Mesh(roadGeo, roadMat));

  const markGeo = geomFromArrays(mpos, mcol);
  const markMat = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide });
  scene.add(new THREE.Mesh(markGeo, markMat));

  // ---- buildings: walls (window texture) + roofs ----
  {
    const wallPos = [], wallUv = [], wallCol = [];
    const roofPos = [], roofCol = [];
    const bcol = [
      [1, 1, 1], [0.92, 0.95, 1.05], [1.05, 0.98, 0.9], [0.88, 0.9, 0.94], [0.98, 0.94, 1.02],
    ];
    for (const bd of buildings) {
      const p = bd.p;
      const h = bd.h;
      const tint = bcol[Math.floor(Math.random() * bcol.length)];
      let u = 0;
      for (let i = 0; i < p.length; i++) {
        const [x1, z1] = p[i], [x2, z2] = p[(i + 1) % p.length];
        const seg = Math.hypot(x2 - x1, z2 - z1);
        if (seg < 0.05) continue;
        const u0 = u / 12, u1 = (u + seg) / 12;
        const v0 = 0, v1 = h / 12;
        wallPos.push(x1, 0, z1, x2, 0, z2, x2, h, z2, x1, 0, z1, x2, h, z2, x1, h, z1);
        wallUv.push(u0, v0, u1, v0, u1, v1, u0, v0, u1, v1, u0, v1);
        for (let k = 0; k < 6; k++) wallCol.push(tint[0], tint[1], tint[2]);
        u += seg;
      }
      // roof: triangulate
      try {
        const contour = p.map(([x, z]) => new THREE.Vector2(x, z));
        const tris = THREE.ShapeUtils.triangulateShape(contour, []);
        const rc = 0.13 + Math.random() * 0.05;
        for (const t of tris) {
          roofPos.push(p[t[0]][0], h, p[t[0]][1], p[t[1]][0], h, p[t[1]][1], p[t[2]][0], h, p[t[2]][1]);
          for (let k = 0; k < 3; k++) roofCol.push(rc, rc * 1.05, rc * 1.15);
        }
      } catch (e) { /* skip bad roof */ }
    }
    const wallGeo = new THREE.BufferGeometry();
    wallGeo.setAttribute('position', new THREE.Float32BufferAttribute(wallPos, 3));
    wallGeo.setAttribute('uv', new THREE.Float32BufferAttribute(wallUv, 2));
    wallGeo.setAttribute('color', new THREE.Float32BufferAttribute(wallCol, 3));
    const winTex = makeWindowTexture();
    const wallMat = new THREE.MeshBasicMaterial({ map: winTex, vertexColors: true, side: THREE.DoubleSide });
    scene.add(new THREE.Mesh(wallGeo, wallMat));

    const roofGeo = new THREE.BufferGeometry();
    roofGeo.setAttribute('position', new THREE.Float32BufferAttribute(roofPos, 3));
    roofGeo.setAttribute('color', new THREE.Float32BufferAttribute(roofCol, 3));
    const roofMat = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide });
    scene.add(new THREE.Mesh(roofGeo, roofMat));
    // keep ref so time-of-day can dim/brighten building texture
    var buildingWallMat = wallMat;
  }

  // ---- street light glow points ----
  let lampPoints = null;
  {
    const n = lampPts.length / 2;
    const pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      pos[i * 3] = lampPts[i * 2];
      pos[i * 3 + 1] = 6.8;
      pos[i * 3 + 2] = lampPts[i * 2 + 1];
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({
      size: 9, map: glowTexture(), transparent: true, opacity: 0.7,
      blending: THREE.AdditiveBlending, depthWrite: false, color: 0xffcf8f, sizeAttenuation: true,
    });
    lampPoints = new THREE.Points(geo, mat);
    lampPoints.frustumCulled = false;
    scene.add(lampPoints);
  }

  // ---- roadside trees (instanced) ----
  {
    const parts = [];
    const cone = new THREE.ConeGeometry(1.7, 4.6, 6);
    cone.translate(0, 4.4, 0);
    const trunk = new THREE.CylinderGeometry(0.18, 0.24, 2.4, 5);
    trunk.translate(0, 1.2, 0);
    const g1 = cone.toNonIndexed(), g2 = trunk.toNonIndexed();
    const arr1 = g1.getAttribute('position').array, arr2 = g2.getAttribute('position').array;
    const merged = new Float32Array(arr1.length + arr2.length);
    merged.set(arr1, 0); merged.set(arr2, arr1.length);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(merged, 3));
    geo.computeVertexNormals();
    const mat = new THREE.MeshLambertMaterial({ color: 0x14301c });
    const inst = new THREE.InstancedMesh(geo, mat, treePts.length);
    const m4 = new THREE.Matrix4();
    for (let i = 0; i < treePts.length; i++) {
      const [x, z, sc] = treePts[i];
      m4.makeScale(sc, sc, sc);
      m4.setPosition(x, 0, z);
      inst.setMatrixAt(i, m4);
    }
    inst.instanceMatrix.needsUpdate = true;
    inst.frustumCulled = false;
    scene.add(inst);
  }

  // ---- landmark signs ----
  const signColors = {
    town_pizza: '#ff4fa8', shaws_riverside: '#ffd24a', millers: '#ff8a3d',
    chelos_ep: '#4dff9a', ep_lanes: '#5fc8ff', chelos_rumford: '#4dff9a',
    dunkin_trail: '#ff7a2f', wtrail_north: '#b78bff', county_trail: '#b78bff',
    federal_massasoit: '#b78bff', washington_bridge: '#ff4040', henderson_bridge: '#ff4040',
    massasoit_nb: '#b78bff', pawtucket_willett: '#b78bff', pawtucket_newport: '#b78bff',
  };
  const signSprites = [];
  for (const lm of meta.landmarks) {
    const short = lm.n.replace(/ \(.*\)/, '').toUpperCase();
    const col = signColors[lm.id] || '#ff4fa8';
    const tex = makeSignTexture(short, col);
    const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, fog: true });
    const sp = new THREE.Sprite(mat);
    const sw = Math.max(12, short.length * 2.1);
    sp.scale.set(sw, sw / 4, 1);
    sp.position.set(lm.x, 10.5, lm.z);
    sp.renderOrder = 5;
    scene.add(sp);
    signSprites.push(sp);
  }

  // ---- collision grids ----
  // buildings spatial hash
  const cell = 36;
  const bgrid = new Map();
  const bpolys = [];
  for (const bd of buildings) {
    let wminx = 1e9, wmaxx = -1e9, wminz = 1e9, wmaxz = -1e9;
    for (const [x, z] of bd.p) {
      if (x < wminx) wminx = x; if (x > wmaxx) wmaxx = x;
      if (z < wminz) wminz = z; if (z > wmaxz) wmaxz = z;
    }
    const idx = bpolys.length;
    bpolys.push({ p: bd.p, bb: [wminx, wmaxx, wminz, wmaxz] });
    const cx0 = Math.floor(wminx / cell), cx1 = Math.floor(wmaxx / cell);
    const cz0 = Math.floor(wminz / cell), cz1 = Math.floor(wmaxz / cell);
    for (let cx = cx0; cx <= cx1; cx++) for (let cz = cz0; cz <= cz1; cz++) {
      const k = cx * 100000 + cz;
      let arr = bgrid.get(k);
      if (!arr) { arr = []; bgrid.set(k, arr); }
      arr.push(idx);
    }
  }

  function hitsBuilding(x, z) {
    const cx = Math.floor(x / cell), cz = Math.floor(z / cell);
    const arr = bgrid.get(cx * 100000 + cz);
    if (!arr) return false;
    for (const i of arr) {
      const bb = bpolys[i].bb;
      if (x < bb[0] || x > bb[1] || z < bb[2] || z > bb[3]) continue;
      if (pointInRing(x, z, bpolys[i].p)) return true;
    }
    return false;
  }

  function inWater(x, z) {
    for (const w of waterPolys) {
      if (x < w.bb[0] || x > w.bb[1] || z < w.bb[2] || z > w.bb[3]) continue;
      if (pointInRing(x, z, w.p)) return true;
    }
    return false;
  }

  function nearBridge(x, z) {
    for (const s of bridgeSegs) {
      const dx = s.x2 - s.x1, dz = s.z2 - s.z1;
      const l2 = dx * dx + dz * dz || 1;
      let t = ((x - s.x1) * dx + (z - s.z1) * dz) / l2;
      t = Math.max(0, Math.min(1, t));
      const px = s.x1 + dx * t, pz = s.z1 + dz * t;
      if (Math.hypot(x - px, z - pz) < s.r) return true;
    }
    return false;
  }

  // ---- road mask + road name grid ----
  const GRID = 8;
  const gw = Math.ceil((maxx - minx) / GRID), gh = Math.ceil((maxz - minz) / GRID);
  const roadMask = new Uint8Array(gw * gh);
  const nameGrid = new Int16Array(gw * gh);
  const nameW = new Float32Array(gw * gh);

  function stampRoad(x, z, rad, idx, w) {
    const cx0 = Math.floor((x - rad - minx) / GRID), cx1 = Math.floor((x + rad - minx) / GRID);
    const cz0 = Math.floor((z - rad - minz) / GRID), cz1 = Math.floor((z + rad - minz) / GRID);
    const r2 = rad * rad;
    for (let cx = Math.max(0, cx0); cx <= Math.min(gw - 1, cx1); cx++) {
      for (let cz = Math.max(0, cz0); cz <= Math.min(gh - 1, cz1); cz++) {
        const px = minx + (cx + 0.5) * GRID, pz = minz + (cz + 0.5) * GRID;
        if ((px - x) * (px - x) + (pz - z) * (pz - z) > r2) continue;
        const i = cz * gw + cx;
        roadMask[i] = 1;
        if (idx > 0 && w > nameW[i]) { nameGrid[i] = idx; nameW[i] = w; }
      }
    }
  }

  for (const r of roads) {
    const idx = r.n ? (nameIdx.get(r.n) || 0) : 0;
    const rad = r.w / 2 + 1.5;
    const step = 2.2;
    for (let i = 0; i < r.p.length - 1; i++) {
      const ax = r.p[i][0], az = r.p[i][1];
      const bx = r.p[i + 1][0], bz = r.p[i + 1][1];
      const L = Math.hypot(bx - ax, bz - az);
      const n = Math.max(1, Math.ceil(L / step));
      for (let s = 0; s <= n; s++) {
        const t = s / n;
        stampRoad(ax + (bx - ax) * t, az + (bz - az) * t, rad, idx, r.w);
      }
    }
  }

  function onRoad(x, z) {
    const cx = Math.floor((x - minx) / GRID), cz = Math.floor((z - minz) / GRID);
    if (cx < 0 || cz < 0 || cx >= gw || cz >= gh) return false;
    return roadMask[cz * gw + cx] === 1;
  }

  function roadNameAt(x, z) {
    const cx = Math.floor((x - minx) / GRID), cz = Math.floor((z - minz) / GRID);
    if (cx < 0 || cz < 0 || cx >= gw || cz >= gh) return '';
    const idx = nameGrid[cz * gw + cx];
    return idx > 0 ? names[idx] : '';
  }

  // ---- spawn on nearest road-ish point: use meta.spawn ----
  function insideBoundary(x, z) { return pointInRing(x, z, boundary); }

  // check if a position is allowed for the car
  function blocked(x, z) {
    if (!insideBoundary(x, z)) return true;
    if (hitsBuilding(x, z)) return true;
    if (inWater(x, z) && !nearBridge(x, z)) return true;
    return false;
  }

  return {
    minx, maxx, minz, maxz, GRID, gw, gh, roadMask, names,
    blocked, onRoad, roadNameAt, insideBoundary, inWater, nearBridge, hitsBuilding,
    waterPolys, boundary, landmarkSprites: signSprites,
    lampPoints, buildingWallMat,
  };
}
