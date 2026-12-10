"""Emoji en color aunque el Qt incluido no sepa dibujar la fuente de emoji del sistema.

Desde Fedora 43, Noto Color Emoji viene en formato COLRv1. El Qt de las ruedas de
PySide6 (el que usan pip, el .deb y el AppImage) se compila sin soporte COLR de
FreeType: encuentra el glifo pero no lo pinta, y el emoji queda como un espacio en
blanco. Los emoji en mapa de bits (CBDT) sí se dibujan, así que si la prueba falla
se carga la versión CBDT incluida en ``fonts/``. En los sistemas donde el emoji ya
sale en color no se carga nada.

La fuente incluida es Noto Color Emoji (CBDT, OFL-1.1) con la familia renombrada a
«Mirada Emoji»: si se llamara igual que la del sistema, Qt seguiría usando la que
ya resolvió durante la prueba.
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

BUNDLED_FONT = Path(__file__).with_name("fonts") / "MiradaEmoji.ttf"
PROBE = "\U0001F600"  # 😀


def is_colorful(pixels: Iterable[tuple[int, int, int, int]], threshold: int = 60) -> bool:
    """¿Hay algún píxel visible claramente de color (no gris)? Recibe tuplas RGBA."""
    return any(a > 0 and max(r, g, b) - min(r, g, b) > threshold for r, g, b, a in pixels)


def renders_in_color() -> bool:
    """Dibuja un emoji con la fuente por defecto y comprueba si sale en color."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QFont, QImage, QPainter

    img = QImage(64, 64, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    f = QFont()
    f.setPixelSize(40)
    p.setFont(f)
    p.setPen(Qt.GlobalColor.white)
    p.drawText(QRectF(0, 0, 64, 64), Qt.AlignmentFlag.AlignCenter, PROBE)
    p.end()
    return is_colorful(img.pixelColor(x, y).getRgb() for y in range(0, 64, 2) for x in range(0, 64, 2))


def ensure_emoji_font() -> str:
    """Se asegura de que los emoji salgan en color. Requiere una QGuiApplication.

    Devuelve "system" (la fuente del sistema funciona), "bundled" (se cargó la
    incluida) o "none" (no hay forma de mostrarlos en color).
    """
    from PySide6.QtGui import QFontDatabase

    if renders_in_color():
        return "system"
    if not BUNDLED_FONT.exists():
        return "none"
    fid = QFontDatabase.addApplicationFont(str(BUNDLED_FONT))
    families = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
    if not families:
        return "none"
    QFontDatabase.addApplicationEmojiFontFamily(families[0])
    return "bundled" if renders_in_color() else "none"
