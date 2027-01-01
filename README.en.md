<h1 align="center">MedDesk</h1>
<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>
<p align="center">Ask about an image, follow changes on screen and point to a region on Windows.</p>
<p align="center">
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-0078D4.svg">
  <img alt="DeskDive 0.5.1" src="https://img.shields.io/badge/DeskDive-0.5.1-475569.svg">
  <img alt="MedGemma 2" src="https://img.shields.io/badge/MedGemma-2-00897B.svg">
  <img alt="SenseVoice" src="https://img.shields.io/badge/ASR-SenseVoice-6366F1.svg">
  <img alt="CosyVoice" src="https://img.shields.io/badge/TTS-CosyVoice-B45309.svg">
</p>

MedDesk connects a modified DeskDive HUD to a MedGemma server you operate. Ask a question in the top bar or enable Mandarin speech recognition and playback. The client can move the pointer to a proposed location.

> [!WARNING]
> For research only. Use with caution and have a qualified professional review the results. The model may miss a finding, misclassify an image or point to the wrong location. Use synthetic or authorized, de-identified material. Close sensitive windows before starting. A full screenshot or a short clip goes to your server over SSH when you ask a question. Voice mode also sends detected speech. Ambient speech can trigger requests.

## Pointing at a cystoid space

![Pointer moving to a dark space just right of center in an illustrative macular OCT](docs/demo.gif)

The [synthetic OCT](docs/synthetic-oct.png) contains no patient data. A direct model request returned a point 58.8% across and 46.6% down. The [animation](tools/render_demo.py) replays that point on an illustrated interface. It does not measure live HUD latency or clinical performance.

## Install and run

1. Follow the [setup guide](docs/INSTALL.md) for Windows x64, Rust, OpenSSH and a Linux host running a multimodal llama-server. Provide the weights separately. Use the alias `medgemma-2` on the server.
2. In PowerShell at the repository root, run the commands below in a fresh checkout. Set the local file to your SSH destination, e.g. `user@host`. Keep this file private.

```powershell
.\tools\install.ps1
.\tools\check-install.ps1
Copy-Item server.example.txt server.local.txt
```

3. Open [image-bar.vbs](image-bar.vbs) for text. Try “What changed?” or “Point to the largest dark space.” The regular HUD profile denies clicking and typing. It rechecks the screen before moving the pointer.
4. With the speech service installed, [voice-bar.vbs](voice-bar.vbs) asks for consent. Headset mode allows interruption. Speaker mode suppresses ordinary recognition during playback. Set the microphone in Windows first. The supplied speech profile is configured for Chinese.
5. Resume a paused session from the HUD. Open the text launcher to leave voice mode. Use [deskdive-stop.cmd](deskdive-stop.cmd) to stop the project session and tunnels.

Drag the waveform or status label to position the HUD within the current display. When editing, drag the six-dot grip. Text and voice modes share the last position.

When idle, click the microphone next to the pencil. Confirm and choose headphones or speakers. Mint green indicates listening. Click again to return to text. The HUD restarts briefly and restores its position.

## What goes to the server

The motion buffer keeps up to eight foreground-window samples in memory, four per second. Sustained changes can trigger an MP4 on a question. Still scenes, pointing requests, multiple displays and missing encoders use a current JPEG. Keep other windows clear of sensitive content even during video use. The model does not analyze a continuous background feed.

## Acknowledgments

MedDesk is an independent research project maintained by Latent42. We thank the [DeskDive 0.5.1 contributors](https://github.com/lymvista/DeskDive/tree/v0.5.1) for the native HUD, capture and desktop controls. MedDesk extends the HUD, Windows capture, motion routing, speech switching and pointer checks.

Thanks to Google for [MedGemma 2](https://huggingface.co/google/medgemma-2-26B-A4B-it), the [llama.cpp](https://github.com/ggml-org/llama.cpp), [FFmpeg](https://ffmpeg.org/) and [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) communities, Alibaba's FunAudioLLM team for [SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) and [CosyVoice](https://github.com/QwenAudio/CosyVoice), and the [dataset contributors](eval/DATA_USE.md).

No affiliation with or endorsement by similarly named healthcare services, upstream projects or model providers is implied. Do not automate medical decisions or substitute model output for professional judgment.

## Evidence and attribution

- [Build and test notes](docs/VERIFY.md) and [HUD behavior](native/HUD.md).
- [Evaluation methods](eval/README.md), [aggregate metrics](eval/summary.csv) and [ROC plot](eval/roc.png). The glaucoma evaluation uses fundus photos. It does not evaluate macular OCT pointing.
- Original MedDesk code defaults to [MIT](LICENSE). The [speech adapter](native/voice/service.py) uses [Apache-2.0](LICENSES/Apache-2.0.txt). See the [third-party notices](THIRD_PARTY.md) and [source review](docs/PROVENANCE.md). No weights, patient images, application binaries or hosted inference access are supplied.
