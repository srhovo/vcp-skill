#!/usr/bin/env python3
"""单条或逐章运行 VoxCPM Demo。默认只做本地预检，不联网。"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from voice import issues, measure, probe

BASE = 'https://openbmb-voxcpm-demo.hf.space'
API = BASE + '/gradio_api'
FIELDS = ['text_input', 'control_instruction', 'reference_wav_path_input',
          'use_prompt_text', 'prompt_text_input', 'cfg_value_input', 'do_normalize', 'denoise']
DEFAULT = '自然、温柔、成熟，普通话清楚，正常音量，近似一对一讲解'


class Busy(Exception):
    pass


def schema():
    with urlopen(API + '/info', timeout=30) as r:
        fields = json.load(r)['named_endpoints']['/generate']['parameters']
    if [f.get('parameter_name') for f in fields] != FIELDS:
        raise ValueError('接口参数已变化，本次未上传。请先复核接口。')


def curl(args, timeout=180):
    p = subprocess.run(['curl', '-q', '-sS', '--proto', '=https', '--max-time', str(timeout),
                        *args], capture_output=True, timeout=timeout+60)
    if p.returncode:
        raise ValueError('curl 请求失败，退出码 ' + str(p.returncode))
    return p.stdout


def upload(path):
    # 使用固定的临时文件名，避免上传本机路径或姓名。
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / 'reference.wav'
        shutil.copyfile(path, local)
        part = str(local).replace('\\', '\\\\').replace('"', '\\"')
        raw = curl(['--fail', '--retry', '3', '--retry-all-errors',
                    '-F', f'files=@"{part}";type=audio/wav', API + '/upload'])
    value = json.loads(raw)
    first = value[0] if isinstance(value, list) else value
    path = first['path'] if isinstance(first, dict) else first
    if not isinstance(path, str) or not path:
        raise ValueError('上传结果缺少服务器路径')
    return {'path': path, 'meta': {'_type': 'gradio.FileData'}}


def payload(text, control, ref):
    return {'data': [text, control, ref, False, '', 2.0, False, True]}


def submit(job):
    for attempt in range(20):
        raw = curl(['-X', 'POST', API + '/call/generate', '-H', 'Content-Type: application/json',
                    '-d', json.dumps(job), '-w', '\n%{http_code}'], timeout=60)
        body, _, code = raw.rpartition(b'\n')
        if code == b'200':
            return json.loads(body)['event_id']
        if code not in [b'503', b'429']:
            raise ValueError('提交失败，HTTP ' + code.decode())
        if attempt < 19:
            print('正在排队，15 秒后重试', flush=True)
            time.sleep(15)
    raise ValueError('排队重试达到上限，请稍后再试')


def result(event_id):
    req = Request(API + '/call/generate/' + quote(event_id, safe=''),
                  headers={'Accept': 'text/event-stream'})
    with urlopen(req, timeout=900) as r:
        event = None
        for raw in r:
            line = raw.decode('utf-8', 'replace').strip()
            if line.startswith('event:'):
                event = line[6:].strip()
            elif line.startswith('data:'):
                data = line[5:].strip()
                if event == 'complete':
                    return json.loads(data)
                if event == 'error':
                    if 'busy' in data.lower() or 'queue is full' in data.lower():
                        raise Busy()
                    raise ValueError('演示端生成报错，请检查文本和参考音')
    raise ValueError('结果连接中断，服务未返回完整文件')


def file_url(data):
    first = data[0] if isinstance(data, list) else data
    if isinstance(first, dict):
        url = first.get('url')
        if not url and first.get('path'):
            url = API + '/file=' + quote(first['path'], safe='/')
    else:
        url = first
    if not isinstance(url, str) or urlsplit(url).netloc != urlsplit(BASE).netloc or not url.startswith(BASE + '/'):
        raise ValueError('返回的文件并非约定的演示站点，停止下载')
    return url


def render(job, dest):
    for attempt in range(30):
        try:
            response = result(submit(job))
            break
        except Busy:
            if attempt == 29:
                raise ValueError('后端繁忙，已停止。可用同一命令续跑')
            print('后端繁忙，90 秒后重试', flush=True)
            time.sleep(90)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        local = Path(tmp) / 'response'
        curl(['--fail', '--retry', '5', '--retry-all-errors', '-o', str(local),
              '--url', file_url(response)], timeout=300)
        info = probe(local)
        ext = {'mp3':'.mp3', 'pcm_s16le':'.wav', 'pcm_s24le':'.wav', 'flac':'.flac'}.get(info['codec'])
        if not ext or info['seconds'] <= 0:
            raise ValueError('服务端未返回受支持的音频')
        target = dest.with_suffix(ext)
        if target.exists():
            raise ValueError('文件已存在，请换一个输出目录')
        local.replace(target)
    return target


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan(folder, ref, text, control):
    # 仅当声音、文案、控制指令、服务和参数未变，且输出字节未变时续用。
    key = hashlib.sha256(json.dumps([BASE,payload(text, control, digest(ref))],
                                    ensure_ascii=False).encode()).hexdigest()
    dest = folder / ('take-' + key[:20])
    receipt = dest.with_suffix('.json')
    if receipt.exists():
        meta = json.loads(receipt.read_text(encoding='utf-8'))
        if meta['extension'] in ['.mp3', '.wav', '.flac']:
            path = dest.with_suffix(meta['extension'])
            if meta['job'] == key and path.is_file() and digest(path) == meta['sha256']:
                return dest, key, path
        raise ValueError('历史文件不完整或被改动，请核对或换目录')
    return dest, key, None


def resolve(args, parser):
    if args.voice:
        folder = Path(__file__).resolve().parents[1] / 'voices' / args.voice
        profile = json.loads((folder/'profile.json').read_text(encoding='utf-8'))
        if args.ref is None:
            if not profile.get('reference'):
                parser.error(profile['name'] + '暂缺样本。请用 --ref 指定本地授权录音。')
            args.ref = folder / profile['reference']
            if digest(args.ref) != profile['sha256']:
                parser.error('仓库参考音的校验值不匹配，请核对文件版本')
        if not args.control:
            style = args.style or profile['default_style']
            if style not in profile['styles']:
                parser.error('该音色支持 ' + ', '.join(profile['styles']))
            args.control = profile['styles'][style]
        print('音色配方', profile['name'], '·', args.control)
    elif args.style:
        parser.error('--style 需与 --voice 一起使用')
    if not args.ref:
        parser.error('请用 --voice 选择音色或用 --ref 指定本地 WAV')
    args.control = args.control or DEFAULT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--voice', choices=['shiyizhi', 'wenyu'], help='读取仓库音色配方')
    p.add_argument('--ref', type=Path, help='5–15 秒本地 WAV，优先于配方中的音频')
    p.add_argument('--text', type=Path, required=True, nargs='+', help='按给定顺序逐章处理 UTF-8 口播稿')
    style = p.add_mutually_exclusive_group()
    style.add_argument('--style', help='配方中的语气名称')
    style.add_argument('--control', help='自定义控制指令')
    p.add_argument('--out', type=Path, default=Path('private/takes'))
    p.add_argument('--allow-upload', action='store_true', help='确认有权将本次参考音、文案和控制指令发往指定演示站点')
    args = p.parse_args()
    resolve(args, p)
    if args.ref.suffix.lower() != '.wav':
        p.error('请提供 .wav 参考音')
    info = measure(args.ref)
    warnings = issues(info, 'ref')
    if warnings:
        p.error(' / '.join(warnings))
    texts = [x.read_text(encoding='utf-8-sig').strip() for x in args.text]
    if any(not t or len(t)>250 for t in texts):
        p.error('每篇口播稿请使用 1 至 250 字，长稿按章拆分')
    print('本地预检', len(texts), '段，参考音', info['seconds'], '秒')
    if not args.allow_upload:
        print('未联网。仅在本次获准上传到 ' + BASE + ' 后追加 --allow-upload。')
        return
    args.out.mkdir(parents=True, exist_ok=True)
    remote = None
    source_hash = digest(args.ref)
    for i, text in enumerate(texts, 1):
        if digest(args.ref) != source_hash:
            raise ValueError('本次音频已变化，请确认后重新启动')
        dest, key, done = plan(args.out, args.ref, text, args.control)
        if done:
            print(i, '已跳过校验通过的文件', done)
            continue
        if remote is None:
            schema()
            remote = upload(args.ref)
        saved = render(payload(text, args.control, remote), dest)
        meta = dict(job=key, extension=saved.suffix, sha256=digest(saved), audio=probe(saved))
        dest.with_suffix('.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        print(i, '生成完成，待听检', saved, flush=True)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError, TypeError, subprocess.SubprocessError) as e:
        sys.exit('未完成，已保留本地进度。' + str(e))
