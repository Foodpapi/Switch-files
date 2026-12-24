#!/usr/bin/env python3
"""Copy the running game's code off a Switch through Atmosphere's GDB stub. No keys needed.

It only reads memory. The game freezes while this runs and resumes when it finishes.
Usage:  python switch_dump.py 192.168.1.50      (your Switch's IP address)
"""
import re
import socket
import sys
import zipfile

PORT = 22225
CHUNK = 0x3000          # the stub refuses reads of 16 KB or more
OUTPUT = "eternia_dump.zip"


class Stub:
    def __init__(self, host, port=PORT):
        self.sock = socket.create_connection((host, port), timeout=30)
        self.buf = b""

    def _byte(self):
        if not self.buf:
            self.buf = self.sock.recv(65536)
            if not self.buf:
                raise ConnectionError("the Switch closed the connection")
        b, self.buf = self.buf[:1], self.buf[1:]
        return b

    def _receive(self):
        while self._byte() != b"$":
            pass
        data = bytearray()
        while True:
            b = self._byte()
            if b == b"#":
                break
            data += b
        self._byte()
        self._byte()
        self.sock.sendall(b"+")
        return data.decode("latin-1")

    def ask(self, command, stop_reply=False):
        raw = command.encode("latin-1")
        self.sock.sendall(b"$" + raw + b"#%02x" % (sum(raw) & 0xFF))
        while True:
            reply = self._receive()
            # The stub can send "the game stopped" notices on its own; skip them.
            if stop_reply or not re.match(r"[TS][0-9a-fA-F]{2}", reply):
                return reply

    def monitor(self, command):
        reply = self.ask("qRcmd," + command.encode().hex())
        return bytes.fromhex(reply).decode("utf-8", "replace")

    def processes(self):
        xml, offset = "", 0
        while True:
            reply = self.ask("qXfer:osdata:read:processes:%x,1000" % offset)
            if reply[:1] not in ("m", "l"):
                raise RuntimeError("couldn't list processes: " + reply)
            xml += reply[1:]
            offset += len(reply) - 1
            if reply[0] == "l":
                break
        found = re.findall(r'name="pid">(\d+)</column>\s*<column name="command">([^<]*)<', xml)
        return [(int(pid), name) for pid, name in found]

    def mappings(self):
        result, start = [], 0
        while True:
            text = self.monitor("get mappings 0x%x" % start)
            for a, b, perm in re.findall(r"^\s+0x([0-9a-f]+) - 0x([0-9a-f]+) (...) ", text, re.M):
                result.append((int(a, 16), int(b, 16) + 1, perm))
            more = re.search(r"get mappings 0x([0-9a-f]+)` to continue", text)
            if not more or int(more.group(1), 16) <= start:
                return result
            start = int(more.group(1), 16)

    def read(self, address, length):
        """Returns the bytes, or None if the stub can't read there."""
        reply = self.ask("m%x,%x" % (address, length))
        if len(reply) != length * 2:
            return None
        return bytes.fromhex(reply)


def regions_of(base, next_base, mappings):
    """The readable memory belonging to one module: its code, then its data."""
    regions, expected = [], base
    for start, end, perm in mappings:
        if start < base:
            continue
        if start != expected or start >= next_base or not perm.startswith("r"):
            break
        regions.append((start, end, perm))
        expected = end
    return regions


def dump_region(stub, start, end, label):
    data, missing, shown = bytearray(), 0, -1
    for address in range(start, end, CHUNK):
        length = min(CHUNK, end - address)
        block = stub.read(address, length)
        if block is None:
            block = bytes(length)
            missing += length
        data += block
        percent = len(data) * 100 // (end - start)
        if percent != shown:
            print("\r  %s: %3d%% of %.1f MB" % (label, percent, (end - start) / 1048576), end="", flush=True)
            shown = percent
    print()
    return bytes(data), missing


def run(host, port=PORT, output=OUTPUT):
    stub = Stub(host, port)
    stub.ask("!")
    games = [pid for pid, name in stub.processes() if name == "Application"]
    if not games:
        raise RuntimeError("no running game found. Start Tales of Eternia first, and don't close it.")

    reply = stub.ask("vAttach;%x" % games[0], stop_reply=True)
    if reply[:1] not in ("T", "S"):
        raise RuntimeError("couldn't attach to the game (%s). Turn off cheats for it, restart it and try again." % reply)

    try:
        info = stub.monitor("get info")
        print(info)
        modules = sorted((int(a, 16), name.strip()) for a, name in
                         re.findall(r"^\s+0x([0-9a-f]+) - 0x[0-9a-f]+ (\S.*?)\s*$",
                                    info.split("Modules:", 1)[-1], re.M))
        if not modules:
            raise RuntimeError("the game reported no code modules")
        mappings = stub.mappings()
        notes = [info]

        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for index, (base, name) in enumerate(modules):
                # Nintendo's own loader and SDK aren't part of the game.
                if re.search(r"rtld|nnSdk|(^|_)sdk", name, re.I):
                    continue
                next_base = modules[index + 1][0] if index + 1 < len(modules) else 1 << 64
                safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
                for start, end, perm in regions_of(base, next_base, mappings):
                    entry = "%02d_%s_%010x_%s.bin" % (index, safe, start, perm.replace("-", ""))
                    data, missing = dump_region(stub, start, end, "%s %s" % (safe, perm))
                    archive.writestr(entry, data)
                    notes.append("%s base=%x start=%x end=%x unreadable=%x" % (entry, base, start, end, missing))
            if len(notes) == 1:
                raise RuntimeError("found modules but couldn't map their memory")
            archive.writestr("info.txt", "\n".join(notes))
        print("\nDone. Attach this file in the chat: " + output)
    finally:
        try:
            stub.ask("D")          # let the game carry on
        except Exception:
            print("Couldn't detach cleanly. If the game stays frozen, close it from the HOME menu.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python switch_dump.py <your Switch's IP address>")
    try:
        run(sys.argv[1])
    except (OSError, RuntimeError) as error:
        sys.exit("Failed: %s" % error)