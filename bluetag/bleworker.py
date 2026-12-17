# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Child-process entry point for BlueTag BLE operations.

This module intentionally imports no Qt and emits a tiny JSON-lines protocol on
stdout, prefixed so stray library messages are ignored by the parent.
"""
from __future__ import annotations

import asyncio
import json
import sys
import traceback
from typing import Any

import numpy as np

from .device import (
    BlueTagError,
    discover_and_probe,
    probe_device,
    scan_devices,
    upload_indices_to_device,
)

PREFIX = "@@BLUETAG@@"


def emit(event_type: str, data: Any = None, message: str | None = None) -> None:
    payload: dict[str, Any] = {"type": event_type}
    if data is not None:
        payload["data"] = data
    if message is not None:
        payload["message"] = message
    # ASCII-only JSON is independent of the child's console code page.  Without
    # this, a packaged worker on a GBK/legacy Windows pipe encodes Chinese
    # progress strings as GBK while the parent decodes UTF-8 and shows mojibake.
    print(PREFIX + json.dumps(payload, ensure_ascii=True), flush=True)


async def _scan(payload: dict[str, Any]) -> Any:
    devices = await scan_devices(timeout=float(payload.get("timeout", 30.0)))
    return [d.__dict__ for d in devices]


async def _discover(payload: dict[str, Any]) -> Any:
    devices, info, error = await discover_and_probe(
        scan_timeout=float(payload.get("scan_timeout", 30.0)),
        connect_timeout=float(payload.get("connect_timeout", 22.0)),
    )
    return {
        "devices": [d.__dict__ for d in devices],
        "info": info.__dict__ if info is not None else None,
        "error": error,
    }


async def _probe(payload: dict[str, Any]) -> Any:
    info = await probe_device(
        address=payload.get("address"),
        name=payload.get("name") or None,
        timeout=float(payload.get("timeout", 22.0)),
        scan_timeout=float(payload.get("scan_timeout", 30.0)),
    )
    return info.__dict__


async def _upload(payload: dict[str, Any]) -> Any:
    indices = np.load(payload["indices"], allow_pickle=False)
    info = await upload_indices_to_device(
        indices,
        address=payload.get("address"),
        name=payload.get("name") or None,
        flip_vertical=bool(payload.get("flip_vertical", True)),
        pacing=float(payload.get("pacing", 0.025)),
        refresh_wait=float(payload.get("refresh_wait", 10.0)),
        connect_timeout=float(payload.get("connect_timeout", 22.0)),
        scan_timeout=float(payload.get("scan_timeout", 30.0)),
        progress=lambda p: emit("progress", p.__dict__),
    )
    return info.__dict__


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        emit("error", message="蓝牙后台任务参数不正确")
        return 2
    operation, raw_payload = argv
    try:
        payload = json.loads(raw_payload)
        operation_fn = {"scan": _scan, "discover": _discover, "probe": _probe, "upload": _upload}.get(operation)
        if operation_fn is None:
            raise BlueTagError(f"未知蓝牙操作：{operation}")
        result = asyncio.run(operation_fn(payload))
        emit("result", result)
        return 0
    except BlueTagError as exc:
        emit("error", message=str(exc))
        return 2
    except Exception:
        # Keep a compact diagnostic on stderr as well; the parent includes the
        # last non-protocol lines only if it receives no structured error.
        traceback.print_exc(file=sys.stderr)
        emit("error", message="蓝牙操作失败，请检查阅读器与电脑的蓝牙连接后重试。")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
