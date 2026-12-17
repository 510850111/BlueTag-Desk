# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""BlueTag BT750R tri-colour BLE transfer protocol.

The implementation follows the older, uncompressed tri-colour path used by the
official app for the 7.5-inch 800×480 profile.  Each screen is two 1-bit
planes (monochrome and red), packed in top-to-bottom rows that are vertically
reversed relative to the editor's landscape preview.  See docs/协议分析.md
for the evidence and byte-level format.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np

from .image_studio import INK_RED, INK_WHITE, SCREEN_HEIGHT, SCREEN_WIDTH

SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "0000ffe2-0000-1000-8000-00805f9b34fb"
BATTERY_SERVICE_UUID = "0000180f-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL_UUID = "00002a19-0000-1000-8000-00805f9b34fb"

# Device discovery is deliberately not tied to a particular unit.  BlueTag
# readers use the EDP- name family; the actual name and BLE address are read
# from each scan.  Never hard-code a reader's address in a public tool.
DEVICE_NAME_PREFIX = "EDP-"

# The app's map literal stores tagged Smis 38 and 36, which are integer values
# 19 and 18.  They are the first byte of every plane packet.
BLACK_PLANE_CODE = 0x13
RED_PLANE_CODE = 0x12
REFRESH_COMMAND = bytes([0x50, 0x00, 0x01, 0x01])

# Defaults recovered from TemplateTypes.indexLength (value 2) and
# BleOld.writeColorData (packageSize null -> 239).
INDEX_LENGTH = 2
CHUNK_SIZE = 239

# The official app waits this long after connecting before streaming.
CONNECT_SETTLE_SECONDS = 4.0
# Tri-colour profiles leave disconnectWaitSencond at its BLE default (10 s).
REFRESH_WAIT_SECONDS = 10.0


@dataclass(frozen=True)
class ColorPlanes:
    """Two one-bit-per-pixel planes for the BT750R.

    `mono` is the app's "blackList" plane on the wire.  Its bits are inverted
    relative to ink: 1 selects white paper, 0 selects black ink.  `red` uses
    1 for red ink.  The combination mono=0, red=1 is red.
    """

    mono: bytes
    red: bytes

    @property
    def raw_size(self) -> int:
        return len(self.mono) + len(self.red)


def pack_index_planes(indices: np.ndarray, *, flip_vertical: bool = True) -> ColorPlanes:
    """Pack ink indices (0 black, 1 white, 2 red) into device bit planes.

    Pixels are visited row-major.  Within each byte the first pixel occupies
    bit 7 (MSB-first), matching `_GrowableList` accumulation in the app's
    `CanvasToData.getImageData`.  The 7.5-inch tri-colour profile sets
    `isFlip=true`; its rows are reversed before packing.
    """
    arr = np.asarray(indices)
    if arr.shape != (SCREEN_HEIGHT, SCREEN_WIDTH):
        raise ValueError(f"expected {(SCREEN_HEIGHT, SCREEN_WIDTH)} indices, got {arr.shape}")
    if not np.issubdtype(arr.dtype, np.integer):
        raise TypeError("indices must be an integer array")
    if arr.min() < 0 or arr.max() > 2:
        raise ValueError("ink indices must be 0 (black), 1 (white) or 2 (red)")
    if flip_vertical:
        arr = arr[::-1, :]
    flat = arr.reshape(-1)
    # The first hardware-verified revision on 2026-12-17 showed that the
    # controller treats a 1 in this plane as white paper, not black ink.
    # (The APK's generated blackList packs the bright/white pixels.)  Red is
    # unchanged: 1 selects red ink, 0 leaves the mono state in control.
    white_bits = (flat == INK_WHITE).astype(np.uint8)
    red_bits = (flat == INK_RED).astype(np.uint8)
    expected = SCREEN_WIDTH * SCREEN_HEIGHT // 8
    mono = np.packbits(white_bits, bitorder="big").tobytes()
    red = np.packbits(red_bits, bitorder="big").tobytes()
    if len(mono) != expected or len(red) != expected:
        raise AssertionError("unexpected plane length")
    return ColorPlanes(mono=mono, red=red)


def _plane_packets(color_code: int, data: bytes, *, chunk_size: int = CHUNK_SIZE) -> list[bytes]:
    """Build the command, data and trailer writes for one colour plane."""
    if not 1 <= chunk_size <= 239:
        raise ValueError("chunk_size must be in 1..239")
    packets: list[bytes] = [bytes((color_code, 0, 0, 0, 0))]
    seq = 0
    for start in range(0, len(data), chunk_size):
        seq += 1
        payload = data[start:start + chunk_size]
        # The app stores a 4-byte header in the packet's GrowableList<int>;
        # byte 2 is seq ~/ 255 (not a conventional high byte, but identical
        # for BT750R because 48,000/239 = 201 packets).
        header = bytes((color_code, seq & 0xFF, (seq // 255) & 0xFF, chunk_size))
        checksum = sum(payload) & 0xFF
        packets.append(header + payload + bytes((checksum,)))
    if seq == 0:
        # The app would still build a header-only packet, but a real plane is
        # never empty.  Keep the framing deterministic if used in tests.
        header = bytes((color_code, 1 & 0xFF, 0, chunk_size))
        packets.append(header + bytes((0,)))
    packets.append(bytes((color_code, 255, 255, 255, 255)))
    return packets


def build_upload_packets(planes: ColorPlanes, *, chunk_size: int = CHUNK_SIZE) -> list[bytes]:
    """Return every GATT write for a complete black/white/red refresh."""
    packets: list[bytes] = []
    packets.extend(_plane_packets(BLACK_PLANE_CODE, planes.mono, chunk_size=chunk_size))
    packets.extend(_plane_packets(RED_PLANE_CODE, planes.red, chunk_size=chunk_size))
    packets.append(REFRESH_COMMAND)
    return packets


def packet_summary(packets: Iterable[bytes]) -> dict[str, int]:
    """Small diagnostics helper used by the CLI and tests."""
    packets = list(packets)
    return {
        "writes": len(packets),
        "bytes": sum(map(len, packets)),
        "max_write": max((len(p) for p in packets), default=0),
    }
