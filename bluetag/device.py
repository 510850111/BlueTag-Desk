# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Bluetooth transport and high-level device operations for BlueTag."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Callable

import numpy as np

from .protocol import (
    BATTERY_LEVEL_UUID,
    CHUNK_SIZE,
    CONNECT_SETTLE_SECONDS,
    DEVICE_NAME_PREFIX,
    REFRESH_COMMAND,
    REFRESH_WAIT_SECONDS,
    SERVICE_UUID,
    WRITE_UUID,
    ColorPlanes,
    build_upload_packets,
    pack_index_planes,
)


class BlueTagError(RuntimeError):
    """A user-facing error while scanning, connecting or uploading."""


@dataclass
class ScannedDevice:
    name: str
    address: str
    rssi: int = -127


@dataclass
class DeviceInfo:
    name: str = ""
    address: str = ""
    mtu: int = 0
    battery: int | None = None
    firmware: str | None = None
    model: str | None = None
    manufacturer: str | None = None


@dataclass
class UploadProgress:
    phase: str
    current: int = 0
    total: int = 0
    message: str = ""

    @property
    def fraction(self) -> float:
        if self.phase == "done":
            return 1.0
        if self.total <= 0:
            return 0.0
        return max(0.0, min(1.0, self.current / self.total))


ProgressFn = Callable[[UploadProgress], None]


def _decode_string(value: bytes | bytearray) -> str:
    return bytes(value).decode("utf-8", "replace").rstrip("\x00 ").strip()


async def _scan_impl(
    timeout: float = 30.0,
    *,
    prefix: str | None = DEVICE_NAME_PREFIX,
    include_addresses: set[str] | None = None,
) -> tuple[list[ScannedDevice], dict[str, Any]]:
    """Continuous advertisement watcher; also keeps the raw bleak devices.

    BT750R sends short advertisement bursts roughly every 10-20 seconds.  A
    plain `BleakScanner.discover(timeout=6)` therefore misses it regularly.
    We stay subscribed until the first matching burst and keep the actual
    `BLEDevice` objects so the caller can connect immediately in this process.
    """
    from bleak import BleakScanner

    include_addresses = {a.upper() for a in (include_addresses or set())}
    found: dict[str, ScannedDevice] = {}
    raw_devices: dict[str, Any] = {}
    loop = asyncio.get_running_loop()
    done = asyncio.Event()
    early_flush_scheduled = False

    def on_advertisement(device, advertisement) -> None:
        nonlocal early_flush_scheduled
        name = (device.name or getattr(advertisement, "local_name", "") or "").strip()
        address = str(device.address).upper()
        address_ok = address in include_addresses
        name_ok = prefix is None or name.upper().startswith(prefix.upper())
        if not (prefix is None or name_ok or address_ok):
            return
        rssi = int(getattr(advertisement, "rssi", -127) or -127)
        found[address] = ScannedDevice(name=name or "未命名设备", address=address, rssi=rssi)
        raw_devices[address] = device
        if not early_flush_scheduled:
            early_flush_scheduled = True
            loop.call_later(1.0, done.set)

    scanner = BleakScanner(on_advertisement)
    await asyncio.wait_for(scanner.start(), timeout=max(2.0, min(timeout, 12.0)))
    try:
        await asyncio.wait_for(done.wait(), timeout=timeout)
    except asyncio.TimeoutError:
        pass
    finally:
        try:
            await asyncio.wait_for(scanner.stop(), timeout=5.0)
        except Exception:
            pass
    ordered = sorted(found.values(), key=lambda x: (-x.rssi, x.name))
    return ordered, raw_devices


async def scan_devices(
    timeout: float = 30.0,
    *,
    prefix: str | None = DEVICE_NAME_PREFIX,
    include_addresses: set[str] | None = None,
) -> list[ScannedDevice]:
    """Listen continuously for advertisements and return matching devices."""
    found, _ = await _scan_impl(timeout, prefix=prefix, include_addresses=include_addresses)
    return found


