# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Command-line companion for diagnostics and scripted refreshes."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from . import runner
from .device import BlueTagError, UploadProgress
from .image_studio import (
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    prepare_image,
    render_text_card,
)
from .protocol import build_upload_packets, packet_summary, pack_index_planes


def _print_progress(progress: UploadProgress) -> None:
    if progress.phase == "refresh":
        # Avoid spamming a new line for each timer tick during the 10 s wait.
        return
    pct = int(round(progress.fraction * 100))
    label = progress.message or progress.phase
    print(f"\r[{pct:3d}%] {label:<38}", end="", flush=True)
    if progress.phase == "done":
        print()


def _cmd_scan(args: argparse.Namespace) -> int:
    devices = runner.scan(timeout=args.timeout)
    if args.json:
        print(json.dumps([d.__dict__ for d in devices], ensure_ascii=False, indent=2))
    elif not devices:
        print("没有发现 EDP- 开头的 BlueTag 设备。请确认设备已开机并靠近电脑。")
    else:
        for d in devices:
            rssi = f"{d.rssi} dBm" if d.rssi > -127 else "信号未知"
            print(f"{d.name}\t{d.address}\t{rssi}")
    return 0 if devices else 2


def _cmd_info(args: argparse.Namespace) -> int:
    info = runner.probe(
        address=args.address,
        name=args.name,
        connect_timeout=min(20.0, args.timeout),
    )
    print(f"设备：{info.name}")
    print(f"地址：{info.address}")
    print(f"MTU：{info.mtu or '未知'}")
    print(f"电量：{info.battery if info.battery is not None else '未知'}"
          + ("%" if info.battery is not None else ""))
    print(f"固件：{info.firmware or '未知'}")
    if args.json:
        print(json.dumps(info.__dict__, ensure_ascii=False, indent=2))
    return 0


def _upload(indices, args: argparse.Namespace) -> int:
    planes = pack_index_planes(indices, flip_vertical=args.flip_vertical)
    if args.dry_run:
        print(f"尺寸：{SCREEN_WIDTH}×{SCREEN_HEIGHT}；方向翻转：{args.flip_vertical}")
        print("写入包摘要：", packet_summary(build_upload_packets(planes)))
        print("未连接设备（--dry-run）。")
        return 0
    print("准备连接阅读器…")
    try:
        info = runner.upload(
            indices,
            address=args.address,
            name=args.name,
            flip_vertical=args.flip_vertical,
            progress=_print_progress,
            pacing=args.pacing,
            refresh_wait=args.refresh_wait,
            connect_timeout=22.0,
            scan_timeout=30.0,
        )
    except BlueTagError as exc:
        print(f"\n失败：{exc}", file=sys.stderr)
        return 2
    print(f"完成：已发送刷屏命令并等待 {args.refresh_wait:g} 秒；设备 {info.name} 电量 {info.battery if info.battery is not None else '未知'}%。")
    return 0


def _cmd_upload(args: argparse.Namespace) -> int:
    path = Path(args.image)
    if not path.is_file():
        print(f"找不到图片：{path}", file=sys.stderr)
        return 2
    try:
        with Image.open(path) as image:
            result = prepare_image(
                image,
                rotation=args.rotate,
                fit=args.fit,
                dither=not args.no_dither,
                red_sensitivity=args.red,
                brightness=args.brightness,
                contrast=args.contrast,
                description=str(path),
            )
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        print(f"无法读取图片：{exc}", file=sys.stderr)
        return 2
    if args.save_preview:
        result.preview.save(args.save_preview)
        print(f"预览已保存：{args.save_preview}")
    return _upload(result.indices, args)


def _cmd_text(args: argparse.Namespace) -> int:
    result = render_text_card(args.title, args.body, red_title=not args.no_red_title)
    if args.save_preview:
        result.preview.save(args.save_preview)
        print(f"预览已保存：{args.save_preview}")
    return _upload(result.indices, args)


def _add_upload_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--name", default=None, help="按设备名精确选择（默认选信号最强的 EDP- 设备）")
    p.add_argument("--address", default=None, help="BLE 地址；默认等待 EDP- 设备广播后连接（约 10–30 秒）")
    p.add_argument("--no-flip-vertical", dest="flip_vertical", action="store_false",
                   help="不按 BT750R 官方三色配置做垂直翻转（仅排查方向时用）")
    p.set_defaults(flip_vertical=True)
    p.add_argument("--pacing", type=float, default=0.025, help="蓝牙包之间的间隔秒数（默认 0.025）")
    p.add_argument("--refresh-wait", type=float, default=10.0, help="发送刷新命令后保持连接等待的秒数")
    p.add_argument("--dry-run", action="store_true", help="只生成并统计数据包，不连接设备")
    p.add_argument("--save-preview", metavar="PNG", help="把最终三色预览保存到指定 PNG")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bluetag",
        description="BlueTag BT750R 三色墨水屏桌面工具（命令行诊断版）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="扫描附近的 EDP- BlueTag 设备")
    p.add_argument("--timeout", type=float, default=30.0, help="持续监听的秒数（设备约每 10–20 秒广播一次）")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_cmd_scan)

    p = sub.add_parser("info", help="连接并读取电量、固件与 MTU")
    p.add_argument("--address", default=None)
    p.add_argument("--name", default=None, help="按设备名精确选择（默认选信号最强的 EDP- 设备）")
    p.add_argument("--timeout", type=float, default=20.0, help="单次连接等待秒数")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_cmd_info)

    p = sub.add_parser("upload", help="把图片转换为三色并写入墨水屏")
    p.add_argument("image", help="PNG/JPG/BMP/WebP 图片路径")
    p.add_argument("--fit", choices=("contain", "cover", "stretch"), default="contain")
    p.add_argument("--rotate", type=int, default=0, choices=(0, 90, 180, 270))
    p.add_argument("--red", type=float, default=0.5, help="红色灵敏度 0..1（默认 0.5）")
    p.add_argument("--brightness", type=float, default=0.0, help="亮度微调 -1..1（默认 0）")
    p.add_argument("--contrast", type=float, default=0.0, help="对比度微调 -0.5..1（默认 0）")
    p.add_argument("--no-dither", action="store_true", help="关闭误差扩散抖动（文字图更清晰）")
    _add_upload_options(p)
    p.set_defaults(func=_cmd_upload)

    p = sub.add_parser("text", help="生成一张三色文字卡片并写入")
    p.add_argument("--title", default="在电脑上，直接刷新。")
    p.add_argument("--body", default="BlueTag Desk 让 7.5 英寸三色墨水屏更新变得简单。\n\n选择图片、调整三色效果，点击“写入墨水屏”即可。")
    p.add_argument("--no-red-title", action="store_true")
    _add_upload_options(p)
    p.set_defaults(func=_cmd_text)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        print("\n已取消。", file=sys.stderr)
        return 130
    except BlueTagError as exc:
        print(f"失败：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
