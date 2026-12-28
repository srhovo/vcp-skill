# 温御 · 讲解与轻声

[下载 15 秒参考音](https://raw.githubusercontent.com/srhovo/vcp-skill/main/voices/wenyu/reference.wav) · [文件页](reference.wav) · [参数与校验值](profile.json)

两份源文件的扩展名不同，校验后发现内容逐字节相同，实际都是 PCM WAV。这里只保存一份经过电平整理的参考音，保留完整的 15 秒语气、呼吸和停顿。仍有轻微伴奏，未做人声分离。

| 检查项 | 原录音 | 仓库参考音 |
| --- | --- | --- |
| 格式 | PCM 16 位，16 kHz，单声道 | PCM 16 位，16 kHz，单声道 |
| 时长 | 15.00 秒 | 15.00 秒 |
| 综合响度 | −21.42 LUFS | −16.06 LUFS |
| 真峰值 | −0.95 dBTP | −2.13 dBTP |

## 选一种语气

```bash
python3 scripts/run_demo.py --voice wenyu --text examples/explain.txt
python3 scripts/run_demo.py --voice wenyu --style soft --text examples/explain.txt
```

默认 `explain` 为日常讲解，`soft` 为轻声、连贯的近距离表达。指令见[音色档案](profile.json)。上面两条命令只做本地预检。第一次试音建议用同一段文字对比语速与停顿。需要在线生成时，请按[命令说明](../../docs/commands.md#生成与续跑)确认本次用途和去向。

## 怎样复做这份参考音

直接用库里的 WAV 即可，不要再做一遍归一。若从相同的原录音重做，先做 70 Hz 高通，再按这段录音的峰值采用 6.3 dB 增益和限幅。下面的增益只适用于这个原件。导出时移除来源标签，保留原长度和采样率。

```bash
ffmpeg -n -i private/wenyu-source.wav -map_metadata -1 \
  -af "highpass=f=70,aresample=192000,volume=6.3dB,alimiter=limit=0.78:attack=5:release=60:level=0:latency=1" \
  -ar 16000 -ac 1 -c:a pcm_s16le private/wenyu-reference.wav
python3 scripts/voice.py inspect private/wenyu-reference.wav --profile ref
```

## 如果需要重新录音

找一间安静、回声小的房间。用平时讲话的音量和节奏，距离麦克风约一掌，稍微偏开正前方，录两遍同一段。不要加伴奏、变声或混响。留完整句首和尾音，从中选约 10 至 15 秒连续讲话。

> 你好，今天我们一起把这件事理清楚。先看最重要的一步，剩下的不用着急，我会慢慢讲给你听。

将新录音放在 `private/wenyu-source.wav`。若超过 15 秒，用 `--cut 起秒:止秒` 选句。保留原始文件和新参考音。

```bash
python3 scripts/voice.py reference private/wenyu-source.wav private/wenyu-reference.wav
python3 scripts/run_demo.py --voice wenyu --ref private/wenyu-reference.wav --text examples/explain.txt
```

默认 `explain` 为自然讲解，`--style soft` 为连贯轻声。先听两版同稿试听，重点检查字头有无敲麦声、停顿和语气。补录是一份新参考音，确认后另记版本。以上命令不会上传。
