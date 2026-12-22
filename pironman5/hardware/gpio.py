"""One GPIO output pin through the GPIO character device of the kernel (uAPI v2)."""

from __future__ import annotations

import os
import struct
from fcntl import ioctl
from glob import glob
from typing import Any

from ..logger import get_logger

log = get_logger("gpio")

_LABEL = b"pinctrl-rp1"  # the controller of the 40-pin header on a Pi 5

# Numbers and layouts from linux/gpio.h.
_GET_CHIPINFO = 0x8044B401
_GET_LINE = 0xC250B407
_SET_VALUES = 0xC010B40F
_FLAG_OUTPUT = 1 << 3
_CHIPINFO = struct.Struct("=32s32sI")  # name, label, lines
_LINE_REQUEST = struct.Struct("=I252x32sQ264xI24xi")  # offset, consumer, flags, number of lines, fd
_LINE_VALUES = struct.Struct("=QQ")  # bits, mask


def _request_output(chip: int, number: int) -> int:
    """Make the pin an output at low level. Return the file descriptor of the line."""
    request = _LINE_REQUEST.pack(number, b"pironman5", _FLAG_OUTPUT, 1, 0)
    return _LINE_REQUEST.unpack(ioctl(chip, _GET_LINE, request))[-1]


class OutputPin:
    """A digital output pin, BCM numbering."""

    def __init__(self, number: int) -> None:
        self.number = number
        for path in sorted(glob("/dev/gpiochip*")):
            with open(path, "rb", buffering=0) as chip:
                info = _CHIPINFO.unpack(ioctl(chip, _GET_CHIPINFO, bytes(_CHIPINFO.size)))
                if info[1].rstrip(b"\0") == _LABEL:
                    self._line = _request_output(chip.fileno(), number)
                    return
        raise OSError("no GPIO controller of a Pi 5")

    def set(self, on: bool) -> None:
        ioctl(self._line, _SET_VALUES, _LINE_VALUES.pack(on, 1))

    def close(self) -> None:
        # The pin stays an output at low level. The fans run when the pin is not low.
        self.set(False)
        os.close(self._line)


class NullPin:
    def __init__(self, number: int) -> None:
        self.number = number

    def set(self, on: bool) -> None:
        pass

    def close(self) -> None:
        pass


def open_pin(number: int, mock: bool) -> Any:
    if mock:
        return NullPin(number)
    try:
        return OutputPin(number)
    except OSError as exc:
        log.warning("GPIO unavailable (%s) - pin %d has no effect", exc, number)
        return NullPin(number)
