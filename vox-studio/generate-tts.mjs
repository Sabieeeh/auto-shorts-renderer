import { GoogleGenAI } from '@google/genai';
import fs from 'node:fs';
import { execSync } from 'node:child_process';

// auto-load .env kalau terminal reset (Node >= 20.12)
try { if (!process.env.GEMINI_API_KEY) process.loadEnvFile('.env'); } catch {}

const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { apiVersion: 'v1beta' }, // WAJIB: Gemini TTS hanya ada di v1beta
});

const scenes = JSON.parse(fs.readFileSync('./src/data/baduyScenes.json', 'utf-8'));

const MODEL = 'gemini-2.5-flash-preview-tts';
const VOICE = 'Kore';

function pcmToWav(pcm, sampleRate = 24000, channels = 1, bits = 16) {
  const byteRate = sampleRate * channels * bits / 8;
  const blockAlign = channels * bits / 8;
  const dataSize = pcm.length;
  const h = Buffer.alloc(44);
  h.write('RIFF', 0); h.writeUInt32LE(36 + dataSize, 4); h.write('WAVE', 8);
  h.write('fmt ', 12); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20);
  h.writeUInt16LE(channels, 22); h.writeUInt32LE(sampleRate, 24);
  h.writeUInt32LE(byteRate, 28); h.writeUInt16LE(blockAlign, 32);
  h.writeUInt16LE(bits, 34); h.write('data', 36); h.writeUInt32LE(dataSize, 40);
  return Buffer.concat([h, pcm]);
}

async function generate(scene) {
  console.log(`→ Generating ${scene.id}...`);
  const prompt = `Say in a calm Indonesian documentary narrator voice: ${scene.narration}`;
  const res = await ai.models.generateContent({
    model: MODEL,
    contents: [{ role: 'user', parts: [{ text: prompt }] }],
    config: {
      responseModalities: ['AUDIO'],
      speechConfig: {
        voiceConfig: { prebuiltVoiceConfig: { voiceName: VOICE } },
      },
    },
  });

  const inline = res.candidates?.[0]?.content?.parts?.[0]?.inlineData;
  if (!inline?.data) {
    console.error(`✗ No audio for ${scene.id}. Raw:`, JSON.stringify(res).slice(0, 800));
    process.exit(1);
  }
  const mime = inline.mimeType || 'audio/L16;rate=24000';
  const rateMatch = mime.match(/rate=(\d+)/);
  const rate = rateMatch ? parseInt(rateMatch[1], 10) : 24000;
  const pcm = Buffer.from(inline.data, 'base64');

  const wavPath = `public/audio/baduy/${scene.id}.wav`;
  const mp3Path = `public/audio/baduy/${scene.id}.mp3`;
  fs.writeFileSync(wavPath, pcmToWav(pcm, rate));
  execSync(`ffmpeg -y -i "${wavPath}" -codec:a libmp3lame -b:a 128k "${mp3Path}" -loglevel error`);
  fs.unlinkSync(wavPath);
  console.log(`✓ ${mp3Path}`);
}

const target = process.argv[2];
const toRun = target ? scenes.filter(s => s.id === target) : scenes;
try {
  for (const scene of toRun) await generate(scene);
} catch (e) {
  console.error('✗ ERROR:', e?.message || e);
  process.exit(1);
}

execSync('node scripts/measure-audio.mjs', { stdio: 'inherit' });
