import * as THREE from '../vendor/three/three.module.min.js';
import { loadAll, buildWorld } from './world.js';
import { buildCarMesh, PlayerCar, CAR_SPECS } from './car.js';
import { Traffic } from './traffic.js';
import { Minimap } from './minimap.js';
import { AudioFX } from './audio.js';

const $ = (id) => document.getElementById(id);

const TOD = [
  { name: 'NIGHT', bg: 0x060b16, fog: 0x0a1220, fogD: 0.00135, hemiS: 0x5b74a8, hemiG: 0x1a202c, hemiI: 1.2, dirC: 0x9fb4e6, dirI: 0.5, lamp: 0.7, wall: 1.0 },
  { name: 'DUSK', bg: 0x1a1230, fog: 0x241a3a, fogD: 0.00145, hemiS: 0xff8f6b, hemiG: 0x1a1424, hemiI: 1.05, dirC: 0xff9a5c, dirI: 0.75, lamp: 0.55, wall: 1.0 },
  { name: 'DAY', bg: 0x86a8d6, fog: 0xa8c0dd, fogD: 0.00095, hemiS: 0xdff0ff, hemiG: 0x3a4034, hemiI: 1.6, dirC: 0xfff2d8, dirI: 1.7, lamp: 0.0, wall: 1.15 },
];

function showError(msg) {
  $('err').classList.remove('hidden');
  $('err-text').textContent = msg;
}

