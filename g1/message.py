"""The two large messages of the G1 as arrays.

500 times a second the simulator sends the state of 35 motors and reads as many commands. The Python objects of the SDK
take 0.2 ms for that each time, arrays that lie on top of the bytes next to nothing.
"""
import zlib
import numpy as np

HEAD = b"\0\1\0\0"          # little endian, in front of every message
MIRROR = bytes(int(f"{value:08b}"[::-1], 2) for value in range(256))


def checksum(data):
    """The CRC of the robot: 32 bit words from the highest bit on. zlib counts from the lowest and inverts the result."""
    value = zlib.crc32(np.frombuffer(data, "<u4").byteswap().tobytes().translate(MIRROR))
    return int(f"{value:032b}"[::-1], 2) ^ 0xffffffff


def sealed(message, gap):
    """The checksum covers the message as it lies in the memory of the robot, where the list of motors starts on a full
    word. On the way it starts right behind the byte before it, so its first motor lies elsewhere."""
    return checksum(message[:gap] + b"\0\0" + message[gap:gap + 1] + b"\0\0\0" + message[gap + 2:-4])


COMMAND = np.dtype({"names": ["q", "dq", "tau", "kp", "kd"], "formats": ["<f4"] * 5, "offsets": [4, 8, 12, 16, 20],
                    "itemsize": 28})
MOTOR = np.dtype({"names": ["q", "dq", "ddq", "tau_est", "temperature", "vol"], "formats": ["<f4"] * 4 + ["(2,)<i2", "<f4"],
                  "offsets": [0, 4, 8, 12, 16, 20], "itemsize": 56})


class LowCmd:
    """unitree_hg LowCmd_: 2 bytes, 35 times (mode, q, dq, tau, kp, kd, reserve), 4 words, checksum."""
    size, motors = 1000, 35

    def __init__(self, data):
        data = bytes(data[4:])
        if len(data) != self.size:
            raise ValueError("a command of another robot")
        self.valid = int.from_bytes(data[-4:], "little") == sealed(data, 2)
        self.mode_pr = data[0]
        self.enabled = np.frombuffer(data, np.uint8)[np.r_[2, 28:28 * self.motors:28]] > 0
        self.motor = np.frombuffer(data, COMMAND, self.motors)


class LowState:
    """unitree_hg LowState_: version, modes, tick, IMU, 35 motors, remote control, 4 words, checksum."""
    size = 2088

    def __init__(self, machine):
        self.data = bytearray(self.size)
        self.data[9] = machine
        self.tick = np.ndarray(1, "<u4", self.data, 12)
        self.imu = np.ndarray(13, "<f4", self.data, 16)         # quaternion, gyroscope, accelerometer, roll pitch yaw
        np.ndarray(1, "<i2", self.data, 68)[0] = 35
        self.motor = np.ndarray(35, MOTOR, self.data, 72)
        self.motor["temperature"], self.motor["vol"] = 30, 48
        self.enabled = np.ndarray(self.size, np.uint8, self.data)
        self.places = np.r_[70, 124:124 + 56 * 34:56]           # of the mode of every motor
        self.remote = np.ndarray(40, np.uint8, self.data, 2028)

    def pack(self):
        self.data[-4:] = sealed(self.data, 70).to_bytes(4, "little")
        return HEAD + self.data
