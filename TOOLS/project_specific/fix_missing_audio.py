#!/usr/bin/env python3
"""Create missing .ogg for voices that have a manifest id but no audio file.

Source: голосовые дорожки в зоне источника (путь и число дорожек — из профиля).
Method: ffmpeg -f vag -> WAV (fix 22050Hz header) -> lowpass -> ogg.

Usage:
  python TOOLS/project_specific/fix_missing_audio.py          # dry-run (по умолчанию)
  python TOOLS/project_specific/fix_missing_audio.py --apply  # записать недостающие .ogg
"""
import subprocess, os, re, csv, wave, argparse, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
VOICES = os.path.join(ROOT, 'RENPY_GAME/game/audio/voices')
STV = os.path.join(ROOT, 'SOURCE/original_resources/VOICE_ID.BIN')
MANIFEST = os.path.join(ROOT, 'WORKFLOW/references/voice_id_map.csv')
TMP = os.path.join(ROOT, '.tmp/renpy_qa/missing_fix')
REPORT = os.path.join(ROOT, 'WORKFLOW/reports/voice_missing_fix.md')
os.makedirs(TMP, exist_ok=True)


def manifest():
    rows = {}
    for l in open(MANIFEST, encoding='utf-8-sig'):
        if l.startswith('#'): continue
        p = l.strip().split(',')
        if len(p) >= 2 and p[1].isdigit():
            rows[p[0]] = int(p[1])
    return rows


def zcr(path):
    r = subprocess.run(['ffmpeg','-hide_banner','-i',path,'-af','astats','-f','null','-'],
                       capture_output=True, text=True)
    z = re.findall(r'Zero crossings rate: ([\d.]+)', r.stderr)
    return float(z[-1]) if z else None


def decode(nid, out_ogg):
    stv = os.path.join(STV, 'VOICE_ID.BIN_%08X.STV' % nid)
    if not os.path.exists(stv): return None
    raw = os.path.join(TMP, '_raw.wav')
    r = subprocess.run(['ffmpeg','-hide_banner','-v','error','-f','vag','-i',stv,
                        '-f','wav',raw,'-y'], capture_output=True)
    if r.returncode: return None
    w = wave.open(raw,'rb'); data=w.readframes(w.getnframes()); w.close()
    wav = os.path.join(TMP, '_fixed.wav')
    o=wave.open(wav,'wb');o.setnchannels(1);o.setsampwidth(2);o.setframerate(22050)
    o.writeframes(data);o.close()
    r = subprocess.run(['ffmpeg','-hide_banner','-v','error','-i',wav,
                        '-af','lowpass=f=3000','-c:a','libvorbis','-q:a','5',
                        out_ogg,'-y'], capture_output=True)
    return r.returncode == 0


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--apply',action='store_true')
    args=ap.parse_args()
    man=manifest()
    miss=[(n,i) for n,i in man.items() if not os.path.exists(os.path.join(VOICES,n+'.ogg'))]
    print('manifest rows',len(man),'without ogg',len(miss))
    lines=['# Голоса без .ogg — восстановлены из STV', '',
           '| voice | id | STV | ogg | ZC |','|---|---:|---|---|---|']
    ok=0
    for name,nid in miss:
        stv=os.path.join(STV,'VOICE_ID.BIN_%08X.STV'%nid)
        has=os.path.exists(stv)
        z='—'
        if has:
            tmp=os.path.join(TMP,name+'.ogg')
            if decode(nid,tmp):
                z=zcr(tmp)
                if z is not None and args.apply:
                    shutil.copy2(tmp,os.path.join(VOICES,name+'.ogg'));ok+=1
        lines.append('| %s | %d | %s | %s | %s |'%(name,nid,'yes' if has else 'no',
                    'created' if (has and z) else '—',z if z else '—'))
    open(REPORT,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
    print('report',os.path.relpath(REPORT,ROOT),'created',ok)


if __name__=='__main__': main()
