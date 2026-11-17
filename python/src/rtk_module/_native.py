import ctypes as C
import ctypes.util
import json
import os
from pathlib import Path
import sys
from .types import Error

_library = None


def library():
    global _library
    if _library is not None:
        return _library
    path = os.environ.get("RTK_MODULE_LIBRARY")
    if not path:
        filename = "librtk_module.dylib" if sys.platform == "darwin" else "rtk_module.dll" if sys.platform == "win32" else "librtk_module.so"
        bundled = Path(__file__).parent / filename
        path = str(bundled) if bundled.exists() else ctypes.util.find_library("rtk_module")
    if not path:
        raise ImportError("Build/install RTK-module SDK first and set RTK_MODULE_LIBRARY to its shared library")
    lib = C.CDLL(path)
    ptr = C.c_void_p
    out = C.POINTER(C.c_char_p)
    signatures = {
        "abi_version": (C.c_int, []), "last_error": (C.c_char_p, []),
        "list": (C.c_int, [out]),
        "parse_position_accuracy": (C.c_int, [C.c_char_p, out]),
        "parse_heading": (C.c_int, [C.c_char_p, out]),
        "parse_rtk_navigation": (C.c_int, [C.c_char_p, out]),
        "open": (C.c_int, [C.c_char_p, C.c_uint, C.c_uint, C.POINTER(ptr)]),
        "destroy": (None, [ptr]),
        "get": (C.c_int, [ptr, C.c_uint, C.c_uint, out]),
        "read": (C.c_int, [ptr, C.c_uint, out]),
        "configure": (C.c_int, [ptr, C.c_char_p, C.c_uint, C.c_char_p, C.c_char_p, C.c_char_p, C.c_int, out]),
        "disable": (C.c_int, [ptr, out]),
        "positioning": (C.c_int, [ptr, C.c_int, C.c_int, C.c_uint, out]),
        "communication": (C.c_int, [ptr, C.c_uint, C.c_uint, out]),
        "decoder_open": (C.c_int, [C.POINTER(ptr)]),
        "decoder_destroy": (None, [ptr]),
        "decoder_reset": (C.c_int, [ptr]),
        "decoder_feed": (C.c_int, [ptr, C.c_void_p, C.c_uint, out]),
    }
    for name, (result, args) in signatures.items():
        try:
            fn = getattr(lib, "rtk_module_" + name)
        except AttributeError:
            raise ImportError("Native library is older than this Python SDK; install matching SDK artifacts") from None
        fn.restype, fn.argtypes = result, args
    if lib.rtk_module_abi_version() != 1:
        raise ImportError("Incompatible RTK-module native binding ABI; install matching SDK versions")
    _library = lib
    return lib


def check(lib, code):
    if code:
        raise Error(code, lib.rtk_module_last_error().decode("utf-8", "replace"))


def query(lib, name, *args):
    result = C.c_char_p()
    check(lib, getattr(lib, "rtk_module_" + name)(*args, C.byref(result)))
    return json.loads(result.value.decode("utf-8"))
