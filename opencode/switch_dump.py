#!/usr/bin/env python3
"""Copy the running game's code off a Switch through Atmosphere's GDB stub. No keys needed.

It only reads memory. The game freezes while this runs and resumes when it finishes.
Usage:  python switch_dump.py 192.168.1.50      (your Switch's IP address)
"""
import os
import re
import socket
import sys
import zipfile

PORT = 22225
CHUNK = 0x3000          # the stub refuses reads of 16 KB or more
OUTPUT = "eternia_dump.zip"
PARTS = "eternia_parts"  # progress is kept here, so a second run carries on


class Stub:
    def __init__(self, host, port=PORT):
        self.sock = socket.create_connection((host, port), timeout=30)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buf = b""
        self.acks = True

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
        if self.acks:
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
        for _ in range(3):
            reply = self.ask("m%x,%x" % (address, length))
            if len(reply) == length * 2:
                return bytes.fromhex(reply)
        raise RuntimeError(
            "the Switch stopped answering memory reads (it said %r at %x).\n"
            "Your progress is saved. Close the game, start it again, load your save and run "
            "the same command again." % (reply[:40], address))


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


def dump_region(stub, start, end, path, label):
    """Copies start..end into the file at path, continuing from what is already there."""
    size = end - start
    done = os.path.getsize(path) if os.path.exists(path) else 0
    if done > size:
        done = 0
    shown = -1
    with open(path, "r+b" if done else "wb") as part:
        part.seek(done)
        while done < size:
            block = stub.read(start + done, min(CHUNK, size - done))
            part.write(block)
            done += len(block)
            percent = done * 100 // size
            if percent != shown:
                print("\r  %s: %3d%% of %.1f MB" % (label, percent, size / 1048576), end="", flush=True)
                shown = percent
    print()


def run(host, port=PORT, output=OUTPUT, parts=PARTS):
    stub = Stub(host, port)
    stub.ask("!")
    if stub.ask("QStartNoAckMode") == "OK":
        stub.acks = False          # one less round trip per read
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
        notes, files = [info], []
        os.makedirs(parts, exist_ok=True)

        # Only the game's own two modules matter, the battle engine first.
        for wanted in ("GameNative", "GameAssembly"):
            matches = [i for i, (_, name) in enumerate(modules) if wanted in name]
            if not matches:
                raise RuntimeError("didn't find %s in the game. Load your save first." % wanted)
            index = matches[0]
            base = modules[index][0]
            next_base = modules[index + 1][0] if index + 1 < len(modules) else 1 << 64
            regions = regions_of(base, next_base, mappings)
            if not regions:
                raise RuntimeError("couldn't map the memory of " + wanted)
            for start, end, perm in regions:
                entry = "%s_%08x_%s.bin" % (wanted, start - base, perm.replace("-", ""))
                path = os.path.join(parts, entry)
                dump_region(stub, start, end, path, "%s %s" % (wanted, perm))
                files.append((path, entry))
                notes.append("%s base=%x start=%x end=%x" % (entry, base, start, end))

        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for path, entry in files:
                archive.write(path, entry)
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