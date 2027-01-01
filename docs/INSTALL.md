# MedDesk 安装与部署 · Setup

[中文](../README.md) · [English](../README.en.md) · [验证记录](VERIFY.md)

最低可用路径是 Windows 文字 HUD 加一台通过 SSH 访问的模型服务器。语音和动态视频分别可选。以下命令假定已经取得有权使用的模型及依赖，先阅读[第三方声明](../THIRD_PARTY.md)。请在空目录中安装，保留已有环境。

## 1. Windows client · 编译客户端

使用 Windows x64 交互式桌面、PowerShell 7、Windows PowerShell、Windows Script Host、OpenSSH Client 和 Rust 2024 工具链。清单要求 Rust ≥1.89，测试使用 1.101.0、Windows GNU 和 MinGW-w64。选择与 Rust 目标匹配的 C/C++ 编译器及链接器。首次构建需能下载 Cargo.lock 中的依赖。若系统限制脚本或可执行文件，使用管理员认可的运行环境和签名流程，不要关闭安全策略。

From a fresh checkout, run in PowerShell 7 with a Windows x64 Rust toolchain, matching C/C++ linker, OpenSSH, Windows Script Host and Windows PowerShell available.

```powershell
rustc -Vv
cargo --version
ssh -V
.\tools\install.ps1
.\tools\check-install.ps1
Copy-Item server.example.txt server.local.txt
notepad server.local.txt
```

安装器按锁文件构建，检查版本、复制并核对程序，再创建 `native/hud.enabled`。如果 Cargo 已配置完整缓存或 vendor，可加 `-Offline`。不需要再次应用补丁或运行旧版升级脚本。已有客户端时安装器会退出，防止覆盖。

Set `server.local.txt` to one line such as `researcher@lab.example.org`. Replace this example. The SSH user must have a home under `/home/USERNAME`. Verify the host fingerprint independently and configure key authentication first. The launcher uses `-F NUL` for forwarding, so use a real host reachable on port 22 and a default key or SSH agent. Never commit local credentials.

```powershell
$server = (Get-Content server.local.txt -Raw).Trim()
ssh -F NUL -o BatchMode=yes $server 'echo ok'
```

## 2. Linux inference · 模型服务

Use a multimodal [llama-server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) with a compatible model and projector. Bind to loopback. Use a dedicated account. The path below matches the launcher's existing SSH convention.

下列命令在服务器运行。将自行取得且与构建匹配的两个模型文件放在示例位置或替换变量。服务器需有足够的内存或显存。初次创建密钥时不要覆盖已有文件。预先部署好 `llama-server`，示例在前台启动，长期运行请由自己的服务管理器托管。

```bash
set -eu
umask 077
mkdir -p "$HOME/medgemma-skydive"
cd "$HOME/medgemma-skydive"
if [ ! -e .api-key ]; then openssl rand -hex 32 > .api-key; fi
test -s .api-key
chmod 600 .api-key
MODEL="$PWD/models/medgemma.gguf"
PROJECTOR="$PWD/models/mmproj.gguf"
test -r "$MODEL" && test -r "$PROJECTOR"
./build/bin/llama-server -m "$MODEL" --mmproj "$PROJECTOR" \
  --alias medgemma-2 --host 127.0.0.1 --port 8000 --api-key-file "$PWD/.api-key"
```

The client forwards local port 18001 to server port 8000. For MP4 use a build whose help lists `--video-ffmpeg-dir` and `--video-fps`. Add `--video-ffmpeg-dir /absolute/path/to/tools --video-fps 4` to the server command, pointing at a directory with executable `ffmpeg` and `ffprobe`.

Windows 动态模式还需单屏和本地编码器。将可信的 Windows x64 imageio-ffmpeg 9.0.2 对应二进制放在 `desktop/DeskDive-HUD/ffmpeg.exe`，用 `Get-FileHash` 与 [启动脚本](../native/direct.ps1)中的 SHA-256 比较。校验不符时保留单帧模式。先启动 [image-bar.vbs](../image-bar.vbs)，显示无敏感内容的测试图，确认能收到文字回复。推理失败时检查模型别名、端口、SSH 以及服务日志。

