#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const planPath = process.argv[2] || 'src/data/plans/abanjir.json';
const outPath = process.argv[3] || 'src/data/baduyScenes.json';
const plan = JSON.parse(fs.readFileSync(planPath, 'utf-8'));

const pairs = plan.scene_pairs || [];
const overlays = plan.overlays || [];
const fullScenes = plan.scenes || [];
const isFull = fullScenes.length > 0;

// Whitelist validasi illustration & motionGraphic (Step 139)
const ILLUS_WHITELIST = new Set([
  'banjir', 'rumah-adat', 'lereng', 'batu-umpak', 'kolong',
  'atap-rumbia', 'jalan-setapak', 'sandal', 'keranjang',
  'air-sungai', 'hutan-bambu', 'tenun',
]);
const MG_TYPES = new Set(['counter', 'barCompare', 'statBig', 'progress', 'quote']);

const IMG = new Set(['.jpg', '.jpeg', '.png', '.webp', '.gif']);
const VID = new Set(['.mp4', '.mov', '.webm', '.mkv', '.m4v']);
const slug = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');

const sources = isFull
  ? fullScenes.map((sc, i) => {
      const p = pairs.find(x => x.no === i + 1) || pairs[i] || {};
      return {
        narasi: sc.narasi,
        keyword: sc.keyword_cari || '',
        skor: sc.skor_penting ?? 2,
        inlineOv: sc.overlay || null,
        klip: p.klip || '',
        sfx: p.sfx || 'none',
        t0: p.t0, t1: p.t1,
        motionGraphic: sc.motionGraphic || sc.motion_graphic || p.motionGraphic || p.motion_graphic || null,
        illustration: sc.illustration || p.illustration || null,
      };
    })
  : pairs.map(p => ({
      narasi: p.kalimat,
      keyword: '',
      skor: 2,
      inlineOv: null,
      klip: p.klip || '',
      sfx: p.sfx || 'none',
      t0: p.t0, t1: p.t1,
      motionGraphic: p.motionGraphic || p.motion_graphic || null,
      illustration: p.illustration || null,
    }));

const ovByScene = {};
for (const ov of overlays) {
  if (ov.t0 == null) continue;
  // Nearest-start matching: scene yang t0 paling dekat dengan ov.t0,
  // dengan range sempit ±0.1s supaya tidak salah tempel ke scene sebelumnya.
  let bestIdx = -1;
  let bestDist = Infinity;
  for (let i = 0; i < sources.length; i++) {
    const s = sources[i];
    if (s.t0 == null || s.t1 == null) continue;
    if (ov.t0 >= s.t0 - 0.1 && ov.t0 <= s.t1 + 0.1) {
      const dist = Math.abs(ov.t0 - s.t0);
      if (dist < bestDist) { bestDist = dist; bestIdx = i; }
    }
  }
  if (bestIdx >= 0 && !(bestIdx in ovByScene)) ovByScene[bestIdx] = ov;
}

const mapOverlay = (ov) => {
  if (!ov) return undefined;
  const t = ov.type;
  const lines = Array.isArray(ov.lines) ? ov.lines.map(String) : null;
  if (t === 'roto_typo' || t === 'kinetic_typo') {
    return { type: 'chapter', kicker: ov.kicker || ov.location_tag || undefined, lines: lines || [ov.kicker || ''], text: lines ? lines.join(' ') : (ov.kicker || '') };
  }
  if (t === 'floating_card') {
    return { type: 'callout', badge: ov.badge, value: ov.value, label: ov.label, text: [ov.badge, ov.value, ov.label].filter(Boolean).join(' — ') };
  }
  if (t === 'marker_quote') {
    return { type: 'stamp', badge: ov.badge, text: `${ov.badge ? ov.badge + ': ' : ''}${ov.text || ''}` };
  }
  return { type: 'footnote', text: ov.text || (lines ? lines.join(' ') : '') };
};

const mapSfx = (p) => {
  if (p === 'thud') return 'thud';
  if (p === 'whoosh_heavy' || p === 'whoosh_fast') return 'whoosh';
  if (p === 'none') return 'none';
  return 'tick';
};

const autoHead = (nar) => {
  const words = String(nar || '').replace(/[.?!]+$/, '').split(/\s+/).filter(Boolean);
  if (words.length <= 3) return { h: words.join(' ').toUpperCase(), a: '' };
  const h = words.slice(0, 3).join(' ').toUpperCase();
  const a = words.slice(3, 5).join(' ').replace(/[,.]+$/, '').toUpperCase();
  return { h, a };
};

