# Contributing

感谢你愿意改进 BlueTag Desk！这是一个 AI 辅助生成的互操作性项目，欢迎人类维护者审阅、纠错和提交真机结果。

## 提交前

1. 在 Windows 上创建 Python 3.14 环境：`python -m pip install -r requirements.txt -r requirements-build.txt`。
2. 运行 `python -m unittest discover -s tests -v`，确保全部通过。
3. 改动了打包入口或依赖时运行 `.\scripts\build_windows.ps1`，并在打包版里至少做一次扫描 / 状态读取。
4. 改动协议字节、极性或时序时，请附上真机结果和证据；不要只根据 APK 反汇编修改已经真机验证的常量。

## 隐私红线

**不要提交任何个人设备标识信息**，包括但不限于：

- 自己阅读器的完整 `EDP-xxxxxxxx` 名称或唯一编号；
- BLE MAC / 地址（如 `XX:XX:XX:XX:XX:XX`）；
- 带真实设备名、地址、账号、QQ 邮箱等信息的截图、日志、录屏、照片、APK 或 `analysis/` 文件；
- 调试写入的二进制平面只用于定位时，请放在未跟踪的私有目录，不要随 PR 提交。

公开示例使用占位设备名（例如 `EDP-EXAMPLE`）与文档保留的广播前缀 `EDP-`。需要真机日志时请先脱敏。仓库根目录 [.gitignore](.gitignore) 已排除 `analysis/`、`dist/`、`build/`、`tools/`、原始 APK、照片和本地环境；请不要用 `git add -f` 绕过。

## 代码约定

- 只需要 Python 3.14 / Windows 目标；保持 `bluetag/bleworker.py` 不导入 Qt。
- 用户可见文字当前为简体中文；变量和 docstring 用英文，注释解释“为什么”而不是重复代码。
- 保持 `pack_index_planes` 的真机验证极性：`mono` 1=白纸 / 0=黑墨，`red` 1=红墨。若你没有真机对照证据，请勿“修正”命名或位序。
- 异步 BLE I/O 只在 `device.py` / `bleworker.py`；GUI 主线程不要直接调用 bleak。
- 新的 Python 文件请在首行加 `# SPDX-License-Identifier: MIT` 与 AI 辅助生成说明（如适用）。

## AI 协助声明

提交 PR 时请说明是否使用 AI 协助编写。不要移除仓库的 [AI_GENERATED.md](AI_GENERATED.md)、README 声明或源文件中的 AI 标记；如果你认为某段 AI 代码有问题，请直接修正并在 PR 里说明测试依据。

通过提交贡献，你同意以 MIT License 发布你的修改，并确认你有权提交相关内容。
