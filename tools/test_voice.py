"""Voice relay smoke test: two clients, synthetic frames."""

from __future__ import annotations

import struct
import sys
import time

sys.path.insert(0, ".")

from wolfgame.voice import FRAME_BYTES, VoiceClient, VoiceHost  # noqa: E402

CHANNEL = "room"


def main():
    host = VoiceHost(lambda token: CHANNEL)
    port = host.start(0)
    print("voice host on", port)
    if not port:
        print("FAIL: no port")
        return 1
    a = VoiceClient("127.0.0.1", port, "token-a")
    b = VoiceClient("127.0.0.1", port, "token-b")
    if not a.start():
        print("FAIL: client a", a.error)
        return 1
    if not b.start():
        print("FAIL: client b", b.error)
        return 1
    print("clients up")
    time.sleep(0.4)
    frame = struct.pack("<" + "h" * (FRAME_BYTES // 2), *([1000] * (FRAME_BYTES // 2)))
    for _ in range(10):
        a._sendq.put(frame)
    deadline = time.time() + 5
    got = 0
    while time.time() < deadline:
        with b._lock:
            got = len(b._out_bytes)
        if got >= FRAME_BYTES * 5:
            break
        time.sleep(0.05)
    print("bytes received by b:", got)
    a.stop()
    b.stop()
    host.stop()
    return 0 if got >= FRAME_BYTES else 1


if __name__ == "__main__":
    raise SystemExit(main())
