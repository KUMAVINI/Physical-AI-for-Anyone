"""Takes the place of unitree_sdk2py/utils/crc.py: the official file with a faster sum.

Outside of Linux the SDK adds up every single bit in Python. That takes 1 ms for one command, half of the time that a
controller with 500 Hz has.
"""
from pathlib import Path
from robots.message import checksum
from . import bqueue

source = Path(bqueue.__file__).with_name("crc.py")
exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"))
CRC._CRC__Trans = lambda self, data: data               # noqa: F821
CRC._CRC__Crc32 = lambda self, data: checksum(data[:-4])        # noqa: F821
