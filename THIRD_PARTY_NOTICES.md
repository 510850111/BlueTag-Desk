# Third-party notices

BlueTag Desk 本身以 [MIT License](LICENSE) 发布。运行和构建时使用以下第三方开源项目，它们各自保留原许可证；本项目不声称拥有这些组件的版权。发布二进制时请一并保留 PyInstaller 收集的许可证文件和依赖包内的许可证文本。

| 组件 | 用途 | 许可证（以上游仓库为准） |
| --- | --- | --- |
| [PySide6 / Qt for Python](https://doc.qt.io/qtforpython-6/) | 桌面界面 | LGPL-3.0 / GPL / 商业许可（本项目以 LGPL 方式动态使用 PySide6 Essentials） |
| [Pillow](https://python-pillow.org/) | 图片解码、缩放、量化和字体绘制 | HPND |
| [NumPy](https://numpy.org/) | 数组与位平面运算 | BSD-3-Clause |
| [bleak](https://github.com/hbldh/bleak) | 跨平台 BLE（Windows 后端为 WinRT） | MIT |
| [pywinrt / winrt-* projections](https://github.com/pywinrt/pywinrt) | Windows BLE WinRT API | MIT |
| [PyInstaller](https://pyinstaller.org/) | 仅构建期，生成 Windows 可执行文件 | GPL-2.0-or-later with PyInstaller exception / 见上游许可 |

Qt 是 The Qt Company Ltd. 的商标。BlueTag、蓝签及其他名称仅用于说明兼容性或指代原权利人的产品，不表示背书或关联。若重新分发打包后的程序，请阅读各上游项目的完整许可证与归属要求；本文件只是摘要，不构成法律意见。
