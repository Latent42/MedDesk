# DeskDive 0.5.1 原生联调记录

本机 Windows x64，主屏 1920 × 1080，DeskDive 原生 run、ui、self-check、mcp，远程 llama.cpp MedGemma 2 Q8。未修改已安装的 DeskDive 或主配置。测试占用前台并移动鼠标，运行前请收起敏感窗口，测试中请勿切换焦点。全屏练习窗自动关闭。请使用正常 Python 模式，勿用 -O。

## 验证结论

| 项目 | 证据 | 结论 |
|---|---|---|
| 终端 UI | 在交互终端直接加载 settings.toml，首页显示 DeskDive，按 2 进入模型页，读到 medgemma-2、OpenAI compatible 及角色，按 q 退出码 0 | 通过。此轮直接启动未注入密钥，后台服务未启动。该终端的中文标签显示为拼音。未测试在 UI 内启动后台会话 |
| 原生 HUD | hud.log | 自检确认 HUD 可见、可捕获、截图排除 HUD、输入监测正常。未验证全部 HUD 控件和人工接管延迟 |
| 原生 MCP | tools.json 和 workflow.log | 枚举 6 个工具。使用真实观察标识和已知坐标执行点击、等待 300 ms、点击。运行时报告 3 步完成，练习窗收到 Alpha 和 Beta |
| 变化保护 | guard.log | 第一次点击后改变目标外的文字，运行时报告 aborted，练习窗只收到 Alpha。另一次无任何视觉反馈也中止 |
| 原生视觉问答 | read.log | 不向模型提供参考答案。原生终端输出 731，无点击 |
| 原生 Agent | agent.log | 中文指令不提供坐标。模型提议第一次点击，DeskDive 返回区域变化已验证，第二帧进入模型，模型提议第二次点击，练习窗按顺序记录 Alpha、Beta。连续两轮通过，日志保留最后一轮 |

### 限制与失败案例

- 这是受控的两按钮练习，未验证任意桌面、医学软件、跨窗口规划、语音及长时间自主运行。点击回调证明实际事件，画面变化本身不能证明业务目标达成。
- 原生运行时使用默认标准审核，独立回环代理只将原生帧中练习窗标题、按钮及状态区域保留，其他区域填成背景。代理缓存流式响应，限制只放行命中练习按钮的预期单击，不改写模型坐标、不模拟工具响应。早期版本使用单窗口图像。此测试不能代表未过滤桌面和流式延迟。练习窗口外不要覆盖其他内容。Python 负责夹具和验收，真实点击由 DeskDive 执行。
- 开放式提示曾返回 x=0.25、y=511 或 512，代理返回 409 阻止越界操作。该拦截来自测试程序，日常入口不带此代理。提供坐标但一次生成两个调用时，曾仅收到 Alpha，模型却报告完成。确定性温度也曾产生错误坐标。不要把模型的完成声明作为唯一验收依据。
- 通过的中文提示要求每轮一个 click，第一次 finish_on_success=false，等待新截图，两个坐标均用 0. 开头的小数。未把这一提示写入日常配置。英文单步版在温度 0 下也通过。

## 从项目根目录复测

先安装 requirements-windows.txt 中的依赖。远程测试使用已有 SSH 密钥和本地 18039 端口，临时配置与主项目分离，无需退出占用 18000 的面板。练习时会发送练习画面至已配置的模型服务器。手动使用原生 run 时可能发送完整桌面，请先关闭敏感内容。

```powershell
$d = '.\desktop\DeskDive\deskdive.exe'
& $d --config "$PWD\settings.toml" ui
& $d --config "$PWD\settings.toml" --json self-check
python native/mcp.py
$env:LAB_CHANGE = '1'
try { python native/mcp.py } finally { Remove-Item Env:LAB_CHANGE }
.\native\test.ps1
.\native\test.ps1 act zh
.\native\test.ps1 act det
.\native\test.ps1 act guided det
```

最后一行提供已知坐标，用于单独检查调用协议。标准入口仍为 start.cmd 和 start.cmd -Console，均需 18000 端口空闲。panel.cmd 是单独的 Python 调试面板。
