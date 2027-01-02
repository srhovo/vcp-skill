# VoxCPM 中文配音工作手册

从一段授权录音或带配乐的视频，到一条可以对画面的中文旁白。这里保留用过的参数、踩过的坑和本地检查工具，方便下次换稿时只重做需要改的部分。

[Fish Audio 主方案](docs/fish-audio.md) · [给 AI 的执行步骤](SKILL.md) · [完整经验与案例](docs/handbook.md) · [命令和故障处理](docs/commands.md) · [试读稿](examples/pilot.txt) · [任务记录模板](examples/record.md)

## 下次直接复制给 AI

> 请按 https://github.com/srhovo/vcp-skill 的 SKILL.md 工作。使用时忆栀的教程配方和仓库内的参考音。先检查样本和我的文稿。显示文案保持原样，另写口播稿，处理数字、人名和公式。先做 20 至 30 秒试读，听过再批量。交付 48 kHz 单声道 WAV、响度和真峰值记录。有视频时核对首尾各 10 秒和中间转场。没有本次上传许可时只做本地步骤。

要用温御时，把提示中的「时忆栀的教程配方」换成「温御的讲解配方」或「温御的轻声配方」。能读取仓库文件的 AI 可直接取得两份参考音。若对方无法下载 GitHub 文件，把下面的 WAV 和文稿一起发给它。使用其他声音时请提供对应的授权参考音。想复用上次的语气，再附上次定版的控制指令和一小段满意成品。网页里的这段提示本身不代表你同意上传音频。

## 选一个音色

| 音色 | 当前可用的内容 | 下一步 |
| --- | --- | --- |
| [时忆栀](voices/shiyizhi/README.md) | [10.50 秒参考音 WAV](https://raw.githubusercontent.com/srhovo/vcp-skill/main/voices/shiyizhi/reference.wav)、原句、五个切点、教程与文艺旁白指令 | 传入 `--voice shiyizhi` 即可读取样本和默认指令 |
| [温御](voices/wenyu/README.md) | [15 秒参考音 WAV](https://raw.githubusercontent.com/srhovo/vcp-skill/main/voices/wenyu/reference.wav)、讲解与轻声指令、补录说明 | 传入 `--voice wenyu` 使用讲解，追加 `--style soft` 切换轻声 |
| [Yu·温御演示配音](voices/yu/README.md) | [20.4 秒参考音 WAV](https://raw.githubusercontent.com/srhovo/vcp-skill/main/voices/yu/reference.wav)、验收试听样本、演示口播指令 | Fish 私有声线，s3-pro-free 整轨，案例见 docs/case-ccm01-demo.md |

## 哪些文件值得留下

| 文件 | 下次的用途 | 放在哪里 |
| --- | --- | --- |
| 实际送入模型的 5 至 15 秒参考音 | 换稿时直接复用音色，省去重新选句和处理 | 个人样本私存，工作时放在 `private/reference.wav` |
| 参考音原句、截取时间、预处理参数 | 查发音，复做同一份样本 | 私存，见[记录模板](examples/record.md) |
| 满意成品的 10 至 20 秒片段 | A/B 对照语气、语速和停顿 | 私存，单独标为试听基准 |
| 口播稿、控制指令、模型和版本、处理链 | 只换一项做对比，检查效果为什么变了 | 通用规则留在仓库，实际项目记录私存 |
| 源录音或视频 | 以后有必要换句子或重做人声分离时再用 | 按授权留在原处即可 |

参考音比整轨短，也更容易复用。反复把合成成品当成下一轮参考，会让人难以分辨偏差来自原声还是上一次合成。相同样本和参数也不能保证逐次生成完全相同。

## 三步开始

请准备 Python 3.10 以上、FFmpeg 和 ffprobe。使用在线演示时还需 curl。所有命令都在仓库根目录运行，不需要安装 Python 第三方包。

1. 使用内置音色可直接跳到第 2 步。使用个人声音时，将已处理过的参考音放在 `private/reference.wav`。如果只有原录音，先按[参考音制作](docs/commands.md#制作参考音)提取。
2. 运行本地检查，确认采样率、响度和文稿长度。
3. 按[配音与验收](docs/commands.md#生成与续跑)生成试读、听检和处理。本地预检不会上传任何内容。在线生成会把本次参考音、口播稿和控制指令发送给指定服务。

```bash
python3 scripts/voice.py inspect voices/shiyizhi/reference.wav --profile ref
python3 scripts/run_demo.py --voice shiyizhi --text examples/pilot.txt
python3 scripts/run_demo.py --voice wenyu --text examples/explain.txt
```

以上命令都不会联网。使用自带文件时，按[命令说明](docs/commands.md)替换为本地路径。在线演示的地址是 [OpenBMB VoxCPM Demo](https://huggingface.co/spaces/openbmb/VoxCPM-Demo)。只有确认本次允许把这些内容交给该服务后，才加 `--allow-upload`。

## 从这次教程里学到的事

录音和画面总长同为约 350.458 秒，第二分钟仍有一句话落到了下一屏。把「记得带上百分号」移回填写 50% 的画面，再讲 90 加 45 等于 135，观众才跟得上。优先复查数字、按钮操作和转场，比单看总时长更可靠。

[听第 2 分 03 秒](https://cdn.jsdmirror.com/gh/srhovo/tutorialvideo@d93820ef9e7b0ce223070d4b11d67f18437d033a/video.mp4#t=123.208) · [查看字幕](https://github.com/srhovo/tutorialvideo/blob/d93820ef9e7b0ce223070d4b11d67f18437d033a/captions.srt)

公开示例用于核对操作与配音节奏。仓库只收录两份获准公开的参考音，均经过电平整理。其他录音默认排除，授权记录、未发布文稿和个人资料也请放在 `private/` 下。