const out = sources.map((s, i) => {
  const id = `b${String(i + 1).padStart(2, '0')}`;
  const rawOv = ovByScene[i] || s.inlineOv || null;
  const ovMapped = mapOverlay(rawOv);

  let headline = '', accent = '';
  if (i === 0 && Array.isArray(plan.hook_lines) && plan.hook_lines.length) {
    headline = String(plan.hook_lines[0]).toUpperCase();
    accent = String(plan.hook_lines[1] || '').toUpperCase();
  } else if (rawOv) {
    if (rawOv.type === 'roto_typo' || rawOv.type === 'kinetic_typo') {
      const lines = rawOv.lines || [];
      headline = String(lines[0] || rawOv.kicker || '').toUpperCase();
      accent = String(lines[1] || '').toUpperCase();
    } else if (rawOv.type === 'floating_card') {
      headline = String(rawOv.badge || '').toUpperCase();
      accent = String(rawOv.value || rawOv.label || '').toUpperCase();
    } else if (rawOv.type === 'marker_quote') {
      headline = String(rawOv.badge || '').toUpperCase();
      accent = String(rawOv.text || '').split(/[,.]/)[0].trim().split(/\s+/).slice(0, 3).join(' ').toUpperCase();
    } else {
      const auto = autoHead(s.narasi); headline = auto.h; accent = auto.a;
    }
  } else {
    const auto = autoHead(s.narasi); headline = auto.h; accent = auto.a;
  }

  if (i === sources.length - 1 && /keranjang/i.test(s.narasi)) {
    headline = 'SIAPKAN DI';
    accent = 'KERANJANG KIRI BAWAH';
  }

  const ext = path.extname(s.klip || '').toLowerCase();
  const isImage = IMG.has(ext);
  const isVideo = VID.has(ext);

  let caption;
  if (rawOv) {
    if (rawOv.type === 'roto_typo') caption = (rawOv.location_tag || '').toUpperCase();
    else if (rawOv.type === 'kinetic_typo') caption = (rawOv.kicker || '').toUpperCase();
    else if (rawOv.type === 'floating_card' || rawOv.type === 'marker_quote') caption = (rawOv.badge || '').toUpperCase();
  }
  if (!caption && s.keyword) caption = s.keyword.toUpperCase();

  let extra = rawOv ? 45 : 0;
  if (isFull) extra = (s.skor >= 4) ? 45 : 0;
  if (i === sources.length - 1) extra = 60;

  // motionGraphic: pakai dari plan + validasi tipe (fallback quote)
  let motionGraphic = s.motionGraphic || null;
  if (motionGraphic && !MG_TYPES.has(motionGraphic.type)) {
    console.warn(`  ⚠ ${id}: motionGraphic type '${motionGraphic.type}' tidak dikenal → fallback quote`);
    motionGraphic = null;
  }
  if (!motionGraphic) {
    motionGraphic = { type: 'quote', text: (headline + (accent ? ' · ' + accent : '')).trim() };
  }

  // illustration: pakai dari plan + validasi whitelist
  let illustration = s.illustration || undefined;
  if (illustration && !ILLUS_WHITELIST.has(illustration)) {
    console.warn(`  ⚠ ${id}: illustration '${illustration}' tidak ada di library → skip`);
    illustration = undefined;
  }

  return {
    id, headline, accent,
    narration: s.narasi,
    sfx: mapSfx(s.sfx),
    illustration,
    overlay: ovMapped,
    motionGraphic,
    footage: s.klip || undefined,
    footageIsImage: isImage ? true : (isVideo ? false : undefined),
    footageCaption: caption || undefined,
    footageStartFrom: 0,
    footageDelayFrames: 0,
    sceneExtraFrames: extra,
  };
});

fs.writeFileSync(outPath, JSON.stringify(out, null, 2) + '\n');
console.log(`OK -> ${outPath} (${out.length} scenes)`);
console.log('');
const pad = (s, n) => String(s ?? '').slice(0, n).padEnd(n);
console.log(pad('id', 4) + ' | ' + pad('headline', 26) + ' | ' + pad('accent', 22) + ' | ' + pad('clip', 34) + ' | ' + pad('img', 5) + ' | ' + pad('sfx', 7) + ' | ' + pad('overlay', 9) + ' | ' + pad('extra', 5));
for (const s of out) {
  console.log(
    pad(s.id, 4) + ' | ' + pad(s.headline, 26) + ' | ' + pad(s.accent, 22) + ' | ' + pad(s.footage || '-', 34) + ' | ' + pad(s.footageIsImage ?? '-', 5) + ' | ' + pad(s.sfx, 7) + ' | ' + pad(s.overlay?.type || '-', 9) + ' | ' + pad(s.sceneExtraFrames, 5)
  );
}

const durFile = 'src/data/baduyDurations.json';
if (fs.existsSync(durFile)) {
  const d = JSON.parse(fs.readFileSync(durFile, 'utf-8'));
  const missing = out.map(x => x.id).filter(k => !(k in d));
  if (missing.length) {
    console.log('');
    console.log(`⚠ baduyDurations.json kurang: ${missing.join(', ')}`);
    console.log(`  → jalankan: node generate-tts.mjs  (generate TTS Abanjir + auto-measure)`);
  }
}
