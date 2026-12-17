# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""BlueTag Desk — Qt desktop application for the BlueTag BT750R e-ink panel."""
from __future__ import annotations

import sys
import time
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from PySide6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QDragEnterEvent,
    QDropEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSlider,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from . import __version__, runner
from .device import (
    BlueTagError,
    DeviceInfo,
    ScannedDevice,
    UploadProgress,
)
from .image_studio import (
    QuantizedImage,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    prepare_image,
    render_text_card,
)
from .protocol import REFRESH_WAIT_SECONDS

APP_NAME = "BlueTag Desk"

COLORS = {
    "bg": "#F3EFE7",
    "card": "#FFFDF8",
    "panel": "#FFFDF9",
    "border": "#E1D8C8",
    "border_strong": "#CFC2AE",
    "ink": "#252521",
    "muted": "#786F62",
    "faint": "#9D9384",
    "accent": "#A33D32",
    "accent_dark": "#853127",
    "accent_soft": "#F5E3DE",
    "black": "#222320",
    "red_ink": "#A33D32",
    "green": "#49725B",
    "green_soft": "#E6EFE6",
    "amber": "#A5752E",
    "amber_soft": "#F6ECD8",
    "input": "#FBF8F2",
    "button": "#F7F2E9",
}

QSS = f"""
QWidget {{
    color: {COLORS['ink']};
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI";
    font-size: 13px;
}}
QMainWindow, QWidget#Root {{ background: {COLORS['bg']}; }}
QFrame#Panel, QFrame#PreviewCard {{
    background: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 18px;
}}
QLabel#AppTitle {{ font-size: 27px; font-weight: 700; color: {COLORS['ink']}; }}
QLabel#AppSubtitle {{ font-size: 13px; color: {COLORS['muted']}; }}
QLabel#ModelBadge {{
    background: #EBE4D7;
    color: #5F574D;
    border-radius: 18px;
    padding: 9px 17px;
    font-size: 12px;
    font-weight: 600;
}}
QLabel#SectionTitle {{ font-size: 15px; font-weight: 700; color: {COLORS['ink']}; }}
QLabel#SectionHint {{ font-size: 12px; color: {COLORS['muted']}; }}
QLabel#FieldLabel {{ font-size: 12px; color: {COLORS['muted']}; }}
QLabel#FieldValue {{ font-size: 12px; color: {COLORS['ink']}; font-weight: 600; }}
QLabel#TinyHint {{ font-size: 11px; color: {COLORS['faint']}; }}
QLabel#FileName {{ font-size: 12px; color: {COLORS['muted']}; }}
QLabel#DeviceName {{ font-size: 20px; font-weight: 700; color: {COLORS['ink']}; }}
QLabel#DeviceMeta {{ font-size: 12px; color: {COLORS['muted']}; }}
QLabel#InfoLabel {{ font-size: 12px; color: {COLORS['muted']}; }}
QLabel#InfoValue {{ font-size: 12px; color: {COLORS['ink']}; font-weight: 600; }}
QLabel#InfoValueSmall {{ font-size: 11px; color: {COLORS['ink']}; }}
QLabel#StatusPill {{
    border-radius: 12px;
    padding: 5px 12px;
    font-size: 11px;
    font-weight: 600;
}}
QLabel#StatusPill[state="idle"] {{ background: #EEE8DC; color: #70675A; }}
QLabel#StatusPill[state="busy"] {{ background: {COLORS['amber_soft']}; color: {COLORS['amber']}; }}
QLabel#StatusPill[state="ok"] {{ background: {COLORS['green_soft']}; color: {COLORS['green']}; }}
QLabel#StatusPill[state="error"] {{ background: {COLORS['accent_soft']}; color: {COLORS['accent']}; }}
QLabel#ProgressText {{ font-size: 12px; color: {COLORS['muted']}; }}
QLabel#ProgressText[state="ok"] {{ color: {COLORS['green']}; font-weight: 600; }}
QLabel#ProgressText[state="error"] {{ color: {COLORS['accent']}; font-weight: 600; }}
QPushButton {{
    min-height: 34px;
    padding: 6px 14px;
    border-radius: 10px;
    border: 1px solid {COLORS['border_strong']};
    background: {COLORS['button']};
    color: {COLORS['ink']};
    font-weight: 600;
}}
QPushButton:hover {{ background: #EEE6D9; border-color: #BDAE99; }}
QPushButton:pressed {{ background: #E7DDCE; }}
QPushButton:disabled {{ color: #ABA295; background: #F1ECE3; border-color: #E5DDD1; }}
QPushButton#PrimaryButton {{
    min-height: 48px;
    border: none;
    border-radius: 14px;
    background: {COLORS['accent']};
    color: white;
    font-size: 16px;
    font-weight: 700;
}}
QPushButton#PrimaryButton:hover {{ background: {COLORS['accent_dark']}; }}
QPushButton#PrimaryButton:pressed {{ background: #73281F; }}
QPushButton#PrimaryButton:disabled {{ background: #D2B4AA; color: #F8EEEB; }}
QPushButton#DarkButton {{
    background: {COLORS['ink']};
    color: #FFFDF8;
    border: 1px solid {COLORS['ink']};
}}
QPushButton#DarkButton:hover {{ background: #3A3933; }}
QPushButton#DarkButton:disabled {{ background: #9C978E; border-color: #9C978E; }}
QPushButton#LinkButton {{
    border: none;
    background: transparent;
    color: {COLORS['accent']};
    font-size: 12px;
    padding: 2px 4px;
    min-height: 22px;
}}
QPushButton#LinkButton:hover {{ color: {COLORS['accent_dark']}; background: transparent; }}
QPushButton#DropButton {{
    min-height: 64px;
    border: 1px dashed #B9AB98;
    border-radius: 12px;
    background: #FBF8F2;
    color: {COLORS['ink']};
    font-size: 13px;
}}
QPushButton#DropButton:hover {{ border-color: {COLORS['accent']}; background: #FBF4EE; }}
QLineEdit, QTextEdit, QComboBox, QPlainTextEdit {{
    border: 1px solid {COLORS['border_strong']};
    border-radius: 9px;
    background: {COLORS['input']};
    selection-background-color: {COLORS['accent_soft']};
    selection-color: {COLORS['ink']};
}}
QLineEdit {{ min-height: 34px; padding: 2px 9px; }}
QTextEdit {{ padding: 7px 9px; }}
QComboBox {{ min-height: 34px; padding: 2px 28px 2px 9px; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox QAbstractItemView {{
    background: {COLORS['card']};
    border: 1px solid {COLORS['border_strong']};
    selection-background-color: #EFE5D8;
    selection-color: {COLORS['ink']};
    outline: none;
}}
QCheckBox {{ spacing: 7px; color: {COLORS['ink']}; font-size: 12px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; }}
QCheckBox::indicator:unchecked {{
    border: 1px solid #B8AA96; border-radius: 4px; background: #FFFDF8;
}}
QCheckBox::indicator:checked {{
    border: 1px solid {COLORS['accent']}; border-radius: 4px; background: {COLORS['accent']};
}}
QSlider::groove:horizontal {{ height: 4px; background: #E6DDCF; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {COLORS['accent']}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    width: 15px; height: 15px; margin: -6px 0; border-radius: 7px;
    background: {COLORS['card']}; border: 2px solid {COLORS['accent']};
}}
QSlider::handle:horizontal:disabled {{ border-color: #C9BEB0; }}
QSlider::sub-page:horizontal:disabled {{ background: #C9BEB0; }}
QSlider::groove:horizontal:disabled {{ background: #ECE5DA; }}
QTabWidget::pane {{ border: none; background: transparent; top: -1px; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent;
    color: {COLORS['muted']};
    padding: 8px 13px 9px 13px;
    margin-right: 4px;
    border-bottom: 2px solid transparent;
    font-size: 13px;
    font-weight: 600;
}}
QTabBar::tab:selected {{ color: {COLORS['ink']}; border-bottom: 3px solid {COLORS['accent']}; }}
QTabBar::tab:hover {{ color: {COLORS['ink']}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ width: 7px; background: transparent; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #D2C6B5; border-radius: 3px; min-height: 24px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QProgressBar {{
    border: none; border-radius: 4px; background: #E7DED0; height: 8px; text-align: center;
}}
QProgressBar::chunk {{ border-radius: 4px; background: {COLORS['accent']}; }}
"""


