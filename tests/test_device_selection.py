# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Unit tests for device selection; no Bluetooth adapter is required."""
import unittest

from bluetag.device import BlueTagClient, ScannedDevice


class DeviceSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.devices = [
            ScannedDevice("EDP-UNIT-A", "11:22:33:44:55:66", -42),
            ScannedDevice("EDP-UNIT-B", "AA:BB:CC:DD:EE:FF", -60),
        ]
        self.raw = {"11:22:33:44:55:66": object(), "AA:BB:CC:DD:EE:FF": object()}

    def choose(self, **kwargs):
        return BlueTagClient._choose_discovered(self.devices, self.raw, **kwargs)

    def test_strongest_reader_is_default(self) -> None:
        chosen = self.choose()
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen.name, "EDP-UNIT-A")

    def test_explicit_address_wins(self) -> None:
        chosen = self.choose(address="aa:bb:cc:dd:ee:ff")
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen.name, "EDP-UNIT-B")

    def test_explicit_name_wins(self) -> None:
        chosen = self.choose(name="edp-unit-b")
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen.address, "AA:BB:CC:DD:EE:FF")

    def test_unknown_selection_does_not_silently_pick_another_reader(self) -> None:
        self.assertIsNone(self.choose(name="EDP-UNIT-Z"))
        self.assertIsNone(self.choose(address="00:00:00:00:00:00"))

    def test_empty_scan_has_no_selection(self) -> None:
        self.assertIsNone(BlueTagClient._choose_discovered([], {}))


if __name__ == "__main__":
    unittest.main()
