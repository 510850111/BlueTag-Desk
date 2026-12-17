# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Blocking BLE operations backed by a killable, short-lived worker process.

Windows' WinRT BLE calls do not always honour asyncio cancellation when a
device is asleep or occupied by another app.  Running each BLE operation in a
child process lets the GUI stay responsive and enforce a hard timeout without
leaving a wedged Qt background thread behind.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from .device import BlueTagError, DeviceInfo, ScannedDevice, UploadProgress

EVENT_PREFIX = "@@BLUETAG@@"
ProgressFn = Callable[[UploadProgress], None]


def _worker_command(operation: str, payload: dict[str, Any]) -> list[str]:
    if getattr(sys, "frozen", False):
        # The windowed GUI ships a small console-subsystem worker executable
        # beside it.  CREATE_NO_WINDOW hides that worker's console entirely.
        sibling = Path(sys.executable).with_name("BlueTagWorker") / "BlueTagWorker.exe"
        if sibling.is_file():
            return [str(sibling), operation, json.dumps(payload, ensure_ascii=False)]
        raise BlueTagError("缺少 BlueTagWorker 组件，请重新解压完整的程序包。")
    return [sys.executable, "-m", "bluetag.bleworker", operation, json.dumps(payload, ensure_ascii=False)]


def _creation_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def _run_worker(
    operation: str,
    payload: dict[str, Any],
    *,
    timeout: float,
    progress: ProgressFn | None = None,
) -> Any:
    """Run one worker operation, parsing marker-prefixed JSON lines."""
    cmd = _worker_command(operation, payload)
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=_creation_flags(),
        )
    except OSError as exc:
        raise BlueTagError(f"无法启动蓝牙后台任务：{exc}") from exc

    lines: queue.Queue[str | None] = queue.Queue()

    def _reader() -> None:
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                lines.put(line.rstrip("\r\n"))
        finally:
            lines.put(None)

    threading.Thread(target=_reader, name="bluetag-worker-reader", daemon=True).start()
    deadline = time.monotonic() + timeout
    result: Any = None
    error: str | None = None
    finished = False
    tail: list[str] = []
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            line = lines.get(timeout=min(0.25, remaining))
        except queue.Empty:
            continue
        if line is None:
            finished = True
            break
        if line.startswith(EVENT_PREFIX):
            try:
                event = json.loads(line[len(EVENT_PREFIX):])
            except json.JSONDecodeError:
                continue
            kind = event.get("type")
            if kind == "progress" and progress is not None:
                data = event.get("data", {})
                try:
                    progress(UploadProgress(**data))
                except Exception:
                    pass
            elif kind == "result":
                result = event.get("data")
            elif kind == "error":
                error = str(event.get("message") or "蓝牙操作失败")
        elif line.strip():
            tail.append(line)

    if not finished:
        try:
            proc.terminate()
            proc.wait(timeout=1.5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            proc.wait(timeout=2)
        except Exception:
            pass
        if proc.stdout is not None:
            try:
                proc.stdout.close()
            except OSError:
                pass
        raise BlueTagError(
            "蓝牙操作超时。请确认阅读器已开机、在电脑附近且没有被手机连接，"
            "然后再试一次。"
        )
    try:
        proc.wait(timeout=2)
    except Exception:
        pass
    if proc.stdout is not None:
        try:
            proc.stdout.close()
        except OSError:
            pass
    if error:
        raise BlueTagError(error)
    if result is None:
        detail = "\n".join(tail[-6:]).strip()
        if "Bluetooth" in detail or "WinRT" in detail or "winrt" in detail:
            raise BlueTagError("蓝牙不可用，请确认电脑蓝牙已开启后重试。")
        raise BlueTagError("蓝牙后台任务异常结束" + (f"：{detail}" if detail else "。"))
    return result


def scan(timeout: float = 30.0) -> list[ScannedDevice]:
    data = _run_worker("scan", {"timeout": timeout}, timeout=timeout + 14.0)
    return [ScannedDevice(**item) for item in data]


def discover(
    scan_timeout: float = 30.0,
    connect_timeout: float = 22.0,
) -> tuple[list[ScannedDevice], DeviceInfo | None, str | None]:
    """Scan and, when found, connect in the same worker using the live device."""
    payload = {"scan_timeout": scan_timeout, "connect_timeout": connect_timeout}
    data = _run_worker("discover", payload, timeout=2.0 * scan_timeout + 2.0 * connect_timeout + 20.0)
    return (
        [ScannedDevice(**item) for item in data.get("devices", [])],
        DeviceInfo(**data["info"]) if data.get("info") else None,
        data.get("error"),
    )


def probe(
    address: str | None = None,
    *,
    name: str | None = None,
    connect_timeout: float = 22.0,
    scan_timeout: float = 30.0,
) -> DeviceInfo:
    payload = {
        "address": address,
        "name": name,
        "timeout": connect_timeout,
        "scan_timeout": scan_timeout,
    }
    data = _run_worker("probe", payload, timeout=2.0 * scan_timeout + 2.0 * connect_timeout + 20.0)
    return DeviceInfo(**data)


def upload(
    indices: np.ndarray,
    *,
    address: str | None = None,
    name: str | None = None,
    flip_vertical: bool = True,
    pacing: float = 0.025,
    refresh_wait: float = 10.0,
    connect_timeout: float = 22.0,
    scan_timeout: float = 30.0,
    progress: ProgressFn | None = None,
    temp_dir: str | Path | None = None,
) -> DeviceInfo:
    """Save indices, run the upload worker and clean up the temporary file."""
    if temp_dir is not None:
        directory = Path(temp_dir)
        directory.mkdir(parents=True, exist_ok=True)
    else:
        candidates = [
            Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "BlueTagDesk" / "tasks",
            Path(tempfile.gettempdir()) / "BlueTagDesk" / "tasks",
            Path(__file__).resolve().parent.parent / ".runtime_tasks",
        ]
        directory = None
        for candidate in candidates:
            try:
                candidate.mkdir(parents=True, exist_ok=True)
                probe_file = candidate / f".write-test-{os.getpid()}"
                probe_file.write_bytes(b"ok")
                probe_file.unlink(missing_ok=True)
                directory = candidate
                break
            except OSError:
                continue
        if directory is None:
            raise BlueTagError("没有可写的临时目录，无法准备上传数据。")
    temp_path = directory / f"upload-{os.getpid()}-{int(time.time() * 1000)}.npy"
    np.save(temp_path, np.asarray(indices, dtype=np.uint8))
    payload = {
        "indices": str(temp_path),
        "address": address,
        "name": name,
        "flip_vertical": flip_vertical,
        "pacing": pacing,
        "refresh_wait": refresh_wait,
        "connect_timeout": connect_timeout,
        "scan_timeout": scan_timeout,
    }
    # Two discovery attempts + connection setup + settle + paced writes +
    # refresh hold, with headroom for process startup and slow stacks.
    hard_timeout = 2.0 * scan_timeout + 2.0 * connect_timeout + 20.0 + 407 * (pacing + 0.18) + refresh_wait + 25.0
    try:
        data = _run_worker("upload", payload, timeout=hard_timeout, progress=progress)
        return DeviceInfo(**data)
    finally:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
