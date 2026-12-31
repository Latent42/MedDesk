# DeskDive 直连模式

日常双击项目根目录的 image-bar.vbs，直接在顶部的原生 HUD 输入。启用 native/hud.enabled 后，双击 deskdive.cmd 也进入同一模式。停止后再次双击 image-bar.vbs 会尝试恢复空闲会话。双击 deskdive-stop.cmd 停止项目后台和独立隧道。详见 [HUD 副本和定位评测](HUD.md)。

PowerShell 命令（项目根目录）

| 命令 | 用途 |
|---|---|
| `.\deskdive.cmd Start` | 启动或检查常驻服务 |
| `.\deskdive.cmd UI` | 原生管理控制台，按 2 看模型、u 切换静音、q 离开 |
| `.\deskdive.cmd Run` | 文字任务输入。已启动后台时挂接后台，未启动时独立运行 |
| `.\deskdive.cmd Check` | 带身份验证的 doctor 和桌面自检 |
| `.\deskdive.cmd Pause` / `.\deskdive.cmd Resume` | 暂停或恢复 |
| `.\deskdive.cmd Status` / `.\deskdive.cmd Stop` | 查看状态或停止 |
| `.\deskdive.cmd Test` | 全屏练习窗中文两步点击，使用原生 run 执行动作 |
| `.\deskdive.cmd Read` | 独立读图回显测试，需先 Stop，完成后可 Start |

## 数据路径和边界

原版 deskdive.exe 使用 native/direct.toml 访问 127.0.0.1:18001/v1，Windows OpenSSH 仅转发 TCP 到服务器 127.0.0.1:8000。密钥由 SSH 读取并临时提供给原生进程。不会使用旧面板、旧的测试代理或修改模型响应。direct_check.py 只负责启动练习窗及原版进程，核对结果。日常模式不需要 Python。

桌面图像和指令会直接发到远程服务器，没有截图遮罩或测试代理坐标拦截。运行前关闭敏感内容。原生标准审核，应用范围不限，启用了外部输入打断选项。请勿在真实医疗业务中无人值守。测试时不要操作键鼠，紧急时双按 Esc。不要与旧面板同时控制同一目标。

## 联调记录

- 官方二进制 0.5.1。doctor --auth 四项通过，原生自检四项通过。原生 daemon 状态为 ready，HUD 可见，路由 medgemma/medgemma-2。暂停和恢复实测 paused → ready。停止和重新启动通过。
- 独立 run 读取 ORBIT 后数字，输出 731，无点击。挂接后台时这条命令未在终端回显，不能用它确认输出，Read 使用独立模式。
- 中文任务未给坐标，要求每次只调用一次 click，第一次设置 finish_on_success=false，等下一帧再点第二个按钮，坐标用 0 到 1 的小数。独立及后台模式均收到 Alpha、Beta。仅验证点击顺序，复合指令中的数字没有同时回显。未验证任意窗口、拖拽或长任务。
- USB 麦克风可枚举。对当前模型服务发送合成中文 WAV 和合成请求，转写与语音生成均返回 HTTP 501。speech 维持 disabled，未配置外部音频服务。控制台的静音是会话状态，重启后可能恢复未静音，独立于 speech 路由。

## 按名称搜索并双击目录

双击根目录的 folder.cmd，输入“打开project文件夹”。也可以在项目 PowerShell 中运行：

```powershell
.\folder.cmd "打开project文件夹"
.\folder.cmd "请打开 River 文件夹" -Root "D:\project\MedDesk\native\folder-lab"
.\folder.cmd "D:\project"
```

这是使用 DeskDive 原生 MCP 的独立客户端，不会拦截或修改原生 run 的对话。建议先启动 DeskDive 后台。自然语言请求直发给同一远程 MedGemma，仅提取请求中出现的目录名，完整路径直接在本机解析。目录搜索及 Windows 控件定位在本地完成。仅按名字能找到的范围为固定盘根目录、本项目、用户主目录、桌面、文档、下载向下三层内。指定 -Root 时查找该目录下七层内的子目录。最多检查 5000 个目录，跳过部分系统目录、依赖目录、链接和不可读位置。按名称精确匹配，忽略大小写，多项时需选择。请使用本地磁盘的绝对路径指定搜索根。

