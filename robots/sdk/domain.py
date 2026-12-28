"""Takes the place of cyclonedds/domain.py: the original file, but nobody can open the network of a robot with it.

The SDK needs cyclonedds only to put messages into bytes. A domain would listen on every network of this PC.
"""
from pathlib import Path
from robots.language import tr
from . import util

source = Path(util.__file__).with_name("domain.py")
exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"))


def refuse(self, *args, **options):
    raise PermissionError(tr("이 프로그램은 이 PC 밖과 통신하지 않습니다. unitree_sdk2py.core.channel을 쓰세요."))


Domain.__init__ = DomainParticipant.__init__ = refuse       # noqa: F821
