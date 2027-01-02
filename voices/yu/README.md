# Yu · 温御演示配音

[下载 20.4 秒参考音](https://raw.githubusercontent.com/srhovo/vcp-skill/main/voices/yu/reference.wav) · [文件页](reference.wav) · [参数与校验值](profile.json) · [验收试听样本](sample-pilot.mp3)

来源：X @jiuli0807「匿名回答第二期」视频（约 3 分 48 秒手机录屏，逐条回答匿名提问）。Murphy 于 2027-01-02 确认是本人/已授权声音，指定用于「下雪老板扣卡管理系统」演示视频。取开头 0:00–0:20.4 连续讲话段（「哈喽大家好，我是 Yu……」），单声道 44.1kHz，响度整理后约 −19.89 LUFS、真峰值 −1.51 dBTP。人声干净、无明显背景音乐，不需要人声分离；另备一段 11.8 秒备选参考（未入库）。

声音特点：偏低的年轻女声（少御向），聊天式口语带自然停顿和语气词，亲和力强，适合产品演示口播，不适合硬广式播报。

## Fish Audio 用法
- 用本参考音建私有声线（`train_mode=fast`、`visibility=private`），已实测 `state=trained` 可用；reference_id 与 API Key 不进本公开仓库。
- 高质量生成用 **s3-pro-free**（免费，单段约 50–75 秒排队）；日常快速用 s2.1-pro-free。Murphy 明确要求演示成片全程用免费高音质版，不要中途切快速版。
- 参数：语速 1.00、音量 0dB。生成后套 A 版去爆破处理，统一响度约 −16 至 −18 LUFS。

## 验收样本
`sample-pilot.mp3`（15.54 秒，s3-pro-free）：含金额数字的四句演示口播，Murphy 听后确认可以，整轨 20 段按此逐段生成。完整案例见 [docs/case-ccm01-demo.md](../../docs/case-ccm01-demo.md)。