## 3. Optional Mandarin speech · 可选语音

The service expects Python 3.10, a compatible PyTorch build, a user systemd manager and a private Unix socket. Use a fresh environment. Download the components below separately. Do not run untrusted Python modules, YAML model definitions or model checkpoints.

在 Windows 项目根目录将下列文件复制到新服务器账号。升级已有服务器时先备份，避免覆盖现有服务。

```powershell
ssh $server 'umask 077; mkdir -p ~/medgemma-skydive/voice'
scp native/voice/service.py native/voice/spoken.py native/voice/requirements-server.txt native/voice/deskdive-voice.service "${server}:medgemma-skydive/voice/"
scp LICENSE NOTICE LICENSES/Apache-2.0.txt "${server}:medgemma-skydive/voice/"
```

在 Linux 端准备运行环境。下例适用于已核对 GPU 驱动兼容性的 CUDA 12.1 环境。其他硬件请选用匹配的 PyTorch 软件包。

```bash
cd "$HOME/medgemma-skydive/voice"
umask 077
python3.10 -m venv venv
venv/bin/python -m pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu121
venv/bin/python -m pip install -r requirements-server.txt
venv/bin/python -m pip check
mkdir -p src weights ~/.config/systemd/user
```

Provide these paths from the [upstream sources](../THIRD_PARTY.md). The current deployment uses a compatible first-generation CosyVoice SFT implementation. Newer upstream revisions may require adapters. Keep the source licenses.

| 相对路径 | 所需内容 |
| --- | --- |
| `src/cosyvoice/` | CosyVoice Python 包，含 `cli/model.py` 的 `CosyVoiceModel` |
| `src/matcha/`、`src/whisper/` | 匹配的 Matcha-TTS 包、Whisper tokenizer 及其 assets |
| `weights/` | [CosyVoice-300M-SFT](https://huggingface.co/FunAudioLLM/CosyVoice-300M-SFT) 中的 cosyvoice.yaml、llm.pt、flow.pt、hift.pt、spk2info.pt |
| `weights/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/` | [SenseVoice INT8](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models) 的 model.int8.onnx 和 tokens.txt，目录下只保留一套 SenseVoice 模型 |

```bash
PYTHONPATH="$PWD/src" venv/bin/python -c 'import service; print("imports OK")'
install -m 600 deskdive-voice.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user start deskdive-voice.service
systemctl --user is-active deskdive-voice.service
# Wait for model warm-up, then check the socket.
curl --fail --unix-socket "$PWD/speech.sock" http://localhost/health
```

Expected names are `SenseVoiceSmall` and `CosyVoice-300M-SFT`. Local port 18002 is forwarded to this socket. Keep your desktop session private, as local loopback clients may reach the forwarded endpoints.

双击 [voice-bar.vbs](../voice-bar.vbs)，同意采集后选择耳机或外放。耳机模式允许插话，**不会切换 Windows 输入设备**。请先在系统声音设置选择麦克风。用 [image-bar.vbs](../image-bar.vbs) 返回文字模式，用 [deskdive-stop.cmd](../deskdive-stop.cmd) 停止后台和隧道。远端常驻服务需单独管理。

## 4. Checks · 复测

- 单帧自检和动态场景见 [HUD 说明](../native/HUD.md)。桌面测试可能启动实际采集或移动鼠标，请先清空敏感窗口。
- 语音隧道就绪后，可在安装了 numpy、scipy、requests 的 Windows Python 中运行 `python -X utf8 native/voice/check.py`。测试程序仅用合成语音，生成的 WAV 已排除出 Git。已开启的独立 HUD 仍会监听。
- Recreate the illustrated GIF with Python, Pillow, Windows Microsoft YaHei fonts and `python tools/render_demo.py`. This script uses only the included synthetic example.
- See [verification scope](VERIFY.md) for which components were built fresh and which were reused.
