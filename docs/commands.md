# 操作与故障处理

[首页](../README.md) · [配音经验](handbook.md) · [AI 操作步骤](../SKILL.md)

以下命令用 Python 3 和 FFmpeg，示例按 Bash 编写。可先运行 `python3 --version`、`ffmpeg -version`、`ffprobe -version` 和 `curl --version`。Windows 上可将 `python3` 换成 `py -3`，把多行命令合成一行。FFmpeg 需包含 `adeclick` 和 `loudnorm`。

## 直接使用仓库中的样本

```bash
python3 scripts/run_demo.py --voice shiyizhi --text examples/pilot.txt
python3 scripts/run_demo.py --voice shiyizhi --style narration --text examples/narration.txt
python3 scripts/run_demo.py --voice wenyu --text examples/explain.txt
python3 scripts/run_demo.py --voice wenyu --style soft --text examples/explain.txt
```

四条命令均为本地预检。确认有权上传后，在选中的一条末尾追加 `--allow-upload`。内置样本会先核对 SHA-256。指定 `--ref` 时始终使用指定文件，仍可用 `--voice` 选择对应指令。`--style` 与自定义 `--control` 二选一。

## 制作参考音

把媒体放在本地 `private/` 目录。若手上已有定版参考音，只做检查，避免重复处理。

```bash
python3 scripts/voice.py inspect private/reference.wav --profile ref
```

只有原始短录音时，先处理一次。若有现成干声优先试用，并留原件做对比。

```bash
python3 scripts/voice.py reference private/source.wav private/reference.wav
```

长视频先找完整句子，用起止秒数截取。以下五段来自一次实测，其他视频需要按其原声重选。

```bash
python3 scripts/voice.py reference private/source.mp4 private/reference.wav \
  --cut 4.05:5.95 --cut 12.20:14.25 --cut 15.20:16.90 \
  --cut 45.20:47.25 --cut 48.15:50.95
```

脚本先转成 16 kHz 单声道，再按顺序拼接，做 70 Hz 高通和约 −16 LUFS 归一。不会执行人声分离。实际电平需看输出测量值。

## 生成与续跑

```bash
python3 scripts/run_demo.py --ref private/reference.wav --text examples/pilot.txt
```

默认只在本机读取文稿和参考音。每个 UTF-8 文本文件使用 1 到 250 字。先检查口播稿里的数字和停顿。**仅当你有权把本次参考音、文稿和控制指令交给 OpenBMB 演示站点时**，才执行下面这条带上传参数的命令。

```bash
python3 scripts/run_demo.py --ref private/reference.wav --text examples/pilot.txt \
  --control '自然、温柔、清楚，普通话标准，教程讲解感，语速适中，句间停顿短而自然，不要一字一顿，音量正常，不要背景音乐，数字读准确' \
  --out private/pilot --allow-upload
```

- `--text` 可接多个文件，如 `--text private/01.txt private/02.txt`。按输入顺序执行，每次运行只上传一次参考音。长稿先获试读反馈再继续。
- 先核对站点的八个生成参数。参数次序不匹配会中止上传。队列返回 429 或 503 时每 15 秒再试，提交最多 20 次。后端明确返回忙碌时隔 90 秒重提，每条最多 30 轮。断线、格式错误或其他异常会停止，核对后再续跑。
- 返回的原始音频与同名 JSON 放在输出目录。文件名由任务内容决定。重复相同命令只复用校验一致的完整结果。服务在后台换模型时，或希望同稿重抽一次时，换一个输出目录。输出损坏时请保留问题文件并换目录。
- 实际服务排队速度和输出格式可能变化。脚本处理 MP3、WAV 和 FLAC。若已有其他工具生成的干净整轨，可直接验收，无须再连接在线演示。

## A 版处理与验收

把上一步输出的实际文件名换到下面第一条命令。已做过 A 版处理的成品无需再压缩。

```bash
python3 scripts/voice.py finish private/pilot/原始结果.mp3 private/final.wav
python3 scripts/voice.py inspect private/final.wav --profile final
ffmpeg -n -i private/final.wav -c:a libmp3lame -b:a 192k private/final.mp3
```

第三条仅在需要 MP3 时运行。每章先独立处理再拼接。脚本保留原件，拒绝覆盖已有文件。`voice.py` 返回 0 表示通过所选自动检查，2 表示需检查参数或输出警告，其他非零值表示处理失败。无预设的 `inspect` 仅测量。人工仍需核对相似度、吐字、语气、底乐、数字和接缝。

## 给已有视频核对整轨

```bash
python3 scripts/voice.py inspect private/track.wav --profile final --seconds 350.458
python3 scripts/check_cues.py private/captions.srt private/track.wav private/cues.csv
```

把目标秒数换成你的视频长度。第二条命令会把每条字幕、可填写的口播稿、开始和结束时间、句首尾低电平时长写进 CSV。按 20 毫秒窗口、−42 dBFS 门限检查，支持 `--threshold -38`。优先听「复听边界」行与前后一句。底乐和呼吸会影响门限，句子内部说错字也可能不触发警告。

如需将核准的整轨放进已有 MP4，先确认时长、章节和起点，再运行下面的示例。它只保留第一条视频流和新旁白，原文件的独立字幕、其他音轨和附件不会保留。烧录在画面上的字幕会保留。

```bash
ffmpeg -n -i private/video.mp4 -i private/track.wav \
  -map 0:v:0 -map 1:a:0 -map_chapters 0 -map_metadata 0 \
  -c:v copy -c:a aac -ar 48000 -ac 1 -b:a 96k \
  -metadata:s:a language=zho -movflags +faststart private/new.mp4
ffmpeg -v error -xerror -i private/new.mp4 -f null -
python3 scripts/voice.py inspect private/new.mp4
```

## 自检与排错

```bash
python3 -m unittest discover -s tests -v
```

测试用噪声和模拟服务响应，还会在本机核对仓库样本。无需联网或额外提供真人录音。它检查截音、A 版滤镜、接口参数、上传开关、退避重试、恢复进度和字幕时段。实际生成前仍需核对在线服务是否可用。

| 现象 | 优先动作 |
| --- | --- |
| 参考音有底乐 | 比较说话段和停顿段的电平差，再做原版与清理版试听 |
| 提示参考音不合格 | 看具体警告，确认时长、真峰值和采样率，保留原文件 |
| 爆破或咔哒声 | 检查是否已做 A 版。仍有问题时先重生成该句 |
| 音色变薄、发闷 | 回原声核对是否重复做了降噪和压缩 |
| 句子串到下一屏 | 回看相邻字幕与操作，优先在静音处移动句子 |
| 字数相近但时长异常 | 核对吞句、重复和错读，必要时单独重做该章 |
