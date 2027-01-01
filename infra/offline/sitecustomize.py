"""Launcher-only egress fence. Abort before resolving or connecting to external hosts."""
import sys


def local(event, args):
    if event not in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        return
    address = args[0] if event == "socket.getaddrinfo" else args[-1]
    if isinstance(address, tuple):
        address = address[0]
    if address not in (None, "127.0.0.1", "localhost", "::1"):
        raise PermissionError("External network disabled")


sys.addaudithook(local)
