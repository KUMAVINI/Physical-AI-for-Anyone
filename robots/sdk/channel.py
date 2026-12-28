"""Takes the place of unitree_sdk2py/core/channel.py: the same classes, but the messages stay on this PC."""
import threading
import time
from robots.language import tr
from robots.link import Listener, Sender
from ..utils.bqueue import BQueue
from ..utils.singleton import Singleton


class Channel:
    def __init__(self, name, type):
        self.name, self.type = name, type
        self.sender = self.listener = self.handler = self.queue = None
        self.fresh, self.sample = threading.Condition(), None

    def SetWriter(self, qos=None):
        self.sender = Sender(self.name)

    def SetReader(self, qos=None, handler=None, queueLen=0):
        self.handler = handler
        if handler and queueLen > 0:
            self.queue = BQueue(queueLen)
            threading.Thread(target=self.work, daemon=True, name="ch_reader").start()
        self.listener = Listener(self.name)
        # Answers have to arrive one by one. Of a state only the newest counts, as in the history of the SDK.
        take = self.listener.next if self.name.startswith("rt/api/") else self.listener.newest
        threading.Thread(target=self.listen, args=(take,), daemon=True, name="listener").start()

    def listen(self, take):
        while True:
            try:
                message = take()
            except OSError:         # closed
                return
            sample = self.type.deserialize(message)
            if self.queue:
                self.queue.Put(sample)
            elif self.handler:
                self.handler(sample)
            else:
                with self.fresh:
                    self.sample = sample
                    self.fresh.notify()

    def work(self):
        while self.queue:
            sample = self.queue.Get()
            if sample is not None:
                self.handler(sample)

    def Write(self, sample, timeout=None):
        if timeout is not None and not self.sender.matched:
            end = time.monotonic() + timeout
            while not self.sender.listeners():
                if time.monotonic() > end:
                    return False
                time.sleep(.05)
            self.sender.matched = 1
        try:
            self.sender.send(sample.serialize())
        except Exception as error:
            print("[Writer] write sample error. msg:", error)
            return False
        return True

    def Read(self, timeout=None):
        with self.fresh:
            if self.sample is None and not self.fresh.wait_for(lambda: self.sample is not None, timeout):
                print("[Reader] take sample timeout")
            sample, self.sample = self.sample, None
            return sample

    def CloseReader(self):
        if self.listener:
            self.listener.close()
        if self.queue:
            queue, self.queue = self.queue, None
            queue.Interrupt()

    def CloseWriter(self):
        if self.sender:
            self.sender.close()


class ChannelFactory(Singleton):
    ready = False

    def Init(self, id, networkInterface=None, qos=None):
        """The number and the network of the robot do not matter here."""
        if not ChannelFactory.ready:
            ChannelFactory.ready = True
            if not Sender("rt/lowcmd").listeners(.3):
                print(tr("시뮬레이터가 아직 꺼져 있습니다. start.bat을 켜면 자동으로 연결됩니다."))
        return True

    def CreateChannel(self, name, type):
        if not ChannelFactory.ready:
            raise RuntimeError(tr("ChannelFactoryInitialize를 먼저 호출하세요."))
        return Channel(name, type)

    def CreateSendChannel(self, name, type):
        channel = self.CreateChannel(name, type)
        channel.SetWriter()
        return channel

    def CreateRecvChannel(self, name, type, handler=None, queueLen=0):
        channel = self.CreateChannel(name, type)
        channel.SetReader(None, handler, queueLen)
        return channel


class ChannelPublisher:
    def __init__(self, name, type):
        self.channel, self.inited = ChannelFactory().CreateChannel(name, type), False

    def Init(self):
        if not self.inited:
            self.channel.SetWriter()
            self.inited = True

    def Close(self):
        self.channel.CloseWriter()
        self.inited = False

    def Write(self, sample, timeout=None):
        return self.channel.Write(sample, timeout)


class ChannelSubscriber:
    def __init__(self, name, type):
        self.channel, self.inited = ChannelFactory().CreateChannel(name, type), False

    def Init(self, handler=None, queueLen=0):
        if not self.inited:
            self.channel.SetReader(None, handler, queueLen)
            self.inited = True

    def Close(self):
        self.channel.CloseReader()
        self.inited = False

    def Read(self, timeout=None):
        return self.channel.Read(timeout)


def ChannelFactoryInitialize(id=0, networkInterface=None):
    ChannelFactory().Init(id, networkInterface)
