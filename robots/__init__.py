"""Robots in a simulation that runs entirely on this PC. So far there is one: the Unitree G1."""
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from robots.simple import G1

__version__ = "0.3.0"
HOME = Path(__file__).resolve().parent.parent
FILES = HOME / "files"          # the model of the robot, its walking policy and examples, all made by Unitree


def __getattr__(name):
    """`from robots import G1`. Loaded only when a script asks for it, as every Python here starts with this file."""
    if name == "G1":
        from robots.simple import G1
        return G1
    raise AttributeError(name)
