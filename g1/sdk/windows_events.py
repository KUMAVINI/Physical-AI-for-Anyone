"""Takes the place of asyncio/windows_events.py: the original file, but its connections are reported like all others.

On Windows asyncio opens them without the socket module, so stay_here() in autoload.py would not hear about them.
"""
import sys
from pathlib import Path
from . import events

source = Path(events.__file__).with_name("windows_events.py")
exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"))


def reported(action, place):
    def report(self, conn, *args):
        if len(args) > place and args[place]:
            sys.audit("socket.connect", conn, args[place])
        return action(self, conn, *args)
    return report


IocpProactor.connect = reported(IocpProactor.connect, 0)                                # noqa: F821
IocpProactor.sendto = reported(IocpProactor.sendto, 2)                                  # noqa: F821
