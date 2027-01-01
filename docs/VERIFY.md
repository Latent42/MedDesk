# 发布验证 · Release checks

本记录对应 2026-12-31 的私有候选版本。测试目标是验证安装与数据流，医学图像的准确率需要另行评估。

| 检查 | 实测结果 | 范围 |
| --- | --- | --- |
| Windows x64 | Cargo 1.101.0 / Rust 1.101.0，空目标目录编译完成；新程序为 DeskDive 0.5.1 | 使用本地 vendor、MinGW-w64，锁定依赖，离线 release，LTO 关闭，16 个 codegen units。未重装操作系统 |
| 客户端安装 | PowerShell 7 安装、文件摘要、脚本解析、CLI 和单帧回退检查通过 | 未替换正在运行的桌面会话。测试不打开麦克风或操作鼠标 |
| 服务器语音 | 独立 Python 3.10 venv，CPU 合成后重采样到 16 kHz，识别得到“新的数字是417。” | 临时环境只链接 52 个现有依赖发行包、语音源码和权重，未从互联网重新下载。测试时服务源码摘要与当时仓库一致，之后为 service.py 补充了版权头 |
| OCT 演示 | 直接请求现有 MedGemma 服务，返回 (588, 466)，左上角为 (0, 0)，两轴均按 1000 归一化 | 合成图、单次非思考模式、温度 0。界面和指针为绘制回放。没有测试真实桌面坐标转换 |
| 眼底评测 | [汇总结果](../eval/summary.csv) 中 REFUGE 灵敏度为 0.50，RIM-ONE AUC 约为 0.492 | [数据和局限](../eval/README.md)；不能据此推断 OCT 定位性能 |

## 已知边界

- 已部署语音环境继承系统包。依赖检查发现无关包要求 NumPy ≥2，语音环境使用 1.26.4。本次未更改在线环境。新安装请使用独立环境并运行 `pip check`。
- Windows PowerShell 直接运行安装脚本受到本机策略限制。测试在允许本地脚本的 PowerShell 7 中通过。请遵守所在组织的应用控制策略。
- 尚未在空白 Linux 主机上重新下载并部署整套模型。模型版本、CosyVoice 源码、设备驱动、SSH 与编码器必须分别核验。
- 公开前应在独立测试桌面上重新验证真实麦克风、连续问答、遮挡、多显示器、打断与恢复。请勿用可识别个人的材料进行演示。

## 复核清单

1. 在新目录解包候选提交，按[安装说明](INSTALL.md)构建。运行 `tools/check-install.ps1`，分别检查缺少编码器和提供匹配编码器时的结果。
2. 只使用[合成图](synthetic-oct.png)。换图后复测，确认没有沿用上次回复或指针。不要以动图作为验收结果。
3. 检查 Git 可达历史和归档清单，复核凭据、服务器地址、个人路径、媒体、模型与原始数据。保留 [MIT](../LICENSE) 及[第三方许可](../THIRD_PARTY.md)。
4. 检查主分支、发布可见性和目标账号。确认无意外提交后再发布。

## English summary

A clean Windows target was built offline from locked sources using an existing compiler and local dependencies. The installer and offline probes passed in PowerShell 7. A separate temporary CPU environment reused installed packages and weights for a speech round trip. A pre-existing vision server produced the demonstration coordinate. A new Linux host, fresh model downloads, clinical performance and live desktop interaction were outside this test. Use a dedicated speech environment to avoid a NumPy conflict in the shared host environment.
