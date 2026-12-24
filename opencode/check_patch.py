#!/usr/bin/env python3
"""Checks that the co-op patch loaded. It only reads memory.

Usage:  python check_patch.py 192.168.1.50      (your Switch's IP address)
"""
import os
import re
import socket
import sys

PORT = 22225
CHUNK = 0x3000          # the stub refuses reads of 16 KB or more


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


SITES = {'GameNative': {136380: '81008052', 136988: '81008052', 442232: '01040035', 1264984: 'c2db0c94', 4635744: 'fd7bbaa9fd030091f35301a9f55b02a9f76303a9f3ecff97481b00d008fd47f9130140f9530500b4691240b93f090071e3040054481b00d014e547f98a4e41f98ba24a394a0400b42b0400344c5941399f050071800000544a2109916b050051faffff174c5d41396c0000352c0080524c5d01391b000094750e40f9761a40f9772640f9a9820a91690e00f9c9623691691a00f9e9a20091692600f920008052010080529f66f797682e00d0096149b9e94300b9e0030191caecff97750e00f9761a00f9772600f906000094f76343a9f55b42a9f35341a9fd7bc6a8c0035fd6682e00d008812591698700b029013c918a0580520b0140f92c0140f90c8500f82b8500f84a05007161ffff5488820591890206918a0080520b0140f92c0140f90c8500f82b8500f84a05007161ffff54c0035fd6'}, 'GameAssembly': {28433928: '81008052'}}
EXPECTED_ID = "A32E6572046D830438F08A5162E04857F6BC10FE"


def check(stub):
    stub.ask("!")
    if stub.ask("QStartNoAckMode") == "OK":
        stub.acks = False
    games = [pid for pid, name in stub.processes() if name == "Application"]
    if not games:
        raise RuntimeError("no running game found. Start Tales of Eternia first.")
    reply = stub.ask("vAttach;%x" % games[0], stop_reply=True)
    if reply[:1] not in ("T", "S"):
        raise RuntimeError("couldn't attach to the game (%s). Restart it and try again." % reply)
    try:
        info = stub.monitor("get info")
        modules = [(int(a, 16), name.strip()) for a, name in
                   re.findall(r"^\s+0x([0-9a-f]+) - 0x[0-9a-f]+ (\S.*?)\s*$",
                              info.split("Modules:", 1)[-1], re.M)]
        results = {}
        for wanted, sites in SITES.items():
            bases = [a for a, name in modules if wanted in name]
            if not bases:
                print(wanted + ": not loaded. Get into the game first.")
                results[wanted] = False
                continue
            good = sum(stub.read(bases[0] + off, len(want) // 2).hex() == want for off, want in sites.items())
            results[wanted] = good == len(sites)
            print("%s: %d of %d changes are in memory" % (wanted, good, len(sites)))
            if wanted == "GameNative":
                try:
                    found = stub.read(bases[0] - 0x1000 + 0x40, 20).hex().upper()
                    print("GameNative ID on your Switch: " + found)
                    print("ID the patch is named after:  " + EXPECTED_ID)
                except RuntimeError:
                    print("(couldn't read the GameNative ID)")
        print("\nPATCH IS ACTIVE" if all(results.values()) else
              "\nPATCH IS NOT FULLY ACTIVE. Send me everything printed above.")
        return results
    finally:
        try:
            stub.ask("D")
        except Exception:
            print("Couldn't detach cleanly. If the game stays frozen, close it from the HOME menu.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python check_patch.py <your Switch's IP address>")
    try:
        check(Stub(sys.argv[1]))
    except (OSError, RuntimeError) as error:
        sys.exit("Failed: %s" % error)
