# BlueTag Desk

一个面向 **BlueTag（蓝签）BT750R 7.5 英寸黑 / 白 / 红三色墨水屏** 的开源 Windows 桌面工具。

在电脑上选择图片或排版文字卡片，预览最终三色像素，然后直接通过 BLE 写入阅读器并刷新，不需要手机 APP。

![BlueTag Desk 主界面](assets/app_preview.png)

> [!IMPORTANT]
> **AI 生成声明**：本项目的源代码、测试、文档与图标主要由 AI 编程助手（DeepSeek）在用户指导下生成，关键协议结论经过真实硬件验证。AI 输出可能存在错误或遗漏，请阅读 [AI_GENERATED.md](AI_GENERATED.md) 并在使用前自行评估。初始提交同样标注为 AI 生成。
>
> 本项目是非官方、独立开发的互操作性工具，与 BlueTag / 蓝签品牌方无关。

## 功能

- **图片海报**：选择图片或拖入窗口，支持旋转、适应 / 裁切 / 拉伸、对比度、红色灵敏度、误差扩散抖动。预览和实际发送的是同一份 800×480 三色索引。
- **文字卡片**：只需标题和正文；自动换行、按墨迹面积自动缩字号；可选红色或黑色标题；支持 Windows 中文字体。
- **真实三色发送**：按已验证的位平面、分包、校验和、节流与刷新时序写入。红色油墨在实物上偏暗酒红 / 砖红，预览只是近似色。
- **通用设备选择**：自动发现附近的 `EDP-` 设备，显示 RSSI；不硬编码任何设备名、MAC 地址或唯一编号。扫描后可在下拉框选择，默认选择信号最强者。
- **稳健的 Windows BLE 实现**：连续监听稀疏广播、保留刚扫描到的 `BLEDevice` 对象、非缓存 GATT、后台子进程与硬超时，界面不会因 WinRT 卡住。
- **本地与隐私**：图片、文字、位平面只在本机处理，只通过 BLE 发给阅读器；没有云服务、遥测或账号。

## 支持范围

| 项目 | 状态 |
| --- | --- |
| BlueTag BT750R，7.5″，800×480，三色（黑 / 白 / 红） | ✅ 已真机验证 |
| Windows x64，系统 BLE，bleak + WinRT 后端 | ✅ 已验证 |
| 四色机型 / BleNew / LZO 压缩路径 | ❌ 未实现 |
| NFC、配对绑定、固件升级 / OTA、删除设备或历史记录 | ❌ 不支持 |
| macOS / Linux / 手机端 | ❌ 未验证 |

协议及证据见 [docs/协议分析.md](docs/协议分析.md)，普通用户请直接看 [中文使用手册](docs/USAGE.zh-CN.md)。

## 获取与使用

### 方式 A：下载绿色版

从 GitHub **Releases** 下载 `BlueTagDesk-0.01-win-x64.zip`，解压后双击 `BlueTagDesk\BlueTagDesk.exe`。

- **不要只移动 exe**：`BlueTagWorker\` 和 `_internal\` 是蓝牙后台进程与运行库，必须与 exe 保持在同一个文件夹。
- 免安装，不需要管理员权限。若出现 Windows SmartScreen 的未签名提示，可选择“更多信息 → 仍要运行”。
- 首次启动时 Windows 可能短暂闪出控制台，这是自隐藏启动器，窗口随即消失属正常。

### 方式 B：从源码运行

已验证环境：**Windows x64、Python 3.14.1、numpy 2.4.4、Pillow 12.2.0、PySide6 Essentials 6.10.2、bleak 1.1.1、winrt-runtime 4.2.1**。

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m bluetag.gui
```

### 使用步骤（最短版）

1. 唤醒阅读器，让它保持屏幕亮起并靠近电脑。
2. **完全退出手机蓝签 APP、关闭手机蓝牙，并关闭 Windows“添加设备”窗口**，避免抢占 BLE。
3. 在软件右侧点击“扫描设备”，等待约 10–30 秒（设备的广播间隔较长，不是卡死）。
4. 在“图片海报”或“文字卡片”中编辑，观察中间预览。
5. 点“写入墨水屏 →”，约 40–70 秒后状态到“刷新完成”，期间不要关闭软件或断电。

### 命令行诊断

```powershell
python -m bluetag scan --timeout 30
python -m bluetag info --timeout 20
python -m bluetag upload .\poster.png --dry-run
python -m bluetag upload .\poster.png --fit contain --save-preview .\preview.png
python -m bluetag text --title "电脑直连 · 成功" --body "从电脑直接刷新。"
```

