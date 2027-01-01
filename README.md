<h1 align="center">MedDesk</h1>
<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>
<p align="center"><strong>在 Windows 桌面上看图、追问画面变化，用鼠标指出目标。</strong></p>

<p align="center">
  <img alt="平台 Windows x64" src="https://img.shields.io/badge/Windows-x64-0078D4.svg">
  <a href="DeskDive-0.5.1/README.md"><img alt="DeskDive 0.5.1" src="https://img.shields.io/badge/DeskDive-0.5.1-475569.svg"></a>
  <img alt="MedGemma 2" src="https://img.shields.io/badge/MedGemma-2-00897B.svg">
  <a href="native/HUD.md"><img alt="语音识别 SenseVoice" src="https://img.shields.io/badge/ASR-SenseVoice-6366F1.svg"></a>
  <a href="native/HUD.md"><img alt="语音合成 CosyVoice" src="https://img.shields.io/badge/TTS-CosyVoice-B45309.svg"></a>
</p>

<p align="center">
  <a href="docs/INSTALL.md">安装部署</a> · <a href="native/HUD.md">HUD 与语音</a> · <a href="eval/README.md">模型评测</a> · <a href="docs/VERIFY.md">发布检查</a>
</p>

MedDesk 把 DeskDive 原生 HUD 与远端 MedGemma 2 连接起来。打开一张图片或播放视频，在屏幕顶部输入问题，也可以用 SenseVoice 语音提问，听取 CosyVoice 播报。

> [!IMPORTANT]
> 提问时，截图或短视频会经 SSH 发送到你配置的服务器。单帧可能包含整个屏幕。开启语音后还会发送语音片段。请先关闭含有患者信息、凭据或其他敏感内容的窗口。医学图像功能仅供研究，回答和定位都可能出错。

> 请仅使用合成或已获授权且充分去标识化的材料。请谨慎使用，并由专业人员复核结果。模型可能漏检、误判或指偏。语音识别也可能将环境声当成指令。

## 黄斑水肿 OCT 定位示意

![指针移至 OCT 中央偏右的大囊样暗区](docs/demo.gif)

[原图](docs/synthetic-oct.png)为合成教学示例，不含患者资料。MedGemma 单独读图，返回的点位于图宽的 58.8%、图高的 46.6% 处，原点在左上角。[回放脚本](tools/render_demo.py)绘制界面和指针轨迹，客户端不会读取演示坐标。单张示例无法衡量临床准确率。

## 试试这些问题

| 场景 | 可以这样问 | MedDesk 如何处理 |
| --- | --- | --- |
| 静止读图 | “这张图里有哪些结构？” | 读取当前画面，连续提问时重新校验静止区域。 |
| 观察变化 | “刚才蓝色圆点往哪个方向移动？” | 检测到持续变化时，发送最多两秒的前台窗口视频。 |
| 指示目标 | “用鼠标指出圆心，并简短说明。” | 使用当前单帧，移动前复核画面。目标变化时可能取消移动。 |

动态模式在本机内存中最多保留 8 帧，每秒采样 4 次。窗口被遮挡、历史不足、使用多显示器或缺少编码器时，自动使用单帧。想只分析眼前的画面，可以在问题中加上“只看当前帧”。

## 快速开始

已经配置好客户端和服务器时，双击以下入口即可。

| 入口 | 用途 |
| --- | --- |
| [image-bar.vbs](image-bar.vbs) | 打开文字 HUD，支持鼠标指示，禁用点击和打字。 |
| [voice-bar.vbs](voice-bar.vbs) | 手动开启麦克风，选择耳机或扬声器模式。 |
| [deskdive-stop.cmd](deskdive-stop.cmd) | 停止项目会话和 SSH 隧道。 |

### 从源码部署

请按照[安装与部署指南](docs/INSTALL.md)准备模型服务器、SSH 和 Windows 工具链。首次安装在项目根目录运行以下命令。

```powershell
.\tools\install.ps1
.\tools\check-install.ps1
Copy-Item server.example.txt server.local.txt
```

将 `server.local.txt` 改为自己的 `用户名@主机`。先用文字模式测试。耳机模式控制插话策略，收音设备仍取 Windows 默认输入。暂停后点击「继续」，停止后台后用对应的启动器重新启动。

