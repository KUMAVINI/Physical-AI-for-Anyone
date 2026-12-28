"""The two parts that take long, written in Rust: drawing surfaces and training the network. The source is in the folder `fast`."""
import ctypes
from functools import lru_cache
from pathlib import Path
import numpy as np

library = ctypes.CDLL(str(Path(__file__).with_name("fast.dll")))
library.picture.restype = library.train.restype = ctypes.c_bool
FLOATS = np.ctypeslib.ndpointer(np.float32, flags="C")
library.picture.argtypes = ctypes.c_char_p, ctypes.c_uint32 * 3, ctypes.c_char_p
library.train.argtypes = (FLOATS, FLOATS, ctypes.c_size_t, np.ctypeslib.ndpointer(np.uint32), *[ctypes.c_size_t] * 3, FLOATS, FLOATS)


@lru_cache(None)
def pictures(name):
    """Colours, slopes and roughness of a surface as arrays of bytes, or only the colours if it is flat. See pictures.rs."""
    size = (ctypes.c_uint32 * 3)()
    if not library.picture(name.encode(), size, None):
        raise KeyError(name)
    wide, high, bumpy = size
    data = ctypes.create_string_buffer(3 * wide * high * (3 if bumpy else 1))
    if not library.picture(name.encode(), size, data):
        raise RuntimeError(name)
    return np.frombuffer(data, np.uint8).reshape(-1, high, wide, 3)


def train(seen, done, sizes, nets, steps, progress):
    """The weights of all networks, one after the other. Meanwhile `progress` shows how far it is, see learn.rs."""
    out = np.empty((nets, sum((a + 1) * b for a, b in zip(sizes, sizes[1:]))), np.float32)
    if not library.train(np.ascontiguousarray(seen, np.float32), np.ascontiguousarray(done, np.float32), len(seen),
                         np.array(sizes, np.uint32), len(sizes), nets, steps, out, progress):
        raise RuntimeError("training")
    return out
