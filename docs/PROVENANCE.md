# Source review · 发布核对记录

Review date · 2027-01-01. Scope · MedDesk source distribution maintained by Latent42, including the history through `9879dda` and the publication changes. The review covers the contents of this repository. It does not certify clinical performance, clear trademarks worldwide or grant access to third-party data.

## Source boundaries

| Material | Origin and handling |
| --- | --- |
| Windows HUD, desktop controls and Rust crate | [DeskDive v0.5.1](https://github.com/lymvista/DeskDive/tree/9a5fb9011aed3fc96e622193b4cd1970949c69d7) by DeskDive contributors. The manifest offers MIT or Apache-2.0. MedDesk uses the MIT option and retains the [upstream notices](../DeskDive-0.5.1/NOTICE). |
| [HUD patch](../native/hud.patch) | Modifications to the selected upstream version, including original context. The checked-in source already includes these changes. |
| [Speech worker](../native/voice/service.py) | The installed upstream file matched Git blob `9ebf8cb0cbc6ee507f0beffc52f60d60921eb17a` at [CosyVoice revision 07e4775](https://github.com/QwenAudio/CosyVoice/blob/07e477519b8326c0469f2278ec89bad1de98bb8e/cosyvoice/cli/model.py). The adapted worker credits Alibaba Inc and Xiang Lyu. Distribute the adapter with the [Apache license](../LICENSES/Apache-2.0.txt) and [NOTICE](../NOTICE). |
| Project glue and tools | Windows launchers, SSH integration, evaluation and demonstration scripts are maintained in this project. Root [MIT](../LICENSE) applies to original code except where separately identified. |
| [OCT illustration](synthetic-oct.png) and [animation](demo.gif) | Created using OpenAI image generation for this project. The animation illustrates a model-proposed coordinate with scripted graphics. No patient or desktop recording was used. |
| [Summary](../eval/summary.csv) and [ROC](../eval/roc.png) | Research aggregates from the [evaluation](../eval/README.md). See [original sources and limits](../eval/DATA_USE.md). The OCT illustration is unrelated to this experiment. |

## DeskDive comparison

Compared the 325 bundled DeskDive files to the tagged source after normalizing line endings. 301 matched, including all three localhost TLS test fixtures. The upstream README and 21 Rust files changed. Two Windows capture modules were added. The bundled subset omits upstream artwork and other nonessential files.

Paths below are relative to `DeskDive-0.5.1/src/`.

- Session and execution — `control/owner.rs`, `control/owner/dialogue/turn.rs`, `control/owner/session.rs`, `control/work.rs`.
- Capture — `desktop/driver.rs`, `desktop/mod.rs`, `desktop/win32.rs`, `desktop/win32/wgc.rs`. New files are `desktop/win32/motion.rs` and `desktop/win32/stream.rs`.
- Model and audio — `models/brain/chat.rs`, `models/brain/history.rs`, `models/brain/transport.rs`, `models/exchange/bounded.rs`, `models/voice_output.rs`.
- HUD — `overlay/fake.rs`, `overlay/foreground.rs`, `overlay/layout.rs`, `overlay/native.rs`, `overlay/native/chrome.rs`, `overlay/native/tests.rs`, `overlay/render.rs`, `overlay/win32.rs`.

The localhost certificate and key under `tests/fixtures/tls/` are publicly known test inputs. Never deploy them. The application requires separately provisioned server credentials. Screen capture can include other windows. Use synthetic content for demonstrations.

## 发布边界

- 代码托管不提供推理服务。模型权重、运行库、数据集、第三方商标各自遵循相关条款。安装包或对外服务需按实际内容重新核查。
- 代码与历史检查覆盖提交内容、常见凭据格式、本机连接信息和媒体文件。自动扫描无法证明不存在任何敏感信息。测试密钥与上游公开样本相同。
- 早期评测脚本曾自动获取第三方整理的分片。当前版本只校验本地文件。保留历史便于审计。旧脚本和数据清单均不授予数据使用权。
- MedDesk 是独立研究项目名称。使用第三方名称仅为说明来源与兼容性。请勿暗示任何机构背书或用于自动医疗决策。商业发布前请按目标市场核查名称、商标和监管要求。
