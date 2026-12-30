"""Messages between the programs on this PC.

The simulator and the scripts exchange the messages of the SDK here instead of on the network. Every socket belongs to
127.0.0.1, so a script that is started by mistake cannot move a real robot, and Windows has no reason to ask about its
firewall. A datagram is one letter for its kind, the topic, a zero byte and the message.
"""
import os
import socket
import threading
import time
import traceback

HOST = "127.0.0.1"
PORT = int(os.environ.get("ROBOTS_PORT", 47811))
ALIVE = .5              # seconds between two signs of life of a listener
LISTEN, LEAVE, SEND, COUNT = b"+", b"-", b"=", b"?"


def port(number=0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
    if number:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    sock.bind((HOST, number))
    return sock


def receive(sock):
    """The next datagram. Windows reports here when an earlier one found nobody, which does not matter."""
    while True:
        try:
            return sock.recvfrom(65535)
        except ConnectionResetError:
            continue


class Hub(threading.Thread):
    """The side of the simulator. It passes every message on to its listeners and to the functions in `on`."""
    def __init__(self, number=PORT):
        super().__init__(daemon=True, name="hub")
        self.sock = port(number)
        self.on = {}            # topic: function of the simulator
        self.seen = {}          # (topic, address): time of the last sign of life
        self.routes = {}        # topic: addresses, replaced as a whole because other threads read it
        self.traffic = {}       # topic: messages from scripts

    def send(self, topic, message):
        for address in self.routes.get(topic, ()):
            try:
                self.sock.sendto(message, address)
            except OSError:         # it has just gone
                pass

    def update(self):
        now = time.monotonic()
        self.seen = {key: seen for key, seen in self.seen.items() if now - seen < 4 * ALIVE}
        routes = {}
        for topic, address in self.seen:
            routes[topic] = routes.get(topic, ()) + (address,)
        self.routes = routes

    def run(self):
        checked = 0
        while True:
            try:
                data, address = receive(self.sock)
            except OSError:         # closed
                return
            kind = data[:1]
            topic, _, message = data[1:].partition(b"\0")
            topic = topic.decode(errors="replace")      # some other program may send anything
            if kind == SEND:
                self.traffic[topic] = self.traffic.get(topic, 0) + 1
                if action := self.on.get(topic):
                    try:
                        action(message)
                    except Exception:       # a broken message must not stop the others
                        traceback.print_exc()
                self.send(topic, message)
            elif kind == LISTEN:
                known = (topic, address) in self.seen
                self.seen[topic, address] = time.monotonic()
                if not known or time.monotonic() - checked > ALIVE:
                    checked = time.monotonic()
                    self.update()
            elif kind == LEAVE:
                self.seen.pop((topic, address), None)
                self.update()
            elif kind == COUNT:
                number = len(self.routes.get(topic, ())) + (topic in self.on)
                self.sock.sendto(str(number).encode(), address)

    def close(self):
        self.sock.close()


class Sender:
    """The side of a script that writes a topic."""
    def __init__(self, topic):
        self.sock, self.topic, self.matched = port(), topic.encode() + b"\0", 0

    def send(self, message):
        self.sock.sendto(SEND + self.topic + message, (HOST, PORT))

    def listeners(self, wait=.1):
        """How many programs listen to the topic. 0 as well if the simulator is not running."""
        self.sock.settimeout(wait)
        try:
            self.sock.sendto(COUNT + self.topic, (HOST, PORT))
            return int(self.sock.recvfrom(64)[0])
        except (TimeoutError, ConnectionResetError):
            return 0

    def close(self):
        self.sock.close()


class Listener:
    """The side of a script that reads a topic."""
    active = set()
    lock = threading.Lock()
    pulse = None

    def __init__(self, topic):
        self.sock, self.topic = port(), topic.encode() + b"\0"
        with self.lock:
            self.active.add(self)
            if not Listener.pulse:
                Listener.pulse = threading.Thread(target=self.stay, daemon=True, name="listening")
                Listener.pulse.start()
        self.tell(LISTEN)

    def tell(self, kind):
        try:
            self.sock.sendto(kind + self.topic, (HOST, PORT))
        except OSError:
            pass

    @classmethod
    def stay(cls):
        """Repeated all the time, so that the simulator can be started or restarted after the script."""
        while True:
            time.sleep(ALIVE)
            with cls.lock:
                listeners = list(cls.active)
            for listener in listeners:
                listener.tell(LISTEN)

    def next(self):
        return receive(self.sock)[0]

    def newest(self):
        """The newest message, as a state of 2 ms ago is of no use to anybody."""
        message = self.next()
        self.sock.setblocking(False)
        try:
            while True:
                try:
                    message = self.sock.recv(65535)
                except ConnectionResetError:
                    pass
        except BlockingIOError:
            return message
        finally:
            self.sock.setblocking(True)

    def close(self):
        with self.lock:
            self.active.discard(self)
        self.tell(LEAVE)
        self.sock.close()
