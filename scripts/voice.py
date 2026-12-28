#!/usr/bin/env python3
"""本地处理参考音、A 版去爆破和交付检查。只用 Python 标准库、FFmpeg 与 ffprobe。"""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

REFERENCE = "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11"
DEPOP = ("highpass=f=80,adeclick=w=55:o=75:a=2:t=2:b=2,"
         "acompressor=threshold=-24dB:ratio=6:attack=1:release=60:makeup=2,"
         "alimiter=limit=0.75,loudnorm=I=-18:TP=-1.5:LRA=11")


def execute(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise ValueError(p.stderr[-800:] or '命令执行失败')
    return p


def probe(path):
    data = json.loads(execute(['ffprobe', '-v', 'error', '-show_streams',
                               '-show_format', '-of', 'json', str(Path(path).resolve())]).stdout)
    a = next((s for s in data['streams'] if s['codec_type'] == 'audio'), None)
    if not a:
        raise ValueError('未找到音频流')
    return {'codec': a['codec_name'], 'rate': int(a['sample_rate']),
            'channels': a['channels'], 'seconds': float(a.get('duration') or data['format']['duration'])}


def measure(path):
    info = probe(path)
    text = execute(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(Path(path).resolve()),
                    '-map', '0:a:0', '-af', 'loudnorm=print_format=json', '-f', 'null', '-']).stderr
    m = re.search(r'\{\s*"input_i".*?\}', text, re.S)
    if not m:
        raise ValueError('未取得响度数据')
    loud = json.loads(m.group())
    i, peak = float(loud['input_i']), float(loud['input_tp'])
    if not all(map(math.isfinite, (i, peak))):
        raise ValueError('响度不可测，请检查是否静音或时长过短')
    return dict(info, lufs=i, dbtp=peak)


def issues(info, profile, duration=None):
    problems = []
    if profile != 'any':
        ref = profile == 'ref'
        if info['channels'] != 1 or info['rate'] != (16000 if ref else 48000):
            problems.append('声道或采样率与预设不符')
        if info['codec'] != 'pcm_s16le':
            problems.append('预设要求 16 位 PCM WAV')
        if ref and not 5 <= info['seconds'] <= 15:
            problems.append('参考音建议 5 到 15 秒')
        lo, hi = (-17, -15) if ref else (-18.5, -17)
        if not lo <= info['lufs'] <= hi:
            problems.append('综合响度超出建议范围')
        if info['dbtp'] > -1.5:
            problems.append('真峰值高于 -1.5 dBTP')
    if duration is not None and abs(duration - info['seconds']) >= 0.1 - 1e-8:
        problems.append('时长与目标相差至少 0.1 秒')
    return problems


def parse_cut(s):
    try:
        start, end = map(float, s.split(':'))
        if math.isfinite(end) and 0 <= start < end:
            return start, end
    except ValueError:
        pass
    raise argparse.ArgumentTypeError('每段用起秒:止秒表示，例如 4.05:5.95')


def wav(src, dst, rate, filters):
    execute(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-i', str(src.resolve()),
             *filters, '-map_metadata', '-1', '-ar', str(rate), '-ac', '1', '-c:a', 'pcm_s16le', str(dst.resolve())])


def prepare(src, dst, cuts):
    if cuts:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder) / 'source.wav'
            wav(src, base, 16000, ['-map', '0:a:0'])
            length = probe(base)['seconds']
            if any(end > length + 0.0001 for _, end in cuts):
                raise ValueError('截取时间超过音轨总长')
            parts = [f'[0:a:0]atrim={a}:{b},asetpts=PTS-STARTPTS[c{i}]'
                     for i, (a,b) in enumerate(cuts)]
            joined = ''.join(f'[c{i}]' for i in range(len(parts)))
            parts.append(f'{joined}concat=n={len(parts)}:v=0:a=1,{REFERENCE}[out]')
            wav(base, dst, 16000, ['-filter_complex', ';'.join(parts), '-map', '[out]'])
    else:
        if probe(src)['seconds'] > 15.001:
            raise ValueError('长素材请用 --cut 选出完整句子')
        wav(src, dst, 16000, ['-map', '0:a:0', '-af', 'aresample=16000,aformat=channel_layouts=mono,' + REFERENCE])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='action', required=True)
    for name in ['reference', 'finish', 'inspect']:
        p = cmds.add_parser(name)
        p.add_argument('source', type=Path)
        if name != 'inspect':
            p.add_argument('output', type=Path)
        if name == 'reference':
            p.add_argument('--cut', action='append', type=parse_cut, default=[])
        if name == 'inspect':
            p.add_argument('--profile', choices=['any', 'ref', 'final'], default='any')
            p.add_argument('--seconds', type=float)
    args = parser.parse_args()
    path = args.source
    if args.action != 'inspect':
        path = args.output
        if path.suffix.lower() != '.wav' or path.exists():
            raise ValueError('需要一个不存在的 .wav 输出路径')
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            tmp = Path(temp)/'out.wav'
            if args.action == 'reference':
                prepare(args.source, tmp, args.cut)
                profile = 'ref'
            else:
                wav(args.source, tmp, 48000, ['-map', '0:a:0', '-af', DEPOP])
                profile = 'final'
            info = measure(tmp)
            with tmp.open('rb') as source, path.open('xb') as dest:
                shutil.copyfileobj(source, dest)
    else:
        info = measure(path)
        profile = args.profile
    warns = issues(info, profile, getattr(args, 'seconds', None))
    print(json.dumps(dict(info, warnings=warns), ensure_ascii=False, indent=2))
    return 2 if warns else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as e:
        sys.exit(str(e))
