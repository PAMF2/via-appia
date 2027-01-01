"""Run a command at below-normal priority (Windows); children inherit it. Plain passthrough elsewhere."""
import subprocess
import sys

if sys.platform == "win32":
    import ctypes

    BELOW_NORMAL_PRIORITY_CLASS = 0x4000
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    k32.SetPriorityClass(k32.GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS)

sys.exit(subprocess.call(sys.argv[1:]))
