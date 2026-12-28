#!/usr/bin/env python3
"""从 SRT 和 PCM 整轨生成逐句核对表，标注静音和跨边界说话风险。只在本地运行。"""
import argparse
from array import array
import csv
import math
from pathlib import Path
import re
import sys
import wave


def parse(source):
    block = re.compile(r'(\d+):(\d\d):(\d\d)[,.](\d{3})')
    def ms(stamp):
        a,b,c,d = map(int, block.fullmatch(stamp).groups())
        return ((a*60+b)*60+c)*1000+d
    result = []
    for i, item in enumerate(re.split(r'\n\s*\n', source.strip()), 1):
        parts = item.splitlines()
        if parts and parts[0].strip().isdigit():
            parts.pop(0)
        match = parts[0].split('-->')
        if len(match) != 2 or len(parts) < 2:
            raise ValueError(f'第 {i} 条字幕格式异常')
        a,b = [ms(x.strip().split()[0]) for x in match]
        if b <= a or result and a < result[-1][1]:
            raise ValueError(f'第 {i} 条时段无效或重叠')
        result.append((a,b,' '.join(parts[1:])))
    return result


def report(audio, cues, threshold):
    limit = 32768 * 10**(threshold/20)
    with wave.open(str(audio)) as stream:
        if (stream.getsampwidth(), stream.getnchannels()) != (2,1):
            raise ValueError('请提供单声道 16 位 PCM WAV')
        hz, n = stream.getframerate(), stream.getnframes()
        step = max(1, round(hz*.02))
        for i, (a,b,caption) in enumerate(cues, 1):
            left, right = round(hz*a/1000), round(hz*b/1000)
            stream.setpos(min(left,n))
            active = []
            for pos in range(left, min(n,right), step):
                data = array('h',stream.readframes(min(step, right-pos)))
                if sys.byteorder == 'big':
                    data.byteswap()
                if data and sum(x*x for x in data) > limit*limit*len(data):
                    active.append(pos)
            flags = []
            if right > n+round(hz*.02):
                flags.append('时间超出音轨')
            lead = tail = ''
            if active:
                lead = round(1000*(active[0]-left)/hz)
                tail = max(0, round(1000*(right-active[-1]-step)/hz))
                if lead<50 or tail<50:
                    flags.append('复听边界')
            else:
                flags.append('未检测到明显声音')
            if caption.lstrip().startswith(('=', '+', '-', '@')):
                caption = "'" + caption
            yield (i, a, b, caption, '', lead, tail, ' / '.join(flags), '')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('srt',type=Path)
    p.add_argument('wav',type=Path)
    p.add_argument('csv',type=Path)
    p.add_argument('--threshold',type=float,default=-42)
    args=p.parse_args()
    if not math.isfinite(args.threshold) or not -100<args.threshold<0:
        p.error('请给出 -100 到 0 之间的 dBFS 门限')
    rows = list(report(args.wav, parse(args.srt.read_text(encoding='utf-8-sig')),args.threshold))
    args.csv.parent.mkdir(parents=True,exist_ok=True)
    with args.csv.open('x', encoding='utf-8-sig', newline='') as file:
        out=csv.writer(file)
        out.writerow(['序号','起点毫秒','终点毫秒','画面字幕','口播稿','句首空白毫秒','句尾空白毫秒','提示','听检记录'])
        out.writerows(rows)
    print(f'共 {len(rows)} 条，优先复听 {sum(bool(x[-2]) for x in rows)} 条。能量检查不能判断台词内容。')


if __name__ == '__main__':
    try:
        main()
    except (AttributeError, IndexError, ValueError, OSError, wave.Error) as exc:
        sys.exit(str(exc) or '请检查字幕或音频格式')