按住左侧波形或状态文字即可拖动浮条，编辑时拖动左侧六点手柄。文字与语音模式共用上次的位置。详见[自由摆放 HUD](native/HUD.md#自由摆放-hud)。

浮条就绪时点击铅笔旁的麦克风，确认后选择耳机或外放。变为薄荷绿色后即可说话。再次点击切回文字模式。切换会短暂重启 HUD，保留原位置。

## 项目来源与致谢

MedDesk 是 Latent42 维护的独立研究项目。桌面交互建立在 [DeskDive 0.5.1](https://github.com/lymvista/DeskDive/tree/v0.5.1) 上。感谢 DeskDive 贡献者提供原生浮条、屏幕采集与操作控制。我们扩展了浮条问答和拖动、Windows 画面采集、视频分流、语音切换及指针复核。

感谢 Google 的 [MedGemma 2](https://huggingface.co/google/medgemma-2-26B-A4B-it)、[llama.cpp](https://github.com/ggml-org/llama.cpp)、[FFmpeg](https://ffmpeg.org/)、[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 和阿里巴巴 FunAudioLLM 团队的 [SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) 与 [CosyVoice](https://github.com/QwenAudio/CosyVoice)。感谢[眼底数据集的贡献者](eval/DATA_USE.md)。

本项目与同名医疗服务、上游项目及模型提供方均无官方隶属或背书关系。请勿将输出用于自动医疗决策或代替专业判断。

## 授权与边界

除单独标注的文件外，MedDesk 原创代码使用 [MIT](LICENSE)。[语音服务适配](native/voice/service.py) 使用 [Apache-2.0](LICENSES/Apache-2.0.txt)。上游代码和模型各自适用其许可，详见[版权与来源清单](THIRD_PARTY.md)和[发布核对记录](docs/PROVENANCE.md)。仓库不提供模型权重、患者影像、应用程序或托管推理接口。

## 测试与开发

- [静止与切图测试](native/capture_check.py) 在本地全屏显示色块，检查读取、刷新及空闲恢复。
- [动态分流测试](native/motion_check.py) 使用合成画面验证原生 HUD 与服务器的问答流程。
- [视频推理评测](eval/video_probe.py) 对比 MP4 与编号多帧输入的顺序识别、延迟和显存。

<details>
<summary>早期客户端、中文面板与调试命令</summary>

## 早期客户端和调试入口

双击 `start.cmd`，等待显示“就绪”后输入文字指令。输入 `quit` 或连按两次 Esc 退出。正常退出时脚本会关闭自己创建的 SSH 隧道。请勿直接关闭终端窗口。

在项目目录打开 PowerShell 可运行以下命令。

```powershell
.\start.cmd -TestOnly
.\start.cmd
```

第一条检查模型列表、算术、合成图片识别、桌面自检和文字会话启动退出。DeskDive 的 provider test 不传凭据，返回 401 属于预期行为。带凭据的模型测试应先返回 42 和 Blue。第二条启动交互会话。

### 运行条件

- 使用本机已有的 SSH 密钥连接服务器。若提示认证失败，检查 `server.local.txt` 中的服务器地址和 SSH 默认密钥。隧道使用独立配置，以免重复建立 7897 反向转发。
- 远程项目的 llama-server 需监听 127.0.0.1 的 8000 端口。本机 18000 端口需空闲。模型密钥运行时从远端读取，配置文件仅记录环境变量名。
- `settings.toml` 指定 Brain 为 medgemma-2。文字模式关闭麦克风和音频播放，仍具备桌面截图和操作能力。使用脱敏测试窗口，避免在真实业务界面试运行。
- `desktop/DeskDive` 保存 v0.5.1。缺少程序或配置时运行 `.\start.cmd -Setup -TestOnly`，脚本会使用本地安装包或从官方 GitHub 下载并校验，保留已有配置。
### 中文桌面面板

双击 `panel.cmd` 启动。它复用同一条 SSH 连接方案和 MedGemma 模型，独立使用 Windows 单窗口捕获及输入接口。原版 DeskDive 文字模式仍由 `start.cmd` 启动，原版终端控制台可用 `.\start.cmd -Console` 打开。请一次只启动一个客户端，避免端口冲突。

1. 点击“练习窗”打开两分钟的本地示例，或选取未最小化的目标窗口。面板默认置顶，可以拖动和调整大小。预览每约 450 毫秒刷新一次。
2. 点击“解读画面”发送一帧，或启用“连续解读”。连续模式只读，首次分析后在画面变化且上次请求完成至少三秒后再发送。细小变化可能被忽略。停止后会丢弃在途响应，已发出的请求无法撤回。
3. 输入“点击白色输入框的中心”后点“发送”。检查冻结画面的红圈，必要时点预览修正位置，再点“确认执行”。也可以选择单击、双击、右击、滚动并直接点预览。
4. 清空指令栏，填写要输入的内容，点“输入上方文字”再确认。选择 Enter，点“按键”再确认。每次确认只执行一个动作。输入发往目标窗口恢复前台后的焦点，请先检查光标所在位置。最多 200 个可打印字符。
5. 按 Esc 或点“停止 / 取消”取消建议并关闭连续解读。关闭面板可结束客户端和隧道。

### 边界和测试

- 预览只在本机生成，不保存截图。发送问题、动作指令或开启解读时，选定窗口客户区的图像会经 SSH 发送到项目服务器。请避开患者信息、凭据和敏感页面。面板不对窗口内容做脱敏。
- 操作前检查窗口身份、前台状态、画面差异及指针遮挡。检查不能保证焦点或识别准确。无法获取图像的 GPU 窗口、提升权限的程序、弹出菜单和多窗口任务可能不适用。模型坐标仅为建议。
- 本机使用 Python 3.13 和 `requirements-windows.txt` 中的依赖。复测用 `.\start.cmd -DemoTest` 和 `.\start.cmd -PanelTest`，会在临时练习窗口实际移动鼠标、点击并输入文字，测试期间请勿操作键鼠。无需连接服务器的界面测试可用 `python test_panel.py`。

</details>
