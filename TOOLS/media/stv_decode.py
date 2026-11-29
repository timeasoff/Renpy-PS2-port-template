#!/usr/bin/env python3
"""Decode PS2 .STV voice files using ffmpeg's VAG decoder.

MFAudio (used previously) mis-decodes some short/clipped voices (e.g.
<chapter>.<part>_<speaker>_<NNN> / id <id>): output has 3-4x normal zero-crossing rate and
truncated duration. ffmpeg's Sony PS2 VAG decoder produces clean audio.

Caveat: ffmpeg's VAG demuxer writes a corrupt sample_rate (201326592) in the
WAV header; we rewrite it to 22050 Hz mono (PS2 voice spec).

Usage:
  python TOOLS/media/stv_decode.py <id|file> [--out FILE] [--play]
  python TOOLS/media/stv_decode.py --batch <id1> <id2> <id3> --outdir DIR
"""
import subprocess, sys, os, wave, argparse, glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STV_DIR = os.path.join(ROOT, 'SOURCE', 'original_resources', 'VOICE_ID.BIN')
TMP = os.path.join(ROOT, '.tmp', 'renpy_qa', 'stv')


def decode(stv_path, out_path):
    os.makedirs(os.path.dirname(out_path) or '.', exist_ok=True)
    raw = os.path.join(TMP, '_raw.wav')
    os.makedirs(TMP, exist_ok=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error',
                        '-f', 'vag', '-i', stv_path, '-f', 'wav', raw, '-y'],
                       capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode('utf-8', 'replace'))
    w = wave.open(raw, 'rb')
    data = w.readframes(w.getnframes())
    w.close()
    o = wave.open(out_path, 'wb')
    o.setnchannels(1)
    o.setsampwidth(2)
    o.setframerate(22050)
    o.writeframes(data)
    o.close()
    return len(data) // 2


def stats(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'astats',
                        '-f', 'null', '-'], capture_output=True, text=True)
    import re
    zc = re.findall(r'Zero crossings rate: ([\d.]+)', r.stderr)
    dur = re.findall(r'Duration: ([\d:.]+)', r.stderr)
    return (float(zc[-1]) if zc else None, dur[-1] if dur else None)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('ids', nargs='+')
    ap.add_argument('--out', default=None)
    ap.add_argument('--outdir', default=None)
    ap.add_argument('--stats', action='store_true')
    args = ap.parse_args()
    for spec in args.ids:
        if os.path.isfile(spec):
            stv = spec
            tag = os.path.basename(spec).replace('.STV', '')
        else:
            n = int(spec)
            stv = os.path.join(STV_DIR, 'VOICE_ID.BIN_%08X.STV' % n)
            tag = str(n)
        out = args.out or os.path.join(args.outdir or TMP, tag + '.wav')
        try:
            frames = decode(stv, out)
            print('%s -> %s frames=%d duration=%.3fs' %
                  (tag, out, frames, frames / 22050))
            if args.stats:
                print('  stats:', stats(out))
        except Exception as e:
            print('%s ERROR: %s' % (tag, e))
