# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""BlueTag Desk launcher entry point built by PyInstaller."""
from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path


def _write_startup_log(text: str) -> None:
    try:
        raw = os.environ.get("BLUETAG_STARTUP_LOG")
        log = Path(raw) if raw else Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "BlueTagDesk" / "startup.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    except Exception:
        pass


def _hide_own_console() -> None:
    """Keep the reliable console-subsystem launcher but hide its fresh window."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        user32 = ctypes.windll.user32
        hwnd = kernel32.GetConsoleWindow()
        if not hwnd:
            return
        # If a terminal launched us it shares its console with at least one
        # other process; never hide the user's terminal.  A double-click starts
        # a fresh console containing only this process, which we hide at once.
        buffer = (ctypes.c_uint32 * 2)()
        count = kernel32.GetConsoleProcessList(buffer, 2)
        if count <= 1:
            user32.ShowWindow(hwnd, 0)  # SW_HIDE
    except Exception:
        pass


if __name__ == "__main__":
    # A windowed PyInstaller executable has no console: Python sets stdout and
    # stderr to None.  Some third-party imports write diagnostics there, so
    # provide harmless streams and keep a small startup log for field issues.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    try:
        _hide_own_console()
        _write_startup_log("starting BlueTag Desk")
        from bluetag.gui import main
        _write_startup_log("GUI imported")
        code = main()
        _write_startup_log(f"GUI exited with code {code}")
        raise SystemExit(code)
    except SystemExit:
        raise
    except BaseException:
        _write_startup_log(traceback.format_exc())
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(None, "BlueTag Desk 启动失败", "软件启动遇到问题。\n\n" + traceback.format_exc()[-1800:])
        except Exception:
            pass
        raise
