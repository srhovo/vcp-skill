---
name: vcp-skill
description: 中文克隆配音：主方案 Fish Audio（s2.1-pro-free 日常快速、s3-pro-free 高质量），替补方案 VoxCPM。适用于时忆栀/温御/Yu声线、试读、旁白、教程配音、口播稿与整轨时序。适用于从带配乐视频选择参考音、复用时忆栀或温御参数、改写口播稿、处理爆破声、核对 SRT 与整轨时序。
---

# 中文配音执行步骤

## 0. 方案选择（先读）

- **主方案 Fish Audio**：见 [docs/fish-audio.md](docs/fish-audio.md)。日常快速用 s2.1-pro-free（约1.7秒/句，免费），高质量不赶时间用 s3-pro-free（约48–50秒/句，免费，音质更好）。时忆栀声线已建好，reference_id 与 API Key 在私有仓库 key-skill 取，不要写进公开仓库。
- **替补方案 VoxCPM**：Fish 不可用或需离线时，按下面第 1–4 节执行。

仓库根目录为命令工作目录。先读当前任务需要的一个音色档案和下面的短流程。详细参数与排错按需打开，避免每次重复加载整份手册。

## 1. 确定参考音和去向

- 指定时忆栀时，用 [时忆栀档案](voices/shiyizhi/profile.json) 和 [配套 WAV](voices/shiyizhi/reference.wav)。默认 `tutorial`，文艺旁白切换 `narration`。保留原有的非分离参考音作为对照。
- 指定温御时，读取[温御档案](voices/wenyu/profile.json)。使用[配套 WAV](voices/wenyu/reference.wav)，默认 `explain`，连贯轻声切换 `soft`。
- 指定 Yu（演示配音）时，读取[Yu 档案](voices/yu/profile.json)，使用[配套 WAV](voices/yu/reference.wav)，默认 `demo` 聊天式口播；Fish 生成全程 s3-pro-free，先做含金额试听确认再整轨。内置样本均已处理，直接以原文件作为参考音，不要相互替代。录屏配音全流程见 [docs/case-ccm01-demo.md](docs/case-ccm01-demo.md)。
- 新音色选择 5 至 15 秒稳定单人语音。带配乐先看[手册第 2 节](docs/handbook.md)，优先试最少处理的一版。
- 确认用户有权使用该声音。记录用途和本次允许的接收方。公开下载样本、历史同意和程序参数均不能代替本次上传许可。若尚未允许送至 OpenBMB 演示站点，只执行本地步骤，不上传参考音、文本或控制指令。不要自行切换服务。
- 将工作稿、录音、生成结果与授权记录放在 `private/` 下，不提交至公开 Git。

## 2. 先准备试读

保留原画面文案，另写 UTF-8 口播稿。金额、百分比、折扣、时刻和公式按[手册第 3 节](docs/handbook.md)改成自然读法。核对专名、计量单位、停顿和需要跟随的点击。先调整句子和标点，再改语气。

可控克隆使用 CFG 2.0、参考音降噪开、文本规范化关，参考文本提示留空。先跑本地预检。

```bash
python3 scripts/run_demo.py --voice shiyizhi --text examples/pilot.txt
python3 scripts/run_demo.py --voice wenyu --text examples/explain.txt
```

真实任务用项目试读稿替换示例。短文可提供两版同稿试听，一次只改一个因素。长文先试 20 至 30 秒，覆盖容易读错的字和一次操作。记录听检意见后再批量。具体命令见[操作说明](docs/commands.md)。

## 3. 逐章生成与核对

- 获准使用该演示服务后，才给对应命令添加 `--allow-upload`。一次按顺序处理多个文件，约 100 至 250 字一章。队列繁忙让脚本退避，保留可续跑的文件。失败时明确已完成的范围。
- 原始生成音频每章用 `scripts/voice.py finish` 做一次 A 版处理。已经定版的整轨直接测量，避免重复压缩。不要用之前的结果冒充新生成。
- 视频任务优先读现成字幕。用 `scripts/check_cues.py` 生成核对表，检查首尾各 10 秒、每章转场、按钮、数字和异常边界。先利用静音调整位置，必要时按[手册第 6 节](docs/handbook.md)微调，避免整体变速。
- 若只是换音轨且画面不变，复制原视频流，保留章节。复核成片音频编码、时长、实际播放与收尾。

## 4. 交付

交付 48 kHz 单声道 WAV，按需附 MP3 或视频。汇报时长、综合响度、真峰值、复听点和未完成事项。综合响度目标为 −18.5 至 −17 LUFS，真峰值不高于 −1.5 dBTP。人工确认音色相似度、字音、情绪和衔接后再标记定版。按[记录模板](examples/record.md)保存参考音、参数和选版依据。
