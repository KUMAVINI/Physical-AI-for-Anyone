"""Takes the place of unitree_sdk2py/utils/thread.py: the official file with a loop that needs no timer of Linux."""
import time
from pathlib import Path
from . import bqueue

source = Path(bqueue.__file__).with_name("thread.py")
exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"))


def loop(self):
    """Like the timer of Linux it keeps to the beat, and skips the beats that a slow function misses."""
    own = "_RecurrentThread__"
    interval, action = getattr(self, own + "inter"), getattr(self, own + "loopTarget")
    args, options = getattr(self, own + "loopArgs"), getattr(self, own + "loopKwargs")
    due = time.perf_counter()
    while not getattr(self, own + "quit"):
        try:
            action(*args, **options)
        except Exception as error:
            print(f"[RecurrentThread] target func raise exception: name={type(error).__name__}, args={error.args}")
        due += interval
        left = due - time.perf_counter()
        if left > 0:
            time.sleep(left)
        else:
            due -= left // interval * interval


RecurrentThread._RecurrentThread__LoopFunc = loop       # noqa: F821
