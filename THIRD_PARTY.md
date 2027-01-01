# Credits and license scope · 第三方声明

The root [MIT license](LICENSE) applies to original MedDesk code unless a file has its own terms. Retain the [NOTICE](NOTICE), existing copyright and license notices when sharing this tree. Model weights, third-party services, external datasets and binaries have separate terms.

根目录 MIT 许可证适用于未另行标注的 MedDesk 原创代码。保留上游版权与许可声明。模型、外部服务、数据集和可执行程序各自适用其原有条款。

## Included source · 随附源码

[DeskDive 0.5.1](https://github.com/lymvista/DeskDive) © 2026 DeskDive contributors. The upstream crate declares MIT OR Apache-2.0. MedDesk uses the MIT option. See [MIT](DeskDive-0.5.1/LICENSE-MIT), [Apache 2.0](DeskDive-0.5.1/LICENSE-APACHE), [NOTICE](DeskDive-0.5.1/NOTICE) and [third-party texts](DeskDive-0.5.1/THIRD_PARTY_LICENSES/).

MedDesk 修改了原生 HUD、问答与指针流程、Windows 采集、动态视频分流和音频播放。上游宣传图已省略。补丁 [hud.patch](native/hud.patch) 包含上游代码上下文，同样保留上游声明。此项目由独立维护者开发。

Modifications include the HUD, question and pointer flow, Windows capture, motion routing and audio playback. The patch includes upstream context. Promotional artwork is omitted. This is an independent project.

### CosyVoice integration · 语音适配

The interruptible worker in [service.py](native/voice/service.py) adapts the [CosyVoice model worker](https://github.com/QwenAudio/CosyVoice/blob/07e477519b8326c0469f2278ec89bad1de98bb8e/cosyvoice/cli/model.py), © 2024 Alibaba Inc, author Xiang Lyu. The adapter file is distributed under [Apache-2.0](LICENSES/Apache-2.0.txt). Keep its header, attribution and license with copies. MedDesk adds interruption, error handling and speech endpoints. The upstream package and checkpoints must be installed separately.

语音服务对 CosyVoice 的生成流程作了适配。分发该文件时请附带 Apache 2.0 许可和修改声明。这里只标注经文件摘要匹配的版本，未把整个上游软件包纳入仓库。

## External components · 另行安装

| Component | Scope and upstream terms |
| --- | --- |
| MedGemma | User-provided model and vision projector. Review the applicable model card and [HAI-DEF terms](https://developers.google.com/health-ai-developer-foundations/terms) before use, redistribution or hosting. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | External inference server. [Server options](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) vary by build. |
| [FFmpeg](https://ffmpeg.org/legal.html) | Separate encoder and decoding tools. Check the actual build and linked codecs before distributing binaries. |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and [SenseVoice](https://github.com/FunAudioLLM/SenseVoice) | External runtime and speech recognition weights. |
| [CosyVoice](https://github.com/FunAudioLLM/CosyVoice), [300M-SFT model](https://huggingface.co/FunAudioLLM/CosyVoice-300M-SFT), [Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS), [Whisper](https://github.com/openai/whisper) | Speech synthesis, model configuration, dependencies and tokenizer. |
| Evaluation | [Provenance and limitations](eval/README.md) and [data manifest](eval/sources.json). Check the original providers’ terms before obtaining or using each dataset. Only aggregate results and a ROC plot accompany the evaluation scripts. |

### Model acknowledgments · 模型致谢

- **MedGemma 2** by Google. [Model card](https://huggingface.co/google/medgemma-2-26B-A4B-it) · [HAI-DEF terms](https://developers.google.com/health-ai-developer-foundations/terms) · [prohibited uses](https://developers.google.com/health-ai-developer-foundations/prohibited-use-policy). Providing model functionality to others through a hosted API can constitute distribution. Review §§3.1–3.2, including downstream terms, notices and any required health authorization. This source release provides no public inference endpoint. Do not use the system to automate healthcare decisions.
- **SenseVoiceSmall** by the FunAudioLLM team, Alibaba Group (Keyu An et al., [technical report](https://arxiv.org/abs/2407.04051)). [Original model](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) · [FunASR Model License v1.1 and clarification](https://github.com/QwenAudio/SenseVoice/blob/995f3f014d60436dd3f0272b1cad4daa6a46d35c/MODEL_LICENSE.md) · [sherpa-onnx converted model releases](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models). Preserve the model name, source and author attribution including for converted weights. The runtime has its own license.
- **CosyVoice-300M-SFT** by the FunAudioLLM team, Alibaba. Its [model card](https://huggingface.co/FunAudioLLM/CosyVoice-300M-SFT) lists Apache-2.0. The implementation and adapter are distinguished above.

模型使用者应单独核对所选版本、量化文件和视觉投影器的来源及许可。向他人提供模型功能时，请先核对 HAI-DEF 的下游使用约束、协议交付、修改声明及医疗监管要求。非托管形式分发模型时还需核对专用 Notice 文件要求。仓库本身的 MIT 许可不涵盖这些权利。

See [dataset acknowledgments and terms](eval/DATA_USE.md) and [source provenance](docs/PROVENANCE.md) for the scope of the review.

The project does not grant rights to third-party names or imply endorsement. Review license obligations again before packaging dependencies into an installer.

本仓库不授予第三方商标权，也不代表上游认可。发布捆绑依赖的安装包前，应按实际构建内容重新核对许可。
