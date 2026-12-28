"""Starts the window. There is no console behind it, so problems are shown in a message."""
import ctypes
import os
import sys
import traceback
from robots.language import PROGRAM, tr

MISSING = """이 PC에 Microsoft Visual C++ 재배포 가능 패키지(x64)가 없어서 켤 수 없어요.

마이크로소프트 홈페이지에서 'Visual C++ 재배포 가능 패키지 x64'를 설치한 뒤 다시 켜 주세요."""


def start():
    """The exit code, and what went wrong."""
    try:
        ctypes.WinDLL("msvcp140_atomic_wait.dll")       # MuJoCo needs it, and none of the packages brings it along
    except OSError:
        return 1, tr(MISSING)
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # more would only disturb each other with small networks
    try:
        from robots.window import main
        return main(), None
    except OSError as error:
        if getattr(error, "winerror", 0) in (10013, 10048):
            return 1, tr("이미 켜져 있어요.")
        return 1, traceback.format_exc()
    except Exception:
        return 1, traceback.format_exc()


if __name__ == "__main__":
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KUMAVINI.PhysicalAISimulator")      # its own icon in the taskbar
    code, problem = start()
    if problem:
        ctypes.windll.user32.MessageBoxW(None, problem, PROGRAM, 0x10)
    sys.exit(code)
