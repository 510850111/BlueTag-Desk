# Security Policy

BlueTag Desk 是本地命令行 / 桌面工具，不需要账号，不联网，不收集遥测。蓝牙是唯一的外部接口。

## 请不要公开报告的内容

不要在公开 issue / PR 中包含：

- 你自己的阅读器唯一名称、编号或 BLE 地址；
- 带上述信息的截图、日志或照片；
- 原始 APK、品牌方闭源文件或他人的个人数据。

复现问题时请使用占位值，例如 `EDP-EXAMPLE`、`AA:BB:CC:DD:EE:FF`（仅作格式示意），并删除日志路径里的用户名。

## 报告漏洞

请使用 GitHub 仓库的 **Security → Report a vulnerability**（私密漏洞报告）或直接联系维护者，不要在公开 issue 中放利用细节、密钥或个人设备数据。报告请包含：受影响版本、Windows / Python 版本、最小复现步骤和预期行为。

本项目为个人开源项目，按 MIT License“AS IS”提供，不承诺响应时限或任何担保。固件漏洞、手机 APP 的问题请报告给 BlueTag 官方；本项目不包含也不审计其固件或服务。