class BlueTagClient:
    """Thin asynchronous wrapper around bleak for the BT750R tri-colour model."""

    def __init__(self) -> None:
        self.client: Any = None
        self.info = DeviceInfo()
        self._selected_name: str = ""
        self._selected_address: str = ""

    @property
    def connected(self) -> bool:
        return self.client is not None and bool(self.client.is_connected)

    async def _open_client(self, target: Any, timeout: float) -> None:
        """Open a connection to a bleak BLEDevice/address using uncached GATT."""
        from bleak import BleakClient

        client = None
        try:
            # Give the WinRT advertisement watcher a moment to release the
            # radio after scanner.stop() before creating the GATT session.
            await asyncio.sleep(0.3)
            # On Windows the cached service table can report "Unreachable"
            # after the peripheral went idle.  Uncached discovery works and
            # was verified against this BT750R (about 7 seconds to services).
            client = BleakClient(
                target,
                timeout=timeout,
                winrt={"use_cached_services": False},
            )
            await asyncio.wait_for(client.connect(), timeout=timeout + 4.0)
            self.client = client
        except Exception:
            if client is not None:
                try:
                    await asyncio.wait_for(client.disconnect(), timeout=2.0)
                except Exception:
                    pass
            self.client = None
            raise

    @staticmethod
    def _choose_discovered(
        devices: list[ScannedDevice],
        raw_devices: dict[str, Any],
        *,
        name: str | None = None,
        address: str | None = None,
    ) -> ScannedDevice | None:
        """Pick an explicit address/name, otherwise the strongest EDP- reader."""
        if not raw_devices:
            return None
        candidates = [d for d in devices if d.address in raw_devices]
        if address:
            return next((d for d in candidates if d.address.upper() == address.upper()), None)
        if name:
            return next((d for d in candidates if d.name.upper() == name.upper()), None)
        return candidates[0] if candidates else None

    async def connect_discovered(
        self,
        devices: list[ScannedDevice],
        raw_devices: dict[str, Any],
        *,
        name: str | None = None,
        address: str | None = None,
        connect_timeout: float = 22.0,
        allow_rescan: bool = True,
        scan_timeout: float = 25.0,
    ) -> DeviceInfo:
        """Connect immediately using the BLE device object that just advertised.

        Connecting by address string after a scan finished was observed to
        fail with "GATT services: Unreachable" on Windows.  Keeping the live
        scan object in this same worker process makes the connection reliable.
        """
        if self.connected:
            return self.info
        selected = self._choose_discovered(devices, raw_devices, name=name, address=address)
        if selected is None:
            raise BlueTagError("没有发现可连接的 BlueTag 设备")
        self._selected_name = selected.name
        self._selected_address = selected.address.upper()
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                await self._open_client(raw_devices[selected.address], connect_timeout)
                return await self.read_info()
            except Exception as exc:
                last_error = exc
                if attempt == 0 and allow_rescan:
                    more, more_raw = await _scan_impl(timeout=scan_timeout)
                    new_selected = self._choose_discovered(more, more_raw, name=name, address=address)
                    if new_selected is not None:
                        devices, raw_devices = more, more_raw
                        selected = new_selected
                        self._selected_name = selected.name
                        self._selected_address = selected.address.upper()
                        continue
                break
        raise BlueTagError(
            "已经发现阅读器，但建立 GATT 连接失败。请确认手机 APP 已完全退出、"
            "Windows 的“添加设备”窗口已关闭，然后重试。"
        ) from last_error

    async def connect_via_scan(
        self,
        *,
        name: str | None = None,
        address: str | None = None,
        scan_timeout: float = 30.0,
        connect_timeout: float = 22.0,
    ) -> DeviceInfo:
        """Wait for one advertisement burst, then connect in the same process."""
        if self.connected:
            return self.info
        devices, raw_devices = await _scan_impl(timeout=scan_timeout)
        if not raw_devices:
            raise BlueTagError(
                "没有等到阅读器的蓝牙广播。请确认阅读器已开机且没有被手机 APP 占用，"
                "然后重试。"
            )
        return await self.connect_discovered(
            devices,
            raw_devices,
            name=name,
            address=address,
            connect_timeout=connect_timeout,
            allow_rescan=True,
        )

    async def read_info(self) -> DeviceInfo:
        if not self.connected:
            raise BlueTagError("阅读器尚未连接")
        c = self.client
        info = DeviceInfo(name=self._selected_name, address=self._selected_address)
        info.mtu = int(getattr(c, "mtu_size", 0) or 0)
        # On Windows the BLE transport address is stable and may differ from the
        # address formatting on other platforms; keep what bleak reports.
        try:
            info.address = str(c.address).upper()
        except Exception:
            pass
        try:
            services = c.services
            for service in services:
                if service.uuid.lower().startswith("00001800"):
                    for ch in service.characteristics:
                        if ch.uuid.lower().startswith("00002a00"):
                            value = _decode_string(await c.read_gatt_char(ch))
                            if value:
                                info.name = value
        except Exception:
            pass
        try:
            battery = bytes(await c.read_gatt_char(BATTERY_LEVEL_UUID))
            if battery:
                info.battery = int(battery[0])
        except Exception:
            pass
        for attr, uuid in (
            ("firmware", "00002a26-0000-1000-8000-00805f9b34fb"),
            ("model", "00002a24-0000-1000-8000-00805f9b34fb"),
            ("manufacturer", "00002a29-0000-1000-8000-00805f9b34fb"),
        ):
            try:
                value = _decode_string(await c.read_gatt_char(uuid))
            except Exception:
                continue
            # Some firmware exposes placeholder strings instead of real values.
            if value and value.replace("_", "").lower() not in {"modelnumber", "serialnumber", "manufacturername"}:
                setattr(info, attr, value)
        self.info = info
        return info

    async def disconnect(self) -> None:
        c, self.client = self.client, None
        if c is not None:
            try:
                if c.is_connected:
                    await c.disconnect()
            except Exception:
                pass

    async def _sleep_with_progress(
        self,
        seconds: float,
        *,
        phase: str,
        current: int,
        total: int,
        progress: ProgressFn | None,
        message: str,
    ) -> None:
        end = time.monotonic() + seconds
        while True:
            if progress:
                progress(UploadProgress(phase, current, total, message))
            remaining = end - time.monotonic()
            if remaining <= 0:
                return
            await asyncio.sleep(min(0.25, remaining))

    async def upload_planes(
        self,
        planes: ColorPlanes,
        *,
        progress: ProgressFn | None = None,
        pacing: float = 0.025,
        settle_seconds: float = CONNECT_SETTLE_SECONDS,
        refresh_wait: float = REFRESH_WAIT_SECONDS,
        keep_connected: bool = False,
    ) -> DeviceInfo:
        """Send both bit planes, trigger refresh, then wait before disconnecting."""
        if not self.connected:
            raise BlueTagError("阅读器尚未连接")
        c = self.client
        if len(planes.mono) != 48000 or len(planes.red) != 48000:
            raise BlueTagError("图像数据大小不正确，需要 800×480 的黑、红位平面")

        write_char = None
        for service in c.services:
            if service.uuid.lower() == SERVICE_UUID.lower():
                write_char = next(
                    (ch for ch in service.characteristics if ch.uuid.lower() == WRITE_UUID.lower()),
                    None,
                )
        if write_char is None:
            raise BlueTagError("没有找到阅读器的写入特征（FFE2），设备型号可能不兼容")
        if "write-without-response" not in write_char.properties and "write" not in write_char.properties:
            raise BlueTagError("阅读器的 FFE2 特征不支持写入")

        # Windows reports a 247-byte ATT MTU for this device; its usable payload
        # is 244 bytes, so the app's 239-byte page + 4-byte header + checksum is
        # exactly one notification-sized write.  Adapt only if a stack negotiates
        # a smaller MTU; the page size travels in every packet header.
        max_write = int(getattr(write_char, "max_write_without_response_size", 0) or 0)
        chunk_size = CHUNK_SIZE
        if max_write and max_write < CHUNK_SIZE + 5:
            chunk_size = max(16, min(CHUNK_SIZE, max_write - 5))
        packets = build_upload_packets(planes, chunk_size=chunk_size)
        total = len(packets)

        await self._sleep_with_progress(
            settle_seconds,
            phase="settle",
            current=0,
            total=total,
            progress=progress,
            message="正在等待阅读器进入接收状态…",
        )

        # BT750R advertises write-without-response; use response=True only if a
        # future compatible device lacks it but supports acknowledged writes.
        response_arg = "write-without-response" not in write_char.properties

        try:
            for index, packet in enumerate(packets):
                if packet == REFRESH_COMMAND:
                    await c.write_gatt_char(WRITE_UUID, packet, response=response_arg)
                    if progress:
                        progress(
                            UploadProgress(
                                "refresh",
                                index + 1,
                                total,
                                "图像已发送，正在刷新墨水屏并等待设备稳定…",
                            )
                        )
                    await self._sleep_with_progress(
                        refresh_wait,
                        phase="refresh",
                        current=index + 1,
                        total=total,
                        progress=progress,
                        message="屏幕正在刷新，请勿断电或关闭软件…",
                    )
                else:
                    await asyncio.wait_for(
                        c.write_gatt_char(WRITE_UUID, packet, response=response_arg),
                        timeout=10.0,
                    )
                    if progress:
                        # 1-based writes, so the bar starts moving immediately.
                        message = (
                            "正在传输黑色通道…"
                            if packet and packet[0] == 0x13
                            else "正在传输红色通道…"
                        )
                        if packet.startswith(b"\x50\x00"):
                            message = "正在发送刷新命令…"
                        progress(UploadProgress("transfer", index + 1, total, message))
                    if pacing and index + 1 < total:
                        await asyncio.sleep(pacing)
            if progress:
                progress(UploadProgress("done", total, total, "刷新命令已执行，等待时间结束。"))
            return await self.read_info()
        except BlueTagError:
            raise
        except Exception as exc:
            raise BlueTagError(
                "传输中断。请保持阅读器开机并在电脑附近，然后重新发起写入。"
            ) from exc
        finally:
            if not keep_connected:
                await self.disconnect()

    async def upload_indices(
        self,
        indices: np.ndarray,
        *,
        flip_vertical: bool = True,
        progress: ProgressFn | None = None,
        **kwargs: Any,
    ) -> DeviceInfo:
        planes = pack_index_planes(indices, flip_vertical=flip_vertical)
        return await self.upload_planes(planes, progress=progress, **kwargs)


