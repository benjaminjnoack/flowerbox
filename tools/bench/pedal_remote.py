#!/usr/bin/env python3
"""Talk to a Pedal-kit firmware's remote-control port.

Firmware built on flowerbox's remote_serial runs a USB CDC serial port on
the kit's USB-C (J7), which enumerates as "Electrosmith Daisy Seed
External". This client assumes the command convention in
docs/remote-control.md:

  id                      firmware revision and build time
  mode                    "mode remote" or "mode local" (toggle SW2)
  get                     one "state" line: "state name=value ... | ..."
  set <name> <value>      names and values are the firmware's own;
                          "fx on|off" (effect / bypass) by convention,
                          "match on|off" if it has a level follower
  stream <hz>             "state" lines at up to 100 Hz; 0 stops
  cpu                     audio callback time: "cpu block=... avg=... max=...
                          fx=... period=... load=...% peak=...%" (cycles)
  cpu reset               restart the max
  bootloader              reset into the Daisy Bootloader for DFU over J7
                          (firmware built with APP_TYPE=BOOT_SRAM or BOOT_QSPI)
  help                    the firmware's own command list (several lines)

Replies start with ok, err, state, mode, id or cpu (help: help). "set" works only with SW2
in the remote position.

Examples:
  pedal_remote.py id
  pedal_remote.py get
  pedal_remote.py set drive 0.7
  pedal_remote.py mode
  pedal_remote.py cpu
  pedal_remote.py monitor --hz 10     # print streamed state lines until Ctrl-C

Used as a module by scope.py. Standard library only.
"""

import argparse
import glob
import os
import select
import sys
import termios
import time
import tty

PORT_GLOB = "/dev/serial/by-id/usb-Electrosmith_Daisy_Seed_External*-if00"
REPLY_PREFIXES = ("ok", "err", "state", "mode", "id", "cpu")


class PedalError(RuntimeError):
    pass


def find_port():
    ports = sorted(glob.glob(PORT_GLOB))
    return ports[0] if ports else None


class Pedal:
    def __init__(self, port=None, timeout=1.0):
        self.port = port or find_port()
        if not self.port:
            raise PedalError("pedal not found: is the kit's USB-C (J7) connected and the "
                             "remote-control firmware flashed? (looked for " + PORT_GLOB + ")")
        self.timeout = timeout
        self.fd = os.open(self.port, os.O_RDWR | os.O_NOCTTY)
        # Raw mode: no echo (an echo would send the pedal's replies back to
        # it as commands), no line editing, no CR/LF translation.
        tty.setraw(self.fd)
        attrs = termios.tcgetattr(self.fd)
        attrs[3] &= ~termios.ECHO
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        self._buf = b""
        self._drain()

    def close(self):
        os.close(self.fd)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _drain(self, wait=0.05):
        """Discard anything pending (e.g. streamed lines)."""
        end = time.time() + wait
        while time.time() < end:
            r, _, _ = select.select([self.fd], [], [], 0.01)
            if r:
                os.read(self.fd, 4096)
                end = time.time() + wait
        self._buf = b""

    def readline(self, timeout=None):
        end = time.time() + (self.timeout if timeout is None else timeout)
        while b"\n" not in self._buf:
            left = end - time.time()
            if left <= 0:
                return None
            r, _, _ = select.select([self.fd], [], [], left)
            if r:
                self._buf += os.read(self.fd, 4096)
        line, self._buf = self._buf.split(b"\n", 1)
        return line.decode(errors="replace").rstrip("\r")

    def command(self, text):
        """Send one command and return its reply line (help: all lines)."""
        os.write(self.fd, (text.strip() + "\n").encode())
        if text.split()[0] == "help":
            lines = []
            while (ln := self.readline(timeout=0.2)) is not None:
                lines.append(ln)
            return "\n".join(lines)
        while True:
            ln = self.readline()
            if ln is None:
                raise PedalError(f"no reply to {text!r}")
            # skip streamed state lines unless we asked for one
            if ln.startswith("state") and not text.startswith("get"):
                continue
            if ln.startswith(REPLY_PREFIXES):
                if ln.startswith("err"):
                    raise PedalError(f"{text!r}: {ln}")
                return ln

    def id(self):
        return self.command("id")

    def get(self):
        return self.command("get")

    def set(self, name, value):
        if isinstance(value, float):
            value = f"{value:.4f}"
        return self.command(f"set {name} {value}")

    def cpu(self):
        """The audio callback timing from a "cpu" line, as a dict of strings."""
        return dict(item.split("=", 1) for item in self.command("cpu").split()[1:] if "=" in item)

    def mode(self):
        """'remote' or 'local' (toggle SW2)."""
        return self.command("mode").split()[1]

    def require_remote(self):
        if self.mode() != "remote":
            raise PedalError("the pedal is in local mode: flip SW2 to remote, then run this again")

    def state(self):
        """The values in effect from a "state" line, as a dict of strings."""
        head = self.get().split("|")[0].split()[1:]
        return dict(item.split("=", 1) for item in head if "=" in item)

    def value(self, name):
        return self.state()[name]

    def apply(self, spec):
        """Apply "drive=0.7 fx=on ..." (space- or comma-separated)."""
        replies = []
        for item in spec.replace(",", " ").split():
            name, _, value = item.partition("=")
            if not value:
                raise PedalError(f"bad setting {item!r}: use name=value")
            replies.append(self.set(name, value))
        return replies


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", help="serial device (default: found by USB name)")
    p.add_argument("words", nargs="*", help="command, e.g. get | set drive 0.7 | help | monitor")
    p.add_argument("--hz", type=int, default=10, help="monitor: stream rate")
    a = p.parse_args()
    if not a.words:
        a.words = ["get"]
    try:
        with Pedal(a.port) as ped:
            if a.words[0] == "monitor":
                ped.command(f"stream {a.hz}")
                try:
                    while True:
                        ln = ped.readline(timeout=2.0)
                        if ln is not None:
                            print(ln, flush=True)
                except KeyboardInterrupt:
                    pass
                finally:
                    ped.command("stream 0")
            else:
                print(ped.command(" ".join(a.words)))
    except PedalError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
