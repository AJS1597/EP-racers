// Procedural engine + tire audio with WebAudio. No external assets.
export class AudioFX {
  constructor() {
    this.ctx = null;
    this.on = true;
    this.started = false;
  }

  start() {
    if (this.started) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
      const ctx = new AC();
      this.ctx = ctx;
      this.master = ctx.createGain();
      this.master.gain.value = 0.0;
      this.master.connect(ctx.destination);

      // engine: two detuned saws + sub square through lowpass
      this.engGain = ctx.createGain();
      this.engGain.gain.value = 0.0;
      this.engFilter = ctx.createBiquadFilter();
      this.engFilter.type = 'lowpass';
      this.engFilter.frequency.value = 600;
      this.engFilter.Q.value = 2.5;
      this.engGain.connect(this.engFilter);
      this.engFilter.connect(this.master);

      this.osc1 = ctx.createOscillator(); this.osc1.type = 'sawtooth'; this.osc1.frequency.value = 55;
      this.osc2 = ctx.createOscillator(); this.osc2.type = 'square'; this.osc2.frequency.value = 28;
      const g1 = ctx.createGain(); g1.gain.value = 0.55;
      const g2 = ctx.createGain(); g2.gain.value = 0.35;
      this.osc1.connect(g1); g1.connect(this.engGain);
      this.osc2.connect(g2); g2.connect(this.engGain);
      this.osc1.start(); this.osc2.start();

      // tire noise
      const len = ctx.sampleRate * 2;
      const buf = ctx.createBuffer(1, len, ctx.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      this.noise = ctx.createBufferSource();
      this.noise.buffer = buf; this.noise.loop = true;
      this.tireFilter = ctx.createBiquadFilter();
      this.tireFilter.type = 'bandpass'; this.tireFilter.frequency.value = 1400; this.tireFilter.Q.value = 1.4;
      this.tireGain = ctx.createGain(); this.tireGain.gain.value = 0;
      this.noise.connect(this.tireFilter); this.tireFilter.connect(this.tireGain); this.tireGain.connect(this.master);
      this.noise.start();

      this.started = true;
      this.master.gain.linearRampToValueAtTime(this.on ? 0.35 : 0, ctx.currentTime + 0.4);
    } catch (e) { this.ctx = null; }
  }

  setMuted(m) {
    this.on = !m;
    if (this.ctx) this.master.gain.linearRampToValueAtTime(this.on ? 0.35 : 0, this.ctx.currentTime + 0.1);
  }

  update(speed, throttle, drift, boosting) {
    if (!this.ctx || !this.on) return;
    const t = this.ctx.currentTime;
    const sn = Math.min(1, speed / 60);
    const rpm = 0.15 + sn * 0.85 + (throttle ? 0.08 : 0) + (boosting ? 0.12 : 0);
    const f = 42 + rpm * 150 + Math.sin(t * 9) * 1.5;
    this.osc1.frequency.setTargetAtTime(f, t, 0.05);
    this.osc2.frequency.setTargetAtTime(f * 0.5, t, 0.05);
    this.engFilter.frequency.setTargetAtTime(340 + rpm * 2100 + (throttle ? 380 : 0), t, 0.06);
    this.engGain.gain.setTargetAtTime(0.1 + (throttle ? 0.16 : 0.03) + sn * 0.12, t, 0.08);
    const squeal = Math.min(1, drift * 0.5);
    this.tireGain.gain.setTargetAtTime(squeal * 0.22, t, 0.06);
    this.tireFilter.frequency.setTargetAtTime(1100 + squeal * 900, t, 0.08);
  }

  silence() {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    this.engGain.gain.setTargetAtTime(0, t, 0.08);
    this.tireGain.gain.setTargetAtTime(0, t, 0.08);
  }
}