- 默认自动选择信号最强的 `EDP-` 设备；多台设备时用 `--address` 或 `--name` 指定。
- `--dry-run` 只显示包摘要（默认 407 次写入、98,034 字节），不访问蓝牙。

## 开发

```powershell
python -m pip install -r requirements.txt -r requirements-build.txt
python -m unittest discover -s tests -v
```

当前自动化测试共 **23 项**：三色量化、文字卡片、位平面打包、垂直翻转、位序、通道帧、校验和、全部 407 次写入结构、设备选择逻辑和 worker JSON 通信。

### 构建 Windows 绿色版

构建脚本使用 PyInstaller，产物为 `dist\BlueTagDesk\`：

```powershell
.\scripts\build_windows.ps1 -Python .\.venv\Scripts\python.exe
```

若本机 PowerShell 禁止运行未签名脚本，可使用：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build_windows.ps1 -Python .\.venv\Scripts\python.exe
```

脚本会生成并排的两个组件：

- `BlueTagDesk.exe`：PySide6 图形界面（console-subsystem 启动器会自行隐藏控制台，避免 PyInstaller `--windowed` 的无 stdout 兼容问题）；
- `BlueTagWorker\BlueTagWorker.exe`：无 Qt 的蓝牙工作进程，与界面通过 ASCII JSON 行通信。

GitHub Actions 在每次 push / PR 时运行相同的测试与打包流程，并上传构建产物（见 `.github/workflows/ci.yml`）。

### 真机验证摘要

在编写者的一台 BlueTag BT750R 上（固件 V1408、MTU 247）完成过：

- 文字卡片的实际写入与刷新，确认白底、黑字、红标题、方向正确；
- 图片海报的实际写入与刷新，确认红 / 黑油墨块与方向正确；
- 打包版扫描、读取电量与固件、提交文字卡片到“刷新完成”。

公开仓库不包含这台阅读器的设备名、BLE 地址、照片、原始 APK 或逆向分析临时文件；程序在运行时从扫描结果选择设备。更多细节与通用协议见 [docs/协议分析.md](docs/协议分析.md)。

## 相关项目与先前工作

在准备公开版本时，我们发现了一个更早的独立开源项目：[anyin233/bluetag-eink](https://github.com/anyin233/bluetag-eink)。它从 2025 年开始提供一个面向 macOS / Linux / Windows 的 Python 命令行工具，并基于蓝签协议文档覆盖多种屏幕尺寸；其 README 也提到低广播频率和 Windows GATT `Unreachable` 问题。这两个项目在“用电脑通过 BLE 刷新蓝签墨水屏”这一目标上明显重叠，且都由 AI 辅助生成，但代码是各自独立实现的。

BlueTag Desk 的增量重点不同：**Windows 原生桌面界面、文字卡片排版、三色 Lab 量化 / 抖动、连续广播监听与非缓存 GATT、离线测试、可复现 exe 打包，以及 BT750R 7.5″ 的真实三色屏验证**。两个项目在 7.5″ 三色路径上的字节级实现并不一致，请不要混用发送代码或把某一方的真机结论直接套到另一方。只想使用命令行工具或尝试更多尺寸时，建议先看该项目的说明；如果你只需要 Windows 上选图 / 写卡片并刷屏，本项目提供另一条路线。

我们感谢 anyin233 的先前工作。本项目不是它的官方分支，也没有复制其代码或文档；本声明用于记录重叠、尊重先行者并帮助用户作出选择。

## 仓库结构

```text
bluetag/             应用源码（协议、BLE、图像、GUI、CLI、worker）
packaging/           PyInstaller 入口
scripts/             可复现构建脚本
tests/               unittest 自动化测试
docs/                协议分析
assets/              应用图标与脱敏界面截图
docs/USAGE.zh-CN.md  用户手册
AI_GENERATED.md      AI 生成声明
LICENSE              MIT License
```

## 安全、范围与免责声明

- 只写图像显示内容；不读手机 APP 数据、不修改固件、不执行 OTA、不删除设备或历史记录。
- 仅适用于你有权使用的设备与素材。图片 / 字体 / 商标权利归各自所有者。
- 协议由公开 APK 的互操作研究与真机黑盒实验还原；仓库不包含原始 APK、品牌素材或任何第三方闭源二进制。BlueTag、蓝签等名称仅用于说明兼容性。
- 软件按 **“AS IS”** 提供，不附带任何明示或暗示担保。详见 [LICENSE](LICENSE) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。AI 生成内容的风险与复核建议见 [AI_GENERATED.md](AI_GENERATED.md)，漏洞报告见 [SECURITY.md](SECURITY.md)，参与贡献见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 版本

当前：**v0.01**。变更见 [CHANGELOG.md](CHANGELOG.md)。
