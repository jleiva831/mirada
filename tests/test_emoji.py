import os

import pytest

from mirada.emoji import BUNDLED_FONT, PROBE, is_colorful

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_is_colorful():
    assert not is_colorful([])
    assert not is_colorful([(255, 255, 255, 255), (128, 128, 128, 255), (0, 0, 0, 255)])
    assert not is_colorful([(255, 200, 0, 0)])            # transparente no cuenta
    assert is_colorful([(0, 0, 0, 255), (255, 200, 0, 255)])


def test_bundled_font_is_shipped():
    assert BUNDLED_FONT.stat().st_size > 1_000_000
    assert (BUNDLED_FONT.parent / "OFL.txt").exists()


def test_prompter_shows_color_emoji():
    """Con o sin fuente de emoji en el sistema, el prompter debe pintar el emoji en color."""
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    from mirada.audio import VoiceMeter
    from mirada.config import DEFAULTS
    from mirada.emoji import ensure_emoji_font
    from mirada.prompter import Prompter

    assert ensure_emoji_font() in ("system", "bundled")
    conf = dict(DEFAULTS, voice=False, countdown=0, mode="floating", text_color="#ffffff", accent_color="#ffffff",
                float_geometry=[0, 0, 600, 300])
    for mirror in (False, True):
        conf["mirror"] = mirror
        p = Prompter(conf, f"Sonríe {PROBE} y pausa ⏸️", VoiceMeter())
        img = p.grab().toImage()
        p.close()
        pixels = (img.pixelColor(x, y).getRgb() for y in range(0, img.height(), 2) for x in range(0, img.width(), 2))
        assert is_colorful(pixels), f"emoji sin color (mirror={mirror})"
    assert app is not None
