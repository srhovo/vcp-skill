# Fish Audio 方案（主方案，2026-12-30 实测）

结论：Fish Audio 作为中文克隆配音的**主方案**，原 VoxCPM 演示方案降为**替补**（Fish 不可用、需本地/离线或特殊表演型长音频时再用）。

## 为什么
- 快：s2.1-pro-free 生成 4.7 秒台词约 **1.7 秒**（VoxCPM 演示队列通常 1–3 分钟）。
- 免费：s2.1-pro-free 与 s3-pro-free 均免费生成；s3-pro 为付费模型，需单独充值 API credit（与订阅额度分开）。
- 效果好：s3-pro-free 音质更好，适合不赶时间的高质量生成；日常快速对话用 s2.1-pro-free。
- 声线可复用：参考音建一次私有声线模型，之后只传 reference_id，不必每次上传参考音。

## 模型选择
| 场景 | 模型 | 实测耗时 | 费用 |
|---|---|---|---|
| 日常对话、快速试听 | s2.1-pro-free | 约 1.7 秒/句 | 免费 |
| 高质量、不在乎时间 | s3-pro-free | 约 48–50 秒/句（免费限速排队） | 免费 |
| 付费高质量 | s3-pro | — | 需 API credit |

## 流程
1. 注册 https://fish.audio/auth/signup，在 https://fish.audio/app/api-keys 创建 API Key（Scoped 勾 tts:write、models:write 即可；密钥只显示一次）。
2. 建声线（一次）：`POST https://api.fish.audio/model`，multipart 表单 `type=tts`、`title=<声线名>`、`train_mode=fast`、`visibility=private`、`voices=@参考音.wav`（10–30 秒单人清晰语音最佳）。返回的 `_id` 即 `reference_id`，`state=trained` 即可用。
3. 生成：`POST https://api.fish.audio/v1/tts`，请求头 `Authorization: Bearer <API Key>`、`model: s2.1-pro-free`（模型名在请求头，不在请求体）；JSON 体 `{"text": "...", "reference_id": "<声线id>", "format": "mp3", "prosody": {"speed": 1.0, "volume": 0}}`，响应即音频字节。
4. 验密钥：`GET https://api.fish.audio/apikey/self`。

## 已建声线
- 时忆栀·凝冰：用时忆栀 10.5 秒参考音建成（私有），2026-12-30 实测出声；reference_id 与 API Key 保存在私有仓库 key-skill，不写进本公开仓库。
- Yu·温御演示配音：用已授权公开视频开头 20.4 秒参考音建成（私有），2027-01-02 实测出声并完成 90.5 秒演示视频整轨（20 段逐段 s3-pro-free 生成，含金额试听先行确认）。档案见 voices/yu/，案例见 docs/case-ccm01-demo.md。
- 默认参数：语速 1.00、音量 0dB、表现力 0.70；情绪可用标签（温柔/耳边低语/轻声/轻笑等）。

## 注意
- API Key 不要提交到公开仓库；本仓库只记方法，不记密钥。
- 免费模型名与限速会变，调用前以 https://docs.fish.audio 为准；402 表示付费模型无 credit，换 free 模型或充值。
- 替补方案（VoxCPM）见 SKILL.md 与 docs/handbook.md，参数与验收标准不变。
