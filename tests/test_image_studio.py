# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
import unittest

import numpy as np
from PIL import Image

from bluetag.image_studio import (
    INK_BLACK,
    INK_RED,
    INK_WHITE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    prepare_image,
    render_text_card,
)


class ImageStudioTests(unittest.TestCase):
    def test_output_is_800_by_480_and_only_three_inks(self) -> None:
        source = Image.new("RGB", (1200, 673), (235, 180, 40))
        result = prepare_image(source, dither=True)
        self.assertEqual(result.indices.shape, (SCREEN_HEIGHT, SCREEN_WIDTH))
        self.assertEqual(result.preview.size, (SCREEN_WIDTH, SCREEN_HEIGHT))
        self.assertTrue(set(np.unique(result.indices)).issubset({INK_BLACK, INK_WHITE, INK_RED}))

    def test_crisp_primary_colours_are_classified_correctly(self) -> None:
        arr = np.empty((SCREEN_HEIGHT, SCREEN_WIDTH, 3), dtype=np.uint8)
        arr[:, :400] = (0, 0, 0)
        arr[:, 400:600] = (255, 0, 0)
        arr[:, 600:] = (255, 255, 255)
        result = prepare_image(Image.fromarray(arr), dither=False)
        self.assertTrue(np.all(result.indices[:, :400] == INK_BLACK))
        self.assertTrue(np.all(result.indices[:, 400:600] == INK_RED))
        self.assertTrue(np.all(result.indices[:, 600:] == INK_WHITE))

    def test_rotation_and_fit_modes_always_return_screen_size(self) -> None:
        source = Image.new("RGB", (300, 900), (0, 0, 0))
        for fit in ("contain", "cover", "stretch"):
            for rot in (0, 90, 180, 270):
                result = prepare_image(source, rotation=rot, fit=fit, dither=False)
                self.assertEqual(result.indices.shape, (SCREEN_HEIGHT, SCREEN_WIDTH))

    def test_text_card_uses_all_three_inks_when_red_title_enabled(self) -> None:
        result = render_text_card("标题", "正文内容", red_title=True)
        self.assertEqual(result.indices.shape, (SCREEN_HEIGHT, SCREEN_WIDTH))
        self.assertTrue(np.any(result.indices == INK_BLACK))
        self.assertTrue(np.any(result.indices == INK_WHITE))
        self.assertTrue(np.any(result.indices == INK_RED))

    def test_invalid_fit_rejected(self) -> None:
        with self.assertRaises(ValueError):
            prepare_image(Image.new("RGB", (10, 10)), fit="bad")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
