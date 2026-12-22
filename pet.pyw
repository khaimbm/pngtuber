"""Starts her. Needs Python and Pillow; see kurumi/__init__.py for what is where."""
import sys

if __name__ == "__main__":
    try:
        import PIL  # noqa: F401
    except ImportError:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None, "She needs the Python package Pillow.\n\nThis Python does not have it:\n"
            + sys.executable, "Kurumi", 0x10)
        sys.exit(1)
    from kurumi.log import log_error
    from kurumi.settings import LOG_FILE, TITLE
    from kurumi.win32 import MessageBox
    try:
        from kurumi.pet import main
        code = main()
    except Exception:
        log_error()
        MessageBox(None, "She could not start. The reason is in:\n" + LOG_FILE, TITLE, 0x10)
        code = 1
    sys.exit(code)
