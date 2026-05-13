"""Windows-specific helpers for transparent tool windows."""
import ctypes
import platform


def remove_windows_frame(widget):
    if platform.system() != "Windows":
        return
    try:
        hwnd = int(widget.winId())
        dwm = ctypes.windll.dwmapi
        color_none = ctypes.c_int(0xFFFFFFFE)
        # DWMWA_BORDER_COLOR = 34, COLOR_NONE removes the Windows 11 frame.
        dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(color_none), ctypes.sizeof(color_none))
        corner = ctypes.c_int(1)
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, 1 asks Windows not to round this tool window.
        dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), ctypes.sizeof(corner))
    except Exception:
        pass
