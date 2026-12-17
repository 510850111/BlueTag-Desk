# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
import unittest

import numpy as np

from bluetag.image_studio import INK_BLACK, INK_RED, INK_WHITE, SCREEN_HEIGHT, SCREEN_WIDTH
from bluetag.protocol import (
    BLACK_PLANE_CODE,
    REFRESH_COMMAND,
    RED_PLANE_CODE,
    build_upload_packets,
    pack_index_planes,
)


def solid(ink: int) -> np.ndarray:
    return np.full((SCREEN_HEIGHT, SCREEN_WIDTH), ink, dtype=np.uint8)


class PlanePackingTests(unittest.TestCase):
    def test_all_white(self) -> None:
        planes = pack_index_planes(solid(INK_WHITE))
        # The BT750R's "blackList" wire plane is active-low for ink: 1 = white.
        self.assertEqual(planes.mono, b"\xff" * 48000)
        self.assertEqual(planes.red, bytes(48000))

    def test_all_black(self) -> None:
        planes = pack_index_planes(solid(INK_BLACK))
        self.assertEqual(planes.mono, bytes(48000))
        self.assertEqual(planes.red, bytes(48000))

    def test_all_red(self) -> None:
        planes = pack_index_planes(solid(INK_RED))
        self.assertEqual(planes.mono, bytes(48000))
        self.assertEqual(planes.red, b"\xff" * 48000)

    def test_msb_first_and_vertical_flip(self) -> None:
        arr = solid(INK_BLACK)
        # Intended display: top row has one white pixel at x=0; bottom row has
        # white at x=7.  White sets a 1 in the active-low mono plane; the
        # 7.5-inch profile also flips rows for the device.
        arr[0, 0] = INK_WHITE
        arr[-1, 7] = INK_WHITE
        planes = pack_index_planes(arr, flip_vertical=True)
        # First device row is the bottom editor row -> last pixel is bit 0.
        self.assertEqual(planes.mono[0], 0b00000001)
        # Last device row starts at byte (H-1)*W/8 and its first pixel is bit 7.
        self.assertEqual(planes.mono[479 * 100], 0b10000000)
        planes2 = pack_index_planes(arr, flip_vertical=False)
        self.assertEqual(planes2.mono[0], 0b10000000)
        self.assertEqual(planes2.mono[479 * 100], 0b00000001)

    def test_red_and_black_are_independent(self) -> None:
        arr = solid(INK_WHITE)
        arr[100:120, 0:8] = INK_RED
        arr[100:120, 8:16] = INK_BLACK
        planes = pack_index_planes(arr, flip_vertical=False)
        off = 100 * 100
        self.assertEqual(planes.mono[off - 1], 0xFF)  # white paper: mono bit 1
        self.assertEqual(planes.red[off - 1], 0)
        self.assertEqual(planes.red[off], 0xFF)
        self.assertEqual(planes.mono[off], 0)        # red ink: mono bit 0
        self.assertEqual(planes.mono[off + 1], 0)    # black ink: mono bit 0
        self.assertEqual(planes.red[off + 1], 0)

    def test_rejects_wrong_shape(self) -> None:
        with self.assertRaises(ValueError):
            pack_index_planes(np.zeros((10, 10), dtype=np.uint8))


class FramingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.planes = pack_index_planes(solid(INK_WHITE))
        self.packets = build_upload_packets(self.planes)

    def test_starts_black_finishes_refresh(self) -> None:
        self.assertEqual(self.packets[0], bytes([BLACK_PLANE_CODE, 0, 0, 0, 0]))
        self.assertEqual(self.packets[-1], REFRESH_COMMAND)
        red_start = self.packets.index(bytes([RED_PLANE_CODE, 0, 0, 0, 0]))
        self.assertEqual(self.packets[red_start - 1], bytes([BLACK_PLANE_CODE, 255, 255, 255, 255]))
        self.assertEqual(self.packets[-2], bytes([RED_PLANE_CODE, 255, 255, 255, 255]))

    def test_packet_layout_and_checksum(self) -> None:
        first = self.packets[1]
        self.assertEqual(first[:4], bytes([BLACK_PLANE_CODE, 1, 0, 239]))
        self.assertEqual(len(first), 244)
        payload = first[4:-1]
        self.assertEqual(len(payload), 239)
        self.assertEqual(first[-1], sum(payload) & 0xFF)
        # Packet 201 holds the final 200 bytes.
        p201 = self.packets[201]
        self.assertEqual(p201[:4], bytes([BLACK_PLANE_CODE, 201, 0, 239]))
        self.assertEqual(len(p201), 4 + 200 + 1)
        self.assertEqual(p201[-1], (200 * 0xFF) & 0xFF)

    def test_number_of_writes(self) -> None:
        # 201 data writes per plane + start + trailer + one refresh command.
        self.assertEqual(len(self.packets), (201 + 2) * 2 + 1)
        self.assertTrue(all(len(p) <= 244 for p in self.packets))
        self.assertEqual(self.packets[203], bytes([RED_PLANE_CODE, 0, 0, 0, 0]))
        self.assertEqual(self.packets[204][:2], bytes([RED_PLANE_CODE, 1]))

    def test_payload_round_trip_first_plane(self) -> None:
        data_packets = [p for p in self.packets if len(p) > 5 and p[0] == BLACK_PLANE_CODE and p[1] not in (0, 255)]
        recovered = b"".join(p[4:-1] for p in data_packets)
        self.assertEqual(recovered, b"\xff" * 48000)

    def test_small_chunks_have_expected_checksum(self) -> None:
        planes = pack_index_planes(solid(INK_RED))
        packets = build_upload_packets(planes, chunk_size=3)
        red_packets = [p for p in packets if p and p[0] == RED_PLANE_CODE]
        self.assertEqual(red_packets[1], bytes([RED_PLANE_CODE, 1, 0, 3, 0xFF, 0xFF, 0xFF, 0xFD]))
        self.assertEqual(red_packets[2][:4], bytes([RED_PLANE_CODE, 2, 0, 3]))


if __name__ == "__main__":
    unittest.main()
