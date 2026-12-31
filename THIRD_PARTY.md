# Credits and license scope · 第三方声明

The root [MIT license](LICENSE) covers original MedDesk contributions only. Retain existing copyright and license notices when sharing this tree. Model weights, third-party services, external datasets and binaries have separate terms.

根目录 MIT 许可证仅适用于 MedDesk 自主贡献。保留上游版权与许可声明。模型、外部服务、数据集和可执行程序各自适用其原有条款。

## Included source · 随附源码

[DeskDive 0.5.1](https://github.com/lymvista/DeskDive) © 2026 DeskDive contributors. The upstream crate declares MIT OR Apache-2.0. MedDesk uses the MIT option. See [MIT](DeskDive-0.5.1/LICENSE-MIT), [Apache 2.0](DeskDive-0.5.1/LICENSE-APACHE), [NOTICE](DeskDive-0.5.1/NOTICE) and [third-party texts](DeskDive-0.5.1/THIRD_PARTY_LICENSES/).

MedDesk 修改了原生 HUD、问答与指针流程、Windows 采集、动态视频分流和音频播放。上游宣传图已省略。补丁 [hud.patch](native/hud.patch) 包含上游代码上下文，同样保留上游声明。此项目由独立维护者开发。

Modifications include the HUD, question and pointer flow, Windows capture, motion routing and audio playback. The patch includes upstream context. Promotional artwork is omitted. This is an independent project.

## External components · 另行安装

| Component | Scope and upstream terms |
| --- | --- |
| MedGemma | User-provided model and vision projector. Review the applicable model card and [HAI-DEF terms](https://developers.google.com/health-ai-developer-foundations/terms) before use, redistribution or hosting. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | External inference server. [Server options](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) vary by build. |
| [FFmpeg](https://ffmpeg.org/legal.html) | Separate encoder and decoding tools. Check the actual build and linked codecs before distributing binaries. |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and [SenseVoice](https://github.com/FunAudioLLM/SenseVoice) | External runtime and speech recognition weights. |
| [CosyVoice](https://github.com/FunAudioLLM/CosyVoice), [300M-SFT model](https://huggingface.co/FunAudioLLM/CosyVoice-300M-SFT), [Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS), [Whisper](https://github.com/openai/whisper) | Speech synthesis, model configuration, dependencies and tokenizer. |
| Evaluation | [Provenance and limitations](eval/README.md) and [data manifest](eval/sources.json). Check the original providers’ terms before obtaining or using each dataset. Only aggregate results and a ROC plot accompany the evaluation scripts. |

The project does not grant rights to third-party names or imply endorsement. Review license obligations again before packaging dependencies into an installer.

本仓库不授予第三方商标权，也不代表上游认可。发布捆绑依赖的安装包前，应按实际构建内容重新核对许可。
