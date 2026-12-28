"""Runs first in every Python of this project, also when a script is started from another editor.

1. It refuses every connection to another computer.
2. It lets scripts for the official SDK start on Windows without a change: own files take the place of those that need
   Linux or the network of a robot. All others, which include every message and every client, are the official ones.
"""
import sys


def stay_here(event, args):
    """Python reports everything that a socket is about to do. A hook like this cannot be removed again."""
    if event in ("socket.connect", "socket.bind", "socket.sendto", "socket.sendmsg"):
        host = args[1][0] if args[1] else "127.0.0.1"
    elif event in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"):
        host = args[0]
    else:
        return
    if host not in ("127.0.0.1", "localhost", "::1", b"127.0.0.1", b"localhost"):
        from robots.language import tr
        raise PermissionError(tr("이 프로그램은 이 PC 밖과 통신하지 않습니다. 막은 주소: {}", host or tr("모든 네트워크")))


class Finder:
    folder = __file__.replace("autoload.py", "sdk")
    replaced = {"unitree_sdk2py.core.channel": "channel.py", "unitree_sdk2py.utils.thread": "thread.py",
                "unitree_sdk2py.utils.crc": "crc.py", "unitree_sdk2py.utils.timerfd": "timerfd.py",
                "cyclonedds.domain": "domain.py", "asyncio.windows_events": "windows_events.py"}

    @classmethod
    def find_spec(cls, name, path=None, target=None):
        if file := cls.replaced.get(name):
            from importlib.util import spec_from_file_location
            return spec_from_file_location(name, f"{cls.folder}\\{file}")


if Finder not in sys.meta_path:
    sys.addaudithook(stay_here)
    sys.meta_path.insert(0, Finder)