Windows Shell 显示父目录并把目标滚动到可见区域。DeskDive 读取两次列表项边界并执行左键双击。最后通过同一个资源管理器窗口的路径验证，不以模型回复或画面变化作为成功依据。不模拟键盘，不在后台持续监控，也不会重试未确认的点击。多标签页、单击打开模式、非中英文系统、焦点变化、图标布局、同名项目等可能影响定位和校验。操作期间请先不要切换窗口。

实测在详情列表中通过鼠标双击打开 project、Meadow、River，最后路径均已回读确认。测试目录位于 native/folder-lab。目录名未保存在 DeskDive 记忆中。

## 图像问答

- 双击 vision.cmd 启动 DeskDive 独立文字会话，使用原生 Guide（指引不点）模式。会先关闭本项目空闲或已暂停的后台服务。请把待观察图像放在屏幕上，终端放在旁边，输入“当前图像是什么？请用中文描述可见结构和局限”。屏幕及其他可见信息会发送到远程模型。输入 quit 退出。
- 将一张 JPEG 或 PNG 拖到 image-qa.cmd，直接将图片像素发送到同一远程模型，无桌面抓取、无文件名和目录标签。也可在 PowerShell 用 .\native\direct.ps1 Image "图片路径" "问题"。RGB 转换，最长边 2048，单次请求。此入口独立于 DeskDive，模型回答仅供研究。
- 退出看图会话后，双击 deskdive.cmd 可切回标准桌面控制。若要关闭项目隧道，使用 deskdive-stop.cmd。


## DeskDive 原生指示模式

双击 image-bar.vbs 后使用屏幕右上角的 DeskDive 原生 HUD，展开输入区，输入“请把鼠标移动到图中最明显的隆起处，不要点击”，按 Enter 提交。入口不启动 Python 问答框。原生程序负责截屏、与 MedGemma 通信、工具选择、执行和监督。屏幕画面可能包含其他窗口，请先关闭敏感内容。此模式使用桌面截图，无法保证医学定位准确性。

- native/point.toml 使用标准模式并通过原生 policy 禁止点击、拖拽、滚动、键盘、文字输入、按住、切换或启动应用、打开网址及静态截图导出。允许指针移动和视觉标注。按住 F8 是用户向系统指示位置，和模型调用 move 是不同功能。
- 原生记忆档案 medgemma-point 中保存通用工具约定，不保存图片路径或目标坐标。模型仍有可能输出不合规参数，不能仅凭回答认定实际执行。
- deskdive.cmd 启动标准桌面控制，权限更广。两个配置复用同一个原生后台服务，切换时只重启空闲或已暂停的项目服务。deskdive-stop.cmd 停止项目后台和转发。
- 练习窗测试命令为 .\native\direct.ps1 PointTest Alpha 或 Beta。测试用原版 run --prompt 提交自然语言，核对指针是否在实际按钮范围内及是否有点击回调。circle 只检查未点击，需额外目视核对圆圈位置。此测试未模拟 HUD 键盘输入。
- 验证结果为 Beta 中心 (1440,540) 实际 (1430,548)，Alpha 中心 (480,540) 实际 (480,550)。OCT 示例中实际触发 move，指针位于源图约 (314,167)。后者没有专家定位金标准。标注测试见到 scene_revision 变化，未核实圆圈是否准确覆盖目标。

### 停止后恢复和画面短答

点击原生 HUD 的停止会结束本轮会话，后台仍可能在运行。双击项目根目录 image-bar.vbs 即可再次就绪，脚本检查当前项目的 daemon 和 SSH 隧道，对 terminated 或 paused 调用原生 session resume。不会重放已停止的指令。若服务此前已经退出，会重新启动。收到待确认请求时请在 HUD 处理。

保留原生 HUD。当前 0.5.1 版本中 Local Brain 的普通文字回答不走 Agent Shell 的完整回复区。已在此电脑的 medgemma-point 原生记忆中设置优先用 label 显示短答。建议直接说“用鼠标指出目标，再用文字标注在屏幕上显示简短解释”。文字标注在桌面上，不是常驻聊天记录。测试中确认两次工具返回和指针落点，未自动读取标注文字。模型可能漏调工具，显示文字也可能随下一条操作清除。不要在共享屏幕上显示敏感信息。