class BrandMark(QWidget):
    """Small original brand mark: three inks on a dark tile."""

    def __init__(self, size: int = 44, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt API name
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0, 0, self._size, self._size)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(COLORS["ink"]))
        p.drawRoundedRect(r, self._size * 0.27, self._size * 0.27)
        w = self._size
        for i, color in enumerate(("#FFFDF8", "#A33D32", "#FFFDF8")):
            cx = w * (0.28 + 0.22 * i)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(cx, w * 0.5), w * 0.073, w * 0.073)
        p.setBrush(QColor("#A33D32"))
        p.drawRoundedRect(QRectF(w * 0.25, w * 0.72, w * 0.5, w * 0.055), w * 0.02, w * 0.02)
        p.end()


class PreviewWidget(QWidget):
    """Aspect-correct, rounded preview of the exact tri-colour pixels."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self.setMinimumSize(360, 240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(650, 400)

    def set_preview(self, image: Image.Image) -> None:
        rgb = image.convert("RGB")
        data = rgb.tobytes("raw", "RGB")
        qimage = QImage(data, rgb.width, rgb.height, rgb.width * 3, QImage.Format.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(qimage)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        outer = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(outer, 13, 13)
        p.fillPath(path, QColor("#E5DDD0"))
        inner = QRectF(self.rect()).adjusted(10, 10, -10, -10)
        if inner.width() <= 0 or inner.height() <= 0:
            p.end()
            return
        ratio = SCREEN_WIDTH / SCREEN_HEIGHT
        if inner.width() / inner.height() > ratio:
            h = inner.height()
            w = h * ratio
        else:
            w = inner.width()
            h = w / ratio
        target = QRectF(inner.center().x() - w / 2, inner.center().y() - h / 2, w, h)
        image_path = QPainterPath()
        image_path.addRoundedRect(target, 4, 4)
        p.save()
        p.setClipPath(image_path)
        p.fillRect(target, QColor("#F6F3EB"))
        if self._pixmap is not None and not self._pixmap.isNull():
            p.drawPixmap(target.toRect(), self._pixmap)
        else:
            p.setPen(QColor(COLORS["muted"]))
            p.setFont(QFont("Microsoft YaHei UI", 12))
            p.drawText(target, Qt.AlignmentFlag.AlignCenter, "选择图片，或切到「文字卡片」开始创作")
        p.restore()
        p.setPen(QPen(QColor("#CFC3B3"), 1))
        p.drawPath(image_path)
        p.end()


class Worker(QThread):
    """A single background job; Qt signals marshal results to the GUI thread."""

    progress = Signal(object)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, job, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._job = job

    def run(self) -> None:  # noqa: D401
        try:
            result = self._job(self.progress.emit)
        except BlueTagError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # defensive: never kill the GUI process
            self.failed.emit(f"{type(exc).__name__}: {exc}")
        else:
            self.succeeded.emit(result)


def _card_shadow(widget: QWidget, blur: int = 30, alpha: int = 22, dy: int = 8) -> None:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, dy)
    effect.setColor(QColor(55, 43, 27, alpha))
    widget.setGraphicsEffect(effect)


def _slider_block(
    label: str, minimum: int, maximum: int, value: int, suffix: str = ""
) -> tuple[QWidget, QSlider, QLabel]:
    box = QWidget()
    outer = QVBoxLayout(box)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(3)
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    name = QLabel(label)
    name.setObjectName("FieldLabel")
    val = QLabel(f"{value}{suffix}")
    val.setObjectName("FieldValue")
    val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    val.setMinimumWidth(36)
    row.addWidget(name)
    row.addStretch(1)
    row.addWidget(val)
    outer.addLayout(row)
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(minimum, maximum)
    slider.setValue(value)
    slider.setFixedHeight(18)
    outer.addWidget(slider)
    return box, slider, val


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} · 三色墨水屏工作台")
        self.setMinimumSize(1160, 760)
        self.resize(1340, 860)
        self.setAcceptDrops(True)

        self._source_image: Image.Image | None = None
        self._image_name: str = ""
        self._result: QuantizedImage | None = None
        self._worker: Worker | None = None
        self._busy = False
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(110)
        self._preview_timer.timeout.connect(self._refresh_preview)
        self._target_address: str | None = None
        self._target_name: str | None = None
        self._devices: list[ScannedDevice] = []
        self._last_info: DeviceInfo | None = None

        self._build_ui()
        self._connect_signals()
        self._update_progress_ui(None)
        self._set_status("尚未扫描设备", "idle")
        self._update_device_card(None)
        self._refresh_preview()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 20, 28, 24)
        layout.setSpacing(18)

        # Header
        header = QHBoxLayout()
        header.setContentsMargins(2, 0, 2, 0)
        header.setSpacing(13)
        header.addWidget(BrandMark(46))
        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(1)
        title = QLabel("BlueTag Desk")
        title.setObjectName("AppTitle")
        subtitle = QLabel("三色墨水屏工作台  ·  在电脑上，直接刷新")
        subtitle.setObjectName("AppSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)
        badge = QLabel("BT750R   ·   7.5 英寸   ·   800 × 480")
        badge.setObjectName("ModelBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(18)
        layout.addLayout(body, 1)

        body.addWidget(self._build_left_panel(), 0)
        body.addWidget(self._build_center_panel(), 1)
        body.addWidget(self._build_right_panel(), 0)

    def _build_left_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("Panel")
        panel.setFixedWidth(334)
        _card_shadow(panel)
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(19, 18, 19, 17)
        outer.setSpacing(10)
        heading = QLabel("内容与效果")
        heading.setObjectName("SectionTitle")
        outer.addWidget(heading)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.image_tab = QWidget()
        self.text_tab = QWidget()
        self.tabs.addTab(self.image_tab, "图片海报")
        self.tabs.addTab(self.text_tab, "文字卡片")
        outer.addWidget(self.tabs, 1)

        # --- Image tab ---
        iv = QVBoxLayout(self.image_tab)
        iv.setContentsMargins(0, 9, 3, 0)
        iv.setSpacing(11)
        self.open_button = QPushButton("＋  选择一张图片")
        self.open_button.setObjectName("DropButton")
        self.open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_button.setToolTip("支持 PNG、JPG、BMP、WebP；也可以把图片拖到窗口里")
        iv.addWidget(self.open_button)
        self.file_name_label = QLabel("也可以直接把图片拖进窗口")
        self.file_name_label.setObjectName("FileName")
        self.file_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        iv.addWidget(self.file_name_label)

        grid1 = QGridLayout()
        grid1.setContentsMargins(0, 1, 0, 0)
        grid1.setHorizontalSpacing(10)
        grid1.setVerticalSpacing(6)
        fit_label = QLabel("适配方式")
        fit_label.setObjectName("FieldLabel")
        self.fit_combo = QComboBox()
        for label, value in (("适应画面（留白）", "contain"), ("居中裁切（铺满）", "cover"), ("拉伸铺满", "stretch")):
            self.fit_combo.addItem(label, value)
        rot_label = QLabel("图片旋转")
        rot_label.setObjectName("FieldLabel")
        self.rotate_combo = QComboBox()
        for label, value in (("不旋转", 0), ("顺时针 90°", 90), ("旋转 180°", 180), ("顺时针 270°", 270)):
            self.rotate_combo.addItem(label, value)
        grid1.addWidget(fit_label, 0, 0)
        grid1.addWidget(self.fit_combo, 0, 1)
        grid1.addWidget(rot_label, 1, 0)
        grid1.addWidget(self.rotate_combo, 1, 1)
        grid1.setColumnStretch(1, 1)
        iv.addLayout(grid1)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"color: {COLORS['border']}; background: {COLORS['border']}; max-height: 1px; border: none;")
        iv.addWidget(line)

        effect_head = QHBoxLayout()
        effect_label = QLabel("三色油墨效果")
        effect_label.setObjectName("FieldLabel")
        effect_head.addWidget(effect_label)
        effect_head.addStretch(1)
        iv.addLayout(effect_head)
        self.dither_check = QCheckBox("误差扩散抖动（照片更自然）")
        self.dither_check.setChecked(True)
        iv.addWidget(self.dither_check)
        strength_box, self.strength_slider, self.strength_value = _slider_block("抖动强度", 0, 100, 100, "%")
        iv.addWidget(strength_box)
        red_box, self.red_slider, self.red_value = _slider_block("红色灵敏度", 0, 100, 50, "%")
        iv.addWidget(red_box)
        contrast_box, self.contrast_slider, self.contrast_value = _slider_block("对比度", -40, 60, 0, "%")
        iv.addWidget(contrast_box)
        tip = QLabel("文字、截图类图片建议关闭“抖动”，笔画会更干净。\n载入图片后可切换“文字卡片”，两者互不影响。")
        tip.setObjectName("TinyHint")
        tip.setWordWrap(True)
        iv.addWidget(tip)
        iv.addStretch(1)

        # --- Text tab ---
        tv = QVBoxLayout(self.text_tab)
        tv.setContentsMargins(0, 9, 3, 0)
        tv.setSpacing(5)
        tl = QLabel("标题")
        tl.setObjectName("FieldLabel")
        tv.addWidget(tl)
        self.title_edit = QLineEdit()
        self.title_edit.setMaxLength(60)
        self.title_edit.setText("在电脑上，直接刷新。")
        self.title_edit.setPlaceholderText("输入卡片标题")
        tv.addWidget(self.title_edit)
        gap = QWidget()
        gap.setFixedHeight(5)
        tv.addWidget(gap)
        bl = QLabel("正文")
        bl.setObjectName("FieldLabel")
        tv.addWidget(bl)
        self.body_edit = QTextEdit()
        self.body_edit.setAcceptRichText(False)
        self.body_edit.setMinimumHeight(152)
        self.body_edit.setPlaceholderText("输入正文内容，支持多行…")
        self.body_edit.setPlainText(
            "BlueTag Desk 让 7.5 英寸三色墨水屏更新变得简单。\n\n"
            "选择图片、调整三色效果，点击“写入墨水屏”，"
            "不用再拿起手机。"
        )
        tv.addWidget(self.body_edit)
        red_row = QHBoxLayout()
        self.red_title_check = QCheckBox("红色标题")
        self.red_title_check.setChecked(True)
        red_row.addWidget(self.red_title_check)
        red_row.addStretch(1)
        self.reset_text_button = QPushButton("恢复示例")
        self.reset_text_button.setObjectName("LinkButton")
        self.reset_text_button.setCursor(Qt.CursorShape.PointingHandCursor)
        red_row.addWidget(self.reset_text_button)
        tv.addLayout(red_row)
        tip2 = QLabel("版面自动适配 800×480：标题最多两行，正文会按篇幅自动缩放。\n所有文字和色块都只使用黑、白、红三种墨水。")
        tip2.setObjectName("TinyHint")
        tip2.setWordWrap(True)
        tv.addWidget(tip2)
        tv.addStretch(1)

        self.left_panel = panel
        self.tabs.setCurrentIndex(1)  # open on the ready-to-use sample card
        return panel

    def _build_center_panel(self) -> QWidget:
        card = QFrame()
        card.setObjectName("PreviewCard")
        _card_shadow(card, blur=36, alpha=25, dy=10)
        outer = QVBoxLayout(card)
        outer.setContentsMargins(22, 18, 22, 20)
        outer.setSpacing(10)
        top = QHBoxLayout()
        top.setContentsMargins(2, 0, 2, 0)
        left_box = QVBoxLayout()
        left_box.setSpacing(0)
        title = QLabel("屏幕预览")
        title.setObjectName("SectionTitle")
        self.preview_subtitle = QLabel("最终三色像素  ·  800 × 480")
        self.preview_subtitle.setObjectName("SectionHint")
        left_box.addWidget(title)
        left_box.addWidget(self.preview_subtitle)
        top.addLayout(left_box)
        top.addStretch(1)
        self.preview_badge = QLabel("三色 · 黑白红")
        self.preview_badge.setStyleSheet(
            "background:#F1EADF; color:#6B6052; border-radius:11px; padding:5px 10px; font-size:11px;"
        )
        top.addWidget(self.preview_badge, 0, Qt.AlignmentFlag.AlignTop)
        outer.addLayout(top)

        self.preview_widget = PreviewWidget()
        outer.addWidget(self.preview_widget, 1)

        palette_row = QHBoxLayout()
        palette_row.setContentsMargins(2, 0, 2, 0)
        palette_row.setSpacing(12)
        for label, color, border in (("黑", "#222320", "#222320"), ("白", "#F6F3EB", "#C9BEAE"), ("红（实际偏暗砖红）", "#A33D32", "#A33D32")):
            dot = QLabel()
            dot.setFixedSize(10, 10)
            dot.setStyleSheet(f"background:{color}; border:1px solid {border}; border-radius:5px;")
            palette_row.addSpacing(1)
            palette_row.addWidget(dot)
            txt = QLabel(label)
            txt.setObjectName("TinyHint")
            palette_row.addWidget(txt)
        palette_row.addStretch(1)
        self.content_hint = QLabel("已就绪")
        self.content_hint.setObjectName("TinyHint")
        palette_row.addWidget(self.content_hint)
        outer.addLayout(palette_row)

        self.upload_button = QPushButton("写入墨水屏   →")
        self.upload_button.setObjectName("PrimaryButton")
        self.upload_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.upload_button.setToolTip("通过蓝牙把当前三色图像发送到阅读器并触发刷新")
        outer.addWidget(self.upload_button)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)
        outer.addWidget(self.progress_bar)
        self.progress_text = QLabel("准备就绪")
        self.progress_text.setObjectName("ProgressText")
        self.progress_text.setWordWrap(True)
        outer.addWidget(self.progress_text)
        return card

    def _build_right_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("Panel")
        panel.setFixedWidth(306)
        _card_shadow(panel)
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(19, 18, 19, 17)
        outer.setSpacing(11)
        head = QHBoxLayout()
        title = QLabel("设备连接")
        title.setObjectName("SectionTitle")
        head.addWidget(title)
        head.addStretch(1)
        self.status_pill = QLabel("待扫描")
        self.status_pill.setObjectName("StatusPill")
        self.status_pill.setProperty("state", "idle")
        head.addWidget(self.status_pill)
        outer.addLayout(head)

        self.device_combo = QComboBox()
        self.device_combo.addItem("自动选择最强的 EDP- 设备", None)
        self.device_combo.setToolTip("扫描后在这里选择要连接的 BlueTag 阅读器")
        outer.addWidget(self.device_combo)

        name_row = QHBoxLayout()
        name_row.setSpacing(10)
        # A tiny e-reader glyph drawn by a one-off child class would be overkill;
        # use a clean text mark on a soft ink tile.
        mark = QLabel("E\nINK")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setFixedSize(36, 42)
        mark.setStyleSheet(
            "background:#262622; color:#FAF6EE; border-radius:8px; font-family:Consolas; font-size:8px; font-weight:700;"
        )
        name_row.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        nb = QVBoxLayout()
        nb.setContentsMargins(0, 0, 0, 0)
        nb.setSpacing(1)
        self.device_name_label = QLabel("等待扫描")
        self.device_name_label.setObjectName("DeviceName")
        self.device_name_meta = QLabel("BlueTag BT750R  ·  三色 7.5″")
        self.device_name_meta.setObjectName("DeviceMeta")
        nb.addWidget(self.device_name_label)
        nb.addWidget(self.device_name_meta)
        name_row.addLayout(nb, 1)
        outer.addLayout(name_row)

        info_grid = QGridLayout()
        info_grid.setContentsMargins(0, 3, 0, 3)
        info_grid.setHorizontalSpacing(10)
        info_grid.setVerticalSpacing(8)
        info_grid.addWidget(self._info_label("电量"), 0, 0)
        battery_box = QHBoxLayout()
        battery_box.setContentsMargins(0, 0, 0, 0)
        battery_box.setSpacing(7)
        self.battery_bar = QProgressBar()
        self.battery_bar.setRange(0, 100)
        self.battery_bar.setValue(0)
        self.battery_bar.setTextVisible(False)
        self.battery_bar.setFixedHeight(5)
        self.battery_bar.setStyleSheet(
            "QProgressBar { border:none; background:#E7DED0; border-radius:3px; } "
            "QProgressBar::chunk { background:#557762; border-radius:3px; }"
        )
        battery_box.addWidget(self.battery_bar, 1)
        self.battery_value = QLabel("—")
        self.battery_value.setObjectName("InfoValue")
        self.battery_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.battery_value.setMinimumWidth(36)
        battery_box.addWidget(self.battery_value)
        info_grid.addLayout(battery_box, 0, 1)
        info_grid.addWidget(self._info_label("固件"), 1, 0)
        self.firmware_value = QLabel("—")
        self.firmware_value.setObjectName("InfoValue")
        info_grid.addWidget(self.firmware_value, 1, 1)
        info_grid.addWidget(self._info_label("蓝牙地址"), 2, 0)
        self.address_value = QLabel("—")
        self.address_value.setObjectName("InfoValueSmall")
        self.address_value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        info_grid.addWidget(self.address_value, 2, 1)
        outer.addLayout(info_grid)

        button_row = QHBoxLayout()
        button_row.setSpacing(8)
        self.scan_button = QPushButton("↻  扫描设备")
        self.scan_button.setObjectName("DarkButton")
        self.scan_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scan_button.setToolTip("扫描附近的 EDP- 设备，并读取电量与固件")
        self.check_button = QPushButton("读取状态")
        self.check_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.check_button.setToolTip("连接当前选择的设备，读取电量和固件后断开")
        button_row.addWidget(self.scan_button, 1)
        button_row.addWidget(self.check_button)
        outer.addLayout(button_row)

        log_label = QLabel("最近记录")
        log_label.setObjectName("FieldLabel")
        outer.addWidget(log_label)
        self.log_edit = QPlainTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setMaximumBlockCount(160)
        self.log_edit.setMinimumHeight(120)
        self.log_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.log_edit.setStyleSheet(
            "QPlainTextEdit { background:#F8F4EC; border:1px solid #E7DED0; border-radius:10px; "
            "padding:7px 8px; color:#6E6559; font-family:'Cascadia Mono','Consolas','Microsoft YaHei UI'; font-size:11px; }"
        )
        outer.addWidget(self.log_edit, 1)

        self.right_footnote = QLabel("请保持设备开机；刷新期间不要关闭软件。")
        self.right_footnote.setObjectName("TinyHint")
        self.right_footnote.setWordWrap(True)
        outer.addWidget(self.right_footnote)
        return panel

    @staticmethod
    def _info_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("InfoLabel")
        return label

    def _connect_signals(self) -> None:
        self.upload_button.clicked.connect(self.start_upload)
        self.open_button.clicked.connect(self.choose_image)
        self.scan_button.clicked.connect(self.start_scan)
        self.check_button.clicked.connect(self.start_check)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.fit_combo.currentIndexChanged.connect(self._schedule_preview)
        self.rotate_combo.currentIndexChanged.connect(self._schedule_preview)
        self.dither_check.toggled.connect(self._on_dither_toggled)
        self.strength_slider.valueChanged.connect(self._on_strength_changed)
        self.red_slider.valueChanged.connect(self._on_red_changed)
        self.contrast_slider.valueChanged.connect(self._on_contrast_changed)
        self.title_edit.textChanged.connect(self._schedule_preview)
        self.body_edit.textChanged.connect(self._schedule_preview)
        self.red_title_check.toggled.connect(self._schedule_preview)
        self.reset_text_button.clicked.connect(self._reset_text)
        self.device_combo.currentIndexChanged.connect(self._on_device_changed)

    # ----------------------------------------------------------- state helpers
    def _set_status(self, text: str, state: str) -> None:
        self.status_pill.setText(text)
        self.status_pill.setProperty("state", state)
        self.status_pill.style().unpolish(self.status_pill)
        self.status_pill.style().polish(self.status_pill)
        self.status_pill.update()

    def log(self, message: str) -> None:
        self.log_edit.appendPlainText(f"{time.strftime('%H:%M:%S')}  {message}")
        bar = self.log_edit.verticalScrollBar()
        QTimer.singleShot(0, lambda: bar.setValue(bar.maximum()))

    def _update_device_card(self, info: DeviceInfo | None) -> None:
        if info is None:
            self.battery_value.setText("—")
            self.battery_bar.setValue(0)
            self.firmware_value.setText("—")
            return
        if info.battery is not None:
            self.battery_value.setText(f"{info.battery}%")
            self.battery_bar.setValue(info.battery)
        else:
            self.battery_value.setText("—")
            self.battery_bar.setValue(0)
        self.firmware_value.setText(info.firmware or "—")
        self.address_value.setText(info.address)
        if info.name:
            self.device_name_label.setText(info.name)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.left_panel.setEnabled(not busy)
        self.scan_button.setEnabled(not busy)
        self.check_button.setEnabled(not busy)
        self.device_combo.setEnabled(not busy)
        self.upload_button.setEnabled((not busy) and self._result is not None)

    @Slot()
    def _on_tab_changed(self, index: int) -> None:
        self._schedule_preview()
        self.dither_check.setEnabled(index == 0)
        for w in (self.strength_slider, self.strength_value):
            w.setEnabled(index == 0 and self.dither_check.isChecked())

    def _schedule_preview(self, *args) -> None:
        if self._busy:
            return
        self._preview_timer.start()

    def _on_dither_toggled(self, checked: bool) -> None:
        enabled = checked and self.tabs.currentIndex() == 0
        self.strength_slider.setEnabled(enabled)
        self.strength_value.setEnabled(enabled)
        self._schedule_preview()

    def _on_strength_changed(self, value: int) -> None:
        self.strength_value.setText(f"{value}%")
        self._schedule_preview()

    def _on_red_changed(self, value: int) -> None:
        self.red_value.setText(f"{value}%")
        self._schedule_preview()

    def _on_contrast_changed(self, value: int) -> None:
        self.contrast_value.setText(f"{value:+d}%" if value else "0%")
        self._schedule_preview()

    def _reset_text(self) -> None:
        self.title_edit.setText("在电脑上，直接刷新。")
        self.body_edit.setPlainText(
            "BlueTag Desk 让 7.5 英寸三色墨水屏更新变得简单。\n\n"
            "选择图片、调整三色效果，点击“写入墨水屏”，"
            "不用再拿起手机。"
        )
        self.red_title_check.setChecked(True)

    # -------------------------------------------------------------- preview
    @Slot()
    def _refresh_preview(self) -> None:
        if self._busy:
            return
        cursor = self.cursor()
        self.setCursor(Qt.CursorShape.WaitCursor)
        try:
            if self.tabs.currentIndex() == 0:
                if self._source_image is None:
                    self._result = None
                    self.preview_widget.set_preview(Image.new("RGB", (SCREEN_WIDTH, SCREEN_HEIGHT), "#F6F3EB"))
                    self.preview_subtitle.setText("图片海报  ·  800 × 480")
                    self.content_hint.setText("等待选择图片")
                    self.progress_text.setText("请选择一张图片，或切到「文字卡片」")
                    self.upload_button.setEnabled(False)
                    return
                self._result = prepare_image(
                    self._source_image,
                    rotation=int(self.rotate_combo.currentData() or 0),
                    fit=self.fit_combo.currentData() or "contain",
                    dither=self.dither_check.isChecked(),
                    dither_strength=self.strength_slider.value() / 100.0,
                    red_sensitivity=self.red_slider.value() / 100.0,
                    contrast=self.contrast_slider.value() / 100.0,
                    description=self._image_name,
                )
                self.preview_subtitle.setText("图片海报  ·  最终三色像素  ·  800 × 480")
                self.content_hint.setText("图片已就绪")
            else:
                self._result = render_text_card(
                    self.title_edit.text(),
                    self.body_edit.toPlainText(),
                    red_title=self.red_title_check.isChecked(),
                )
                self.preview_subtitle.setText("文字卡片  ·  最终三色像素  ·  800 × 480")
                self.content_hint.setText("文字卡片已就绪")
            self.preview_widget.set_preview(self._result.preview)
            self.upload_button.setEnabled(not self._busy)
            if not self._busy:
                self.progress_text.setText("准备就绪：点击「写入墨水屏」发送到阅读器")
                self.progress_text.setProperty("state", "")
                self.progress_text.style().unpolish(self.progress_text)
                self.progress_text.style().polish(self.progress_text)
        except Exception as exc:
            self._result = None
            self.upload_button.setEnabled(False)
            self.progress_text.setText(f"预览生成失败：{exc}")
            self.progress_text.setProperty("state", "error")
            self.progress_text.style().unpolish(self.progress_text)
            self.progress_text.style().polish(self.progress_text)
        finally:
            self.setCursor(cursor)

    def choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择要在墨水屏上显示的图片",
            str(Path.home() / "Pictures") if (Path.home() / "Pictures").exists() else str(Path.home()),
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;所有文件 (*.*)",
        )
        if path:
            self.load_image(path)

    def load_image(self, path: str | Path) -> None:
        p = Path(path)
        try:
            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im)
                if im.mode in ("RGBA", "LA") or "transparency" in im.info:
                    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
                    rgba = im.convert("RGBA")
                    bg.alpha_composite(rgba)
                    im = bg.convert("RGB")
                else:
                    im = im.convert("RGB")
                self._source_image = im.copy()
        except (UnidentifiedImageError, OSError) as exc:
            QMessageBox.warning(self, "无法打开图片", f"无法读取这张图片：\n{p.name}\n\n{exc}")
            return
        self._image_name = p.name
        self.file_name_label.setText(f"已载入：{p.name}")
        self.file_name_label.setToolTip(str(p))
        self.tabs.setCurrentIndex(0)
        self._refresh_preview()
        self.log(f"载入图片 {p.name}")

    # ------------------------------------------------------------- workers
    def _start_worker(self, job, on_success, on_failure=None) -> None:
        if self._worker is not None:
            return
        worker = Worker(job, self)
        self._worker = worker
        worker.progress.connect(self._on_worker_progress)
        worker.succeeded.connect(on_success)
        worker.failed.connect(on_failure or self._on_worker_failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _finish_worker(self) -> None:
        self._worker = None

    @Slot(object)
    def _on_worker_progress(self, progress: UploadProgress) -> None:
        if not isinstance(progress, UploadProgress):
            return
        self._update_progress_ui(progress)

    def _update_progress_ui(self, progress: UploadProgress | None) -> None:
        if progress is None:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            return
        if progress.phase in ("settle",):
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
        elif progress.phase == "connecting":
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
        elif progress.phase == "probe":
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
        elif progress.phase == "done":
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
        else:
            if progress.total:
                self.progress_bar.setRange(0, progress.total)
                self.progress_bar.setValue(progress.current)
            else:
                self.progress_bar.setRange(0, 100)
        self.progress_text.setText(progress.message or progress.phase)
        self.progress_text.setProperty("state", "")
        self.progress_text.style().unpolish(self.progress_text)
        self.progress_text.style().polish(self.progress_text)
        if progress.phase == "transfer":
            self._set_status("正在传输", "busy")
        elif progress.phase == "refresh":
            self._set_status("正在刷新", "busy")
        elif progress.phase == "settle":
            self._set_status("准备中", "busy")
        elif progress.phase == "connecting":
            self._set_status("正在连接", "busy")
        elif progress.phase == "probe":
            self._set_status("正在读取", "busy")

    @Slot(str)
    def _on_worker_failed(self, message: str) -> None:
        self._finish_worker()
        self._set_busy(False)
        self._set_status("操作失败", "error")
        self.progress_text.setText(message)
        self.progress_text.setProperty("state", "error")
        self.progress_text.style().unpolish(self.progress_text)
        self.progress_text.style().polish(self.progress_text)
        self.log(message.replace("\n", " "))
        QMessageBox.warning(self, "操作未完成", message)

    # --------------------------------------------------------------- scan
    def start_scan(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self._set_status("正在扫描", "busy")
        self.progress_text.setText("正在等待阅读器广播（设备约每 10–20 秒广播一次）…")
        # Keep a deterministic bar here: Qt's indeterminate animation is very
        # expensive to repaint on top of the card shadows.
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.log("开始扫描附近设备")

        def job(progress_emit):
            progress_emit(UploadProgress("scan", 0, 0, "正在等待阅读器广播（约 10–20 秒）…"))
            return runner.discover(scan_timeout=30.0, connect_timeout=22.0)

        self._start_worker(job, self._on_scan_success, self._on_scan_failed)

    @Slot(object)
    def _on_scan_success(self, result) -> None:
        devices, info, err = result
        self._finish_worker()
        self._set_busy(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._devices = list(devices)
        if devices:
            self.device_combo.blockSignals(True)
            self.device_combo.clear()
            for d in devices:
                rssi = f"  ·  {d.rssi} dBm" if d.rssi > -127 else ""
                self.device_combo.addItem(f"{d.name}  ·  已找到{rssi}", (d.address, d.name))
            # _scan_impl sorts by signal strength, so index 0 is the best choice.
            self.device_combo.setCurrentIndex(0)
            self.device_combo.blockSignals(False)
            self._on_device_changed(0)
            best = devices[0]
            self.device_combo.setToolTip(f"{best.name}  {best.address}  RSSI {best.rssi} dBm")
            self.log(f"发现 {len(devices)} 台设备，已选择 {best.name}")
        else:
            self.device_combo.blockSignals(True)
            self.device_combo.clear()
            self.device_combo.addItem("自动选择最强的 EDP- 设备", None)
            self.device_combo.blockSignals(False)
            self._target_address = None
            self._target_name = None
            self._last_info = None
            self.address_value.setText("—")
            self.device_name_label.setText("等待扫描")
            self._update_device_card(None)
            self.log("未发现 EDP- 设备。请确认阅读器已开机、靠近电脑且未被手机占用。")
        if info is not None:
            self._last_info = info
            self._update_device_card(info)
            self._set_status("设备就绪", "ok")
            self.progress_text.setText(
                f"已连接 {info.name or devices[0].name}：电量 {info.battery if info.battery is not None else '未知'}%"
                f"，固件 {info.firmware or '未知'}。可以写入屏幕。"
            )
            self.log(f"设备就绪：MTU {info.mtu}，电量 {info.battery if info.battery is not None else '未知'}%，固件 {info.firmware or '未知'}")
        elif devices:
            self._set_status("已发现设备", "idle")
            self.progress_text.setText("已发现 BlueTag 设备，但读取状态失败；可以直接尝试写入。")
            if err:
                self.log("读取状态失败：" + err.replace("\n", " "))
        else:
            self._set_status("未发现设备", "error")
            self.progress_text.setText("没有发现 EDP- 设备。请确认阅读器已开机、未被手机占用并靠近电脑，然后再扫描。")

    @Slot(str)
    def _on_scan_failed(self, message: str) -> None:
        self._finish_worker()
        self._set_busy(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._set_status("扫描失败", "error")
        self.progress_text.setText(message)
        self.progress_text.setProperty("state", "error")
        self.progress_text.style().unpolish(self.progress_text)
        self.progress_text.style().polish(self.progress_text)
        self.log("扫描初始化失败：" + message.replace("\n", " "))

    def start_check(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self._set_status("正在读取", "busy")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_text.setText("正在连接并读取设备状态…")
        address = self._target_address
        name = self._target_name

        def job(progress_emit):
            return runner.probe(address, name=name, connect_timeout=22.0, scan_timeout=30.0)

        self._start_worker(job, self._on_check_success, self._on_check_failed)

    @Slot(object)
    def _on_check_success(self, info: DeviceInfo) -> None:
        self._finish_worker()
        self._set_busy(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._last_info = info
        self._update_device_card(info)
        self.address_value.setText(info.address)
        self._set_status("设备就绪", "ok")
        self.progress_text.setText(
            f"连接成功：{info.name}  ·  电量 {info.battery if info.battery is not None else '未知'}%"
            f"  ·  固件 {info.firmware or '未知'}  ·  MTU {info.mtu or '未知'}"
        )
        self.log(f"读取状态成功：{info.name}，电量 {info.battery if info.battery is not None else '未知'}%，固件 {info.firmware or '未知'}")

    @Slot(str)
    def _on_check_failed(self, message: str) -> None:
        self._finish_worker()
        self._set_busy(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._set_status("读取失败", "error")
        self.progress_text.setText(message)
        self.progress_text.setProperty("state", "error")
        self.progress_text.style().unpolish(self.progress_text)
        self.progress_text.style().polish(self.progress_text)
        self.log("读取状态失败：" + message.replace("\n", " "))

    def _on_device_changed(self, index: int) -> None:
        selected = self.device_combo.itemData(index)
        if not selected:
            self._target_address = None
            self._target_name = None
            return
        address, name = selected
        self._target_address = str(address).upper()
        self._target_name = str(name)
        self._last_info = None
        self._update_device_card(None)
        self.address_value.setText(self._target_address)
        self.device_name_label.setText(self._target_name)

    # ------------------------------------------------------------- upload
    def start_upload(self) -> None:
        if self._busy or self._result is None:
            return
        if self._worker is not None:
            return
        result = self._result
        address = self._target_address
        name = self._target_name
        self._set_busy(True)
        self.upload_button.setText("正在写入，请稍候…")
        self._set_status("正在准备", "busy")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_text.setText("正在连接阅读器并等待蓝牙就绪…")
        self.log(f"开始写入 {result.description or '当前内容'} → {name or '自动选择设备'}")

        # Let runner.upload pick a writable task directory and fall back if
        # LocalAppData is unavailable (locked-down PC, redirected profile...).
        # 打包后的程序也要经过同一回退逻辑。
        temp_dir = None if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent / ".runtime_tasks"

        def job(progress_emit):
            return runner.upload(
                result.indices.copy(),
                address=address,
                name=name,
                flip_vertical=True,
                progress=progress_emit,
                pacing=0.025,
                refresh_wait=REFRESH_WAIT_SECONDS,
                connect_timeout=22.0,
                scan_timeout=30.0,
                temp_dir=temp_dir,
            )

        self._start_worker(job, self._on_upload_success, self._on_upload_failed)

    @Slot(object)
    def _on_upload_success(self, info: DeviceInfo) -> None:
        self._finish_worker()
        self._busy = False
        self.upload_button.setText("写入墨水屏   →")
        self.left_panel.setEnabled(True)
        self.scan_button.setEnabled(True)
        self.check_button.setEnabled(True)
        self.device_combo.setEnabled(True)
        self.upload_button.setEnabled(self._result is not None)
        self._last_info = info
        self._update_device_card(info)
        self._set_status("刷新完成", "ok")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.progress_text.setText("写入完成：刷屏命令已发送，墨水屏将保持当前画面。")
        self.progress_text.setProperty("state", "ok")
        self.progress_text.style().unpolish(self.progress_text)
        self.progress_text.style().polish(self.progress_text)
        self.log("写入并刷新完成")
        # Completion is shown in the status pill, progress line and log without
        # a modal dialog, so the user can immediately edit the next card.

    @Slot(str)
    def _on_upload_failed(self, message: str) -> None:
        self._finish_worker()
        self._busy = False
        self.upload_button.setText("写入墨水屏   →")
        self.left_panel.setEnabled(True)
        self.scan_button.setEnabled(True)
        self.check_button.setEnabled(True)
        self.device_combo.setEnabled(True)
        self.upload_button.setEnabled(self._result is not None)
        self._set_status("写入失败", "error")
        self.progress_text.setText(message)
        self.progress_text.setProperty("state", "error")
        self.progress_text.style().unpolish(self.progress_text)
        self.progress_text.style().polish(self.progress_text)
        self.log("写入失败：" + message.replace("\n", " "))
        QMessageBox.warning(self, "写入未完成", message + "\n\n请确认设备已开机且没有连接手机，然后再试一次。")

    # --------------------------------------------------------------- events
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        mime = event.mimeData()
        if not self._busy and mime.hasUrls() and any(
            Path(u.toLocalFile()).suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
            for u in mime.urls()
        ):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        if self._busy:
            return
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.is_file():
                self.load_image(path)
                event.acceptProposedAction()
                break

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._worker is not None and self._worker.isRunning():
            QMessageBox.information(self, "正在操作设备", "正在写入或刷新墨水屏，请等待操作完成后再关闭软件。")
            event.ignore()
            return
        event.accept()


def _app_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(QColor("#242521"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    for i, c in enumerate(("#FFFDF8", "#B64739", "#FFFDF8")):
        p.setBrush(QColor(c))
        p.drawEllipse(QPointF(18 + 14 * i, 29), 5.5, 5.5)
    p.setBrush(QColor("#B64739"))
    p.drawRoundedRect(QRectF(15, 45, 34, 4), 2, 2)
    p.end()
    return QIcon(pm)


def create_app(argv: list[str] | None = None) -> QApplication:
    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setWindowIcon(_app_icon())
    app.setStyleSheet(QSS)
    font = QFont("Microsoft YaHei UI", 10)
    app.setFont(font)
    return app


def main() -> int:
    app = create_app()
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