async function boot() {
  const canvas = $('c');
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  } catch (e) {
    showError('WebGL is not available in this browser.\n' + e);
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.3, 5000);
  camera.position.set(0, 20, 30);

  let data;
  try {
    data = await loadAll((p) => { $('load-fill').style.width = Math.round(p * 100) + '%'; });
  } catch (e) {
    showError('Failed to load game data.\n' + e);
    return;
  }
  $('load-text').textContent = 'BUILDING AREA 1…';
  await new Promise(r => setTimeout(r, 30));

  const world = buildWorld(scene, data);
  const meta = data.meta;

  // lights
  const hemi = new THREE.HemisphereLight(0x5b74a8, 0x1a202c, 1.2);
  scene.add(hemi);
  const dir = new THREE.DirectionalLight(0x9fb4e6, 0.5);
  dir.position.set(300, 600, 200);
  scene.add(dir);
  scene.fog = new THREE.FogExp2(0x0a1220, 0.00135);
  scene.background = new THREE.Color(0x060b16);

  // traffic
  const traffic = new Traffic(scene, data.traffic, 70);
  const minimap = new Minimap($('minimap'), world, meta, data);
  const audio = new AudioFX();

  // car selection menu
  const menuEl = $('cars');
  let selected = 0;
  function renderCars() {
    menuEl.innerHTML = '';
    CAR_SPECS.forEach((s, i) => {
      const d = document.createElement('div');
      d.className = 'car-card' + (i === selected ? ' sel' : '');
      const col = '#' + s.color.toString(16).padStart(6, '0');
      const sp = Math.round(s.maxSpeed / 64 * 100), ac = Math.round(s.accel / 16.5 * 100), gr = Math.round(s.grip / 6 * 100);
      d.innerHTML = `<div class="car-swatch" style="background:${col};box-shadow:0 0 12px ${col}"></div>
        <b>${s.name}</b><small>${s.tag}</small>
        <div class="car-stats"><span><i style="width:${sp}%"></i></span><span><i style="width:${ac}%"></i></span><span><i style="width:${Math.min(100, gr)}%"></i></span></div>`;
      d.addEventListener('click', () => { selected = i; renderCars(); });
      menuEl.appendChild(d);
    });
  }
  renderCars();

  // player
  let car = null; // {spec, model, state}
  let cameraMode = 0; // 0 chase, 1 far, 2 hood
  let tod = 0;
  let paused = false;
  let running = false;
  let camPos = new THREE.Vector3();
  let camLook = new THREE.Vector3();
  let timeAcc = 0;

  function spawnPlayer(specIdx) {
    if (car) { scene.remove(car.model.group); }
    const spec = CAR_SPECS[specIdx];
    const sp = meta.spawn;
    const state = new PlayerCar(spec, sp.x, sp.z, sp.dx, sp.dz);
    const model = buildCarMesh(spec);
    scene.add(model.group);
    car = { spec, model, state };
    camPos.set(sp.x, 6, sp.z);
    camLook.set(sp.x, 1, sp.z);
    $('car-name').textContent = spec.name;
    $('tod-name').textContent = TOD[tod].name;
  }

  function applyTOD(i) {
    tod = i;
    const t = TOD[i];
    scene.background = new THREE.Color(t.bg);
    scene.fog.color = new THREE.Color(t.fog);
    scene.fog.density = t.fogD;
    hemi.color = new THREE.Color(t.hemiS);
    hemi.groundColor = new THREE.Color(t.hemiG);
    hemi.intensity = t.hemiI;
    dir.color = new THREE.Color(t.dirC);
    dir.intensity = t.dirI;
    if (world.lampPoints) {
      world.lampPoints.material.opacity = t.lamp;
      world.lampPoints.visible = t.lamp > 0.02;
    }
    if (world.buildingWallMat) world.buildingWallMat.color.setScalar(t.wall);
    for (const s of world.landmarkSprites) s.material.opacity = i === 2 ? 0.9 : 1;
    $('tod-name').textContent = t.name;
  }
  applyTOD(0);

  // input
  const input = { gas: false, brake: false, left: false, right: false, hand: false, nitro: false };
  const keyMap = {
    KeyW: 'gas', ArrowUp: 'gas',
    KeyS: 'brake', ArrowDown: 'brake',
    KeyA: 'left', ArrowLeft: 'left',
    KeyD: 'right', ArrowRight: 'right',
    Space: 'hand',
    ShiftLeft: 'nitro', ShiftRight: 'nitro',
  };
  window.addEventListener('keydown', (e) => {
    if (keyMap[e.code] !== undefined) {
      input[keyMap[e.code]] = true;
      if (e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault();
      return;
    }
    if (e.code === 'KeyC' && running) { cameraMode = (cameraMode + 1) % 3; }
    if (e.code === 'KeyT' && running) { applyTOD((tod + 1) % TOD.length); }
    if (e.code === 'KeyR' && running) resetCar();
    if (e.code === 'KeyM') { audio.setMuted(audio.on); }
    if ((e.code === 'Escape' || e.code === 'KeyP') && running) togglePause();
  });
  window.addEventListener('keyup', (e) => {
    if (keyMap[e.code] !== undefined) input[keyMap[e.code]] = false;
  });
  window.addEventListener('blur', () => { for (const k in input) input[k] = false; });

  // touch buttons
  document.querySelectorAll('#touch button').forEach((b) => {
    const k = b.dataset.key;
    const set = (v) => (e) => { e.preventDefault(); if (k in input) input[k] = v; };
    b.addEventListener('pointerdown', set(true));
    b.addEventListener('pointerup', set(false));
    b.addEventListener('pointercancel', set(false));
    b.addEventListener('pointerleave', set(false));
  });

  function resetCar() {
    if (!car) return;
    const sp = meta.spawn;
    car.state.place(sp.x, sp.z, Math.atan2(sp.dx, sp.dz));
  }

  function togglePause() {
    paused = !paused;
    $('pause').classList.toggle('hidden', !paused);
    if (paused) { audio.silence(); for (const k in input) input[k] = false; }
  }

  function startGame() {
    audio.start();
    spawnPlayer(selected);
    $('menu').classList.add('hidden');
    $('hud').classList.remove('hidden');
    paused = false;
    $('pause').classList.add('hidden');
    running = true;
  }

  $('start-btn').addEventListener('click', startGame);
  $('resume-btn').addEventListener('click', () => { if (paused) togglePause(); });
  $('quit-btn').addEventListener('click', () => {
    paused = false; running = false; $('pause').classList.add('hidden');
    $('hud').classList.add('hidden'); $('menu').classList.remove('hidden');
    audio.silence();
  });

  window.addEventListener('resize', () => {
    renderer.setSize(window.innerWidth, window.innerHeight);
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
  });

  // expose for debugging
  window.__ep = { get state() { return car && car.state; }, world, scene, camera, renderer, traffic };

  // ready
  $('loading').classList.add('hidden');
  $('menu').classList.remove('hidden');

  let last = performance.now();
  let hudAcc = 0;

  function frame(now) {
    requestAnimationFrame(frame);
    let dt = (now - last) / 1000;
    last = now;
    if (dt > 0.05) dt = 0.05;
    if (!running || paused || !car) {
      // idle camera slow orbit in menu on the map center-ish
      if (!running) {
        const t = now * 0.00005;
        camera.position.set(Math.cos(t) * 60, 40, Math.sin(t) * 60);
        camera.lookAt(0, 0, 0);
      }
      renderer.render(scene, camera);
      return;
    }
    const st = car.state;
    const p0 = { x: st.x, z: st.z };
    st.update(dt, input, world);
    traffic.collide(st);
    // safety: if somehow stuck in blocked spot, reset
    if (world.blocked(st.x, st.z)) {
      if (!world.blocked(p0.x, p0.z)) { st.x = p0.x; st.z = p0.z; st.vx = 0; st.vz = 0; }
      else resetCar();
    }
    traffic.update(dt, st.x, st.z);

    // apply to mesh
    const g = car.model.group;
    g.position.set(st.x, 0, st.z);
    g.rotation.y = st.yaw;
    const roll = -st.vl * 0.012;
    g.rotation.z = THREE.MathUtils.clamp(roll, -0.08, 0.08);
    car.model.spot.intensity = TOD[tod].name === 'DAY' ? 0 : 180;

    // camera
    const sinY = Math.sin(st.yaw), cosY = Math.cos(st.yaw);
    let targetPos, targetLook;
    g.visible = cameraMode !== 2;
    if (cameraMode === 2) {
      targetPos = new THREE.Vector3(st.x + sinY * 0.4, 1.5, st.z + cosY * 0.4);
      targetLook = new THREE.Vector3(st.x + sinY * 20, 1.15, st.z + cosY * 20);
      camPos.copy(targetPos);
      camLook.lerp(targetLook, 0.5);
    } else {
      const back = cameraMode === 0 ? 7.2 : 11.5;
      const h = cameraMode === 0 ? 3.0 : 4.8;
      const speedPull = Math.min(1.6, st.speed / 40);
      targetPos = new THREE.Vector3(st.x - sinY * (back + speedPull), h, st.z - cosY * (back + speedPull));
      targetLook = new THREE.Vector3(st.x + sinY * 5, 1.1, st.z + cosY * 5);
      camPos.lerp(targetPos, 1 - Math.exp(-5.5 * dt));
      camLook.lerp(targetLook, 1 - Math.exp(-8 * dt));
      // keep camera above ground
      if (camPos.y < 1.0) camPos.y = 1.0;
    }
    camera.position.copy(camPos);
    camera.lookAt(camLook);
    const fovT = 62 + Math.min(14, st.speed * 0.22) + (input.nitro && st.nitro > 0 && input.gas ? 5 : 0);
    camera.fov += (fovT - camera.fov) * Math.min(1, dt * 4);
    camera.updateProjectionMatrix();

    // audio
    audio.update(st.speed, input.gas, Math.abs(st.vl), input.nitro && st.nitro > 0 && input.gas);

    // HUD
    hudAcc += dt;
    if (hudAcc > 0.08) {
      hudAcc = 0;
      const mph = Math.round(st.speed * 2.23694);
      $('speed').textContent = mph;
      let gear = 'N';
      if (st.vf < -0.8) gear = 'R';
      else if (mph > 1 || input.gas) {
        const th = [0, 18, 34, 52, 72, 95, 999];
        gear = '1';
        for (let i = 0; i < th.length - 1; i++) if (mph >= th[i]) gear = String(i + 1);
      }
      $('gear').textContent = gear;
      $('nitro-fill').style.width = Math.round(st.nitro * 100) + '%';
      $('drift').textContent = st.driftScore > 20 ? ('DRIFT ' + Math.round(st.driftScore)) : '';
      const nm = world.roadNameAt(st.x, st.z);
      $('road-name').textContent = nm ? nm.toUpperCase() : 'EAST PROVIDENCE';
      minimap.draw(st.x, st.z, st.yaw, 0.42);
    }

    renderer.render(scene, camera);
  }
  requestAnimationFrame(frame);
}

boot().catch((e) => {
  console.error(e);
  showError(String(e && e.stack || e));
});