async def discover_and_probe(
    *,
    name: str | None = None,
    scan_timeout: float = 30.0,
    connect_timeout: float = 22.0,
) -> tuple[list[ScannedDevice], DeviceInfo | None, str | None]:
    """Scan in this worker, connect using the live BLEDevice, then read status."""
    client = BlueTagClient()
    devices: list[ScannedDevice] = []
    try:
        devices, raw_devices = await _scan_impl(timeout=scan_timeout)
        if not raw_devices:
            return devices, None, None
        try:
            info = await client.connect_discovered(
                devices,
                raw_devices,
                name=name,
                connect_timeout=connect_timeout,
                allow_rescan=True,
            )
            return devices, info, None
        except BlueTagError as exc:
            return devices, None, str(exc)
    finally:
        await client.disconnect()


async def probe_device(
    address: str | None = None,
    *,
    name: str | None = None,
    timeout: float = 22.0,
    scan_timeout: float = 30.0,
) -> DeviceInfo:
    client = BlueTagClient()
    try:
        return await client.connect_via_scan(
            name=name,
            address=address,
            scan_timeout=scan_timeout,
            connect_timeout=timeout,
        )
    finally:
        await client.disconnect()


async def upload_indices_to_device(
    indices: np.ndarray,
    *,
    address: str | None = None,
    name: str | None = None,
    flip_vertical: bool = True,
    progress: ProgressFn | None = None,
    connect_timeout: float = 22.0,
    scan_timeout: float = 30.0,
    **kwargs: Any,
) -> DeviceInfo:
    """Scan, connect with the live BLE object, upload, refresh and disconnect."""
    client = BlueTagClient()
    try:
        if progress:
            progress(UploadProgress("connecting", 0, 0, "正在等待阅读器广播并建立连接（约 10–30 秒）…"))
        await client.connect_via_scan(
            name=name,
            address=address,
            scan_timeout=scan_timeout,
            connect_timeout=connect_timeout,
        )
        return await client.upload_indices(indices, flip_vertical=flip_vertical, progress=progress, **kwargs)
    finally:
        await client.disconnect()
