"""Ajustes nativos de ventana para macOS, vía el runtime de Objective-C (sin PyObjC).

Qt no ofrece una forma de poner una ventana sobre la barra de menú:
WindowStaysOnTopHint la deja en NSFloatingWindowLevel (8), bajo la barra (24),
y macOS además baja las ventanas que intentan ocupar esa franja. Qt::Tool,
por su parte, se vuelve un NSPanel que se oculta al activar otra app.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import sys

NS_STATUS_WINDOW_LEVEL = 25           # justo sobre NSMainMenuWindowLevel (24)
CAN_JOIN_ALL_SPACES = 1 << 0          # visible en todos los escritorios
FULL_SCREEN_AUXILIARY = 1 << 8        # y sobre apps en pantalla completa

_objc = None


def _runtime():
    global _objc
    if _objc is None:
        lib = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        lib.sel_registerName.restype = ctypes.c_void_p
        lib.sel_registerName.argtypes = [ctypes.c_char_p]
        _objc = lib
    return _objc


def _send(obj: int, selector: str, restype=None, *args):
    """objc_msgSend con la firma justa: en arm64 es obligatorio castear la función."""
    lib = _runtime()
    argtypes = [type(a) for a in args]
    fn = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *argtypes)(
        ctypes.cast(lib.objc_msgSend, ctypes.c_void_p).value)
    return fn(obj, lib.sel_registerName(selector.encode()), *args)


def float_above_menu_bar(widget) -> bool:
    """Sube la ventana nativa del widget sobre la barra de menú y evita que se
    oculte al cambiar de app. Llamar después de crear la ventana y antes de
    setGeometry: macOS solo deja poner y=0 a ventanas de nivel superior al de
    la barra. Devuelve False fuera de macOS o si algo falla."""
    if sys.platform != "darwin":
        return False
    from PySide6.QtGui import QGuiApplication
    if QGuiApplication.platformName() != "cocoa":   # p. ej. "offscreen" en los tests:
        return False                                  # ahí winId() no es un NSView
    try:
        view = int(widget.winId())              # en Cocoa, winId() es el NSView
        window = _send(view, "window", ctypes.c_void_p)
        if not window:
            return False
        _send(window, "setLevel:", None, ctypes.c_long(NS_STATUS_WINDOW_LEVEL))
        _send(window, "setHidesOnDeactivate:", None, ctypes.c_bool(False))
        _send(window, "setCollectionBehavior:", None,
              ctypes.c_ulong(CAN_JOIN_ALL_SPACES | FULL_SCREEN_AUXILIARY))
        return True
    except Exception:  # noqa: BLE001 — una ventana un poco más baja no debe tumbar la app
        return False
