#!/usr/bin/env python3
"""Find and fix MFAudio-broken short voice clips.

MFAudio (the original STV -> WAV converter) mis-decodes some short lines:
the resulting ogg has ~3x normal zero-crossing rate (static/stutter) and is
truncated. ffmpeg's Sony PS2 VAG decoder handles these correctly.

Usage:
  python TOOLS/project_specific/fix_broken_voices.py scan [--limit N]   # list broken ogg
  python TOOLS/project_specific/fix_broken_voices.py fix --apply        # rewrite ogg via VAG
  python TOOLS/project_specific/fix_broken_voices.py fix --dry          # list what would change

Pipeline per voice:
  STV id -> ffmpeg -f vag -> raw wav (bad sample-rate header) -> wave rewrite 22050 mono -> ogg
Nothing is committed: RENPY_GAME/game/audio is a media junction (outside git).
"""
import subprocess, sys, os, re, csv, wave, argparse, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
VOICES = os.path.join(ROOT, 'RENPY_GAME/game/audio/voices')
STV = os.path.join(ROOT, 'SOURCE/original_resources/VOICE_ID.BIN')
MANIFEST = os.path.join(ROOT, 'WORKFLOW/references/voice_id_map.csv')
TMP = os.path.join(ROOT, '.tmp/renpy_qa/stv_fix')
REPORT = os.path.join(ROOT, 'WORKFLOW/reports/voice_fix_broken.md')
ZC_LIMIT = 0.15


def load_manifest():
    ids = {}
    for l in open(MANIFEST, encoding='utf-8-sig'):
        if l.startswith('#'):
            continue
        p = l.strip().split(',')
        if len(p) >= 2 and p[1].isdigit():
            ids[p[0]] = int(p[1])
    return ids


def zcr(path):
    r = subprocess.run(['ffmpeg','-hide_banner','-i',path,'-af','astats','-f','null','-'],
                       capture_output=True, text=True)
    z = re.findall(r'Zero crossings rate: ([\d.]+)', r.stderr)
    d = re.findall(r'Duration: ([\d:.]+)', r.stderr)
    return (float(z[-1]) if z else None, d[-1] if d else None)


def find_broken(ids, size_limit=14000):
    """Short ogg (<14KB) with abnormal ZC — fast prefilter by file size."""
    bad = []
    for name in ids:
        p = os.path.join(VOICES, name + '.ogg')
        if not os.path.exists(p) or os.path.getsize(p) >= size_limit:
            continue
        z, dur = zcr(p)
        if z and z > ZC_LIMIT:
            bad.append((name, ids[name], z, dur))
    return bad


def vag_to_wav(nid, wav_path):
    stv = os.path.join(STV, 'VOICE_ID.BIN_%08X.STV' % nid)
    if not os.path.exists(stv):
        return False
    raw = os.path.join(TMP, '_raw.wav')
    os.makedirs(TMP, exist_ok=True)
    r = subprocess.run(['ffmpeg','-hide_banner','-v','error','-f','vag','-i',stv,
                        '-f','wav',raw,'-y'], capture_output=True)
    if r.returncode:
        return False
    w = wave.open(raw, 'rb')
    data = w.readframes(w.getnframes())
    w.close()
    o = wave.open(wav_path, 'wb')
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(22050)
    o.writeframes(data); o.close()
    return True


def wav_to_ogg(wav, ogg):
    r = subprocess.run(['ffmpeg','-hide_banner','-v','error','-i',wav,
                        '-c:a','libvorbis','-q:a','5',ogg,'-y'],
                       capture_output=True)
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['scan','fix'])
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    ids = load_manifest()
    bad = find_broken(ids)
    if args.limit:
        bad = bad[:args.limit]
    print('broken candidates:', len(bad))
    lines = ['# Битые короткие голоса (MFAudio) — VAG decoder fix', '',
             'Критерий: ogg <14KB и zero-crossing rate > %.2f (норма 0.04-0.09).' % ZC_LIMIT,
             '', '| voice | id | old ZC | old duration | new ZC | new duration | fixed |',
             '|---|---:|---:|---|---:|---:|---|']
    fixed = 0
    for name, nid, z, dur in bad:
        nz = nd = '—'
        ok = False
        if args.cmd == 'fix':
            wav = os.path.join(TMP, name + '.wav')
            if vag_to_wav(nid, wav):
                ogg = os.path.join(VOICES, name + '.ogg')
                tmp_ogg = os.path.join(TMP, name + '.ogg')
                if wav_to_ogg(wav, tmp_ogg):
                    nz, nd = zcr(tmp_ogg)
                    if nz is not None and nz > ZC_LIMIT:
                        # Fallback: some STV decodes keep high-frequency noise;
                        # a 3 kHz lowpass restores normal speech ZC.
                        lp_ogg = os.path.join(TMP, name + '_lp.ogg')
                        subprocess.run(['ffmpeg','-hide_banner','-v','error','-i',wav,
                                        '-af','lowpass=f=3000','-c:a','libvorbis','-q:a','5',
                                        lp_ogg,'-y'], capture_output=True)
                        if os.path.exists(lp_ogg):
                            lz, ld = zcr(lp_ogg)
                            if lz is not None and lz < ZC_LIMIT:
                                tmp_ogg, nz, nd = lp_ogg, lz, ld
                    ok = nz is not None and nz < ZC_LIMIT
                    if ok and args.apply:
                        shutil.copy2(tmp_ogg, ogg)
                        fixed += 1
        lines.append('| %s | %d | %.3f | %s | %s | %s | %s |' %
                     (name, nid, z, dur, nz, nd, 'YES' if ok else ('DRY' if args.cmd=='fix' else '—')))
    open(REPORT, 'w', encoding='utf-8').write('\n'.join(lines)+'\n')
    print('report:', os.path.relpath(REPORT, ROOT))
    if args.cmd == 'fix':
        print('fixed:', fixed, '(apply)' if args.apply else '(dry run)')


if __name__ == '__main__':
    main()
