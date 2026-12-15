import React from 'react';
import { Composition } from 'remotion';
import { MainComposition } from './MainComposition';
import { HookOpener } from './components/HookOpener';
import { StatCallout } from './components/StatCallout';
import { DocumentHighlighter } from './components/DocumentHighlighter';
import { TimelineProgression } from './components/TimelineProgression';
import { EditorialQuote } from './components/EditorialQuote';
import { FastCutBurst } from './components/FastCutBurst';
import { FramedMediaCard } from './components/FramedMediaCard';
import { SplitComparison } from './components/SplitComparison';
import { KineticKeywordWall } from './components/KineticKeywordWall';
import { SoftProductSpotlight } from './components/SoftProductSpotlight';
import sampleTimeline from '../public/timeline.json';

export const RemotionRoot: React.FC = () => {
  const fps = 30;
  const totalSec = (sampleTimeline as any)?.total_duration_sec || 12;

  return (
    <>
      {/* 1. COMPOSITION UTAMA (Membaca public/timeline.json) */}
      <Composition
        id="MainShort"
        component={MainComposition}
        durationInFrames={Math.max(90, Math.round(totalSec * fps))}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          timeline: sampleTimeline as any,
        }}
      />

      {/* 2. PRATINJAU SATU PER SATU (10 KOMPONEN MODULAR) */}
      <Composition
        id="01-HookOpener"
        component={HookOpener}
        durationInFrames={114}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          badge: 'DOKUMENTER BUDAYA',
          headline: 'Kenapa Baduy Dalam Menolak Semua Teknologi Modern?',
          subheadline: 'Bukan tertinggal, melainkan menjaga keseimbangan alam',
          sfx: { file: 'sfx/hit_deep.wav', volume: 0.28, delayFrames: 1 },
        }}
      />

      <Composition
        id="02-StatCallout"
        component={StatCallout}
        durationInFrames={120}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          kicker: 'ATURAN ADAT PIKUKUH',
          targetNumber: 3,
          suffix: ' Kampung Dalam',
          headline: 'Cibeo, Cikertawana, dan Cikeusik Menjaga Zona Sakral Tanpa Listrik',
          sourceNote: 'Catatan Lapangan • Desa Kanekes, Lebak',
          sfx: { file: 'sfx/hit_deep.wav', volume: 0.28, delayFrames: 2 },
        }}
      />

      <Composition
        id="03-DocumentHighlighter"
        component={DocumentHighlighter}
        durationInFrames={120}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          sourceTitle: 'PIKUKUH ADAT KANAEKES',
          dateLabel: 'PRINSIP LELUHUR',
          excerptBefore: 'Pegang teguh amanat leluhur bahwa ',
          highlightedText: 'gunung teu meunang dilebur, lebak teu meunang diruksak',
          excerptAfter: ' demi kelestarian alam semesta.',
          sfx: { file: 'sfx/marker_swipe.wav', volume: 0.26, delayFrames: 12 },
        }}
      />

      <Composition
        id="04-TimelineProgression"
        component={TimelineProgression}
        durationInFrames={135}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          header: 'SIKLUS TRADISI TAHUNAN',
          steps: [
            { label: 'TAHAP 01', title: 'Kawalu Tiga Bulan', detail: 'Penutupan wilayah Baduy Dalam untuk penyucian' },
            { label: 'TAHAP 02', title: 'Ritual Ngalaksa', detail: 'Mengolah hasil panen padi huma sebagai syukur' },
            { label: 'TAHAP 03', title: 'Seba Baduy', detail: 'Berjalan kaki membawa hasil bumi ke pusat pemerintahan' },
          ],
          sfx: { file: 'sfx/whoosh_clean.wav', volume: 0.24, delayFrames: 2 },
        }}
      />

      <Composition
        id="05-EditorialQuote"
        component={EditorialQuote}
        durationInFrames={120}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          quote: 'Alam bukan warisan dari leluhur, melainkan titipan yang harus dijaga utuh untuk anak cucu.',
          author: 'Filosofi Pikukuh',
          role: 'Masyarakat Adat Kanekes, Banten',
          sfx: { file: 'sfx/whoosh_clean.wav', volume: 0.24, delayFrames: 2 },
        }}
      />

      <Composition
        id="06-FastCutBurst"
        component={FastCutBurst}
        durationInFrames={114}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          klipList: [],
          intervalSec: 0.5,
          overlayTag: 'JEJAK PERJALANAN • KANAEKES',
          sfx: { file: 'sfx/whoosh_clean.wav', volume: 0.22, delayFrames: 0 },
        }}
      />

      <Composition
        id="07-FramedMediaCard"
        component={FramedMediaCard}
        durationInFrames={120}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          mediaSrc: '',
          locationTag: 'KAMPUNG CIBEO • BADUY DALAM',
          caption: 'Jalur setapak berbatu dan jembatan bambu tanpa paku besi penghubung antar kampung',
          sfx: { file: 'sfx/shutter.mp3', volume: 0.24, delayFrames: 2 },
        }}
      />

      <Composition
        id="08-SplitComparison"
        component={SplitComparison}
        durationInFrames={120}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          topLabel: 'KETERGANTUNGAN KOTA',
          topTitle: 'Panik Saat Pasokan Pasar Terganggu',
          bottomLabel: 'KEMANDIRIAN BADUY',
          bottomTitle: 'Lumbung Leuit Menyimpan Padi Hingga Puluhan Tahun',
          sfx: { file: 'sfx/whoosh_clean.wav', volume: 0.25, delayFrames: 2 },
        }}
      />

      <Composition
        id="09-KineticKeywordWall"
        component={KineticKeywordWall}
        durationInFrames={114}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          keywords: ['BUKAN TERTINGGAL', 'TAPI MENJAGA', 'KESEIMBANGAN'],
          subtext: 'Kearifan lokal yang bertahan melampaui zaman',
          sfx: { file: 'sfx/hit_deep.wav', volume: 0.28, delayFrames: 0 },
        }}
      />

      <Composition
        id="10-SoftProductSpotlight"
        component={SoftProductSpotlight}
        durationInFrames={120}
        fps={fps}
        width={1080}
        height={1920}
        defaultProps={{
          badge: 'OLEH-OLEH ASLI ALAM',
          productName: 'Madu Hutan Liar Pedalaman Baduy',
          benefitLine: 'Dipanen alami tanpa campuran pemanis buatan',
          ctaHint: 'Cek detailnya di tautan keranjang kiri bawah',
          sfx: { file: 'sfx/chime_soft.wav', volume: 0.22, delayFrames: 2 },
        }}
      />
    </>
  );
};
