#!/usr/bin/env python3
"""Flash a pedal over the kit's J7 without touching a button.

Run by `make flash` (pedal.mk), which passes the build it just made:

  flash.py --target <TARGET> --bin build/sram/<TARGET>.bin -- make program-dfu

It resets the running firmware into the Daisy Bootloader (remote command
"bootloader"), checks that the bootloader is what answers, runs the command
after "--", waits for J7 to come back and confirms with "id" that the new
build is the one running. docs/flashing.md describes the same steps by hand.
Standard library only.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pedal_remote import Pedal, PedalError, find_port  # noqa: E402

BUTTONS = ("press and release RESET, then tap BOOT while the Seed3's USER LED pulses, "
           "and run this again (docs/flashing.md)")


def dfu_state():
    """'daisy' (Daisy Bootloader), 'rom' (the STM32's own DFU) or None."""
    out = subprocess.run(["dfu-util", "-l"], capture_output=True, text=True).stdout
    # The memory each bootloader names in its interface string
    # (docs/flashing.md, "Flash a program over J7").
    if "@Internal Flash" in out:
        return "rom"
    return "daisy" if "@Flash /0x90000000" in out else None


def wait_for(what, probe, timeout):
    end = time.time() + timeout
    while time.time() < end:
        got = probe()
        if got:
            return got
        time.sleep(0.2)
    sys.exit(f"flash: {what} did not appear within {timeout:g} s; {BUTTONS}")


def read_id():
    """The running firmware's id line, or None while J7 isn't ready."""
    try:
        with Pedal() as p:
            return p.id()
    except (PedalError, OSError):
        return None


def enter_bootloader():
    if find_port():
        try:
            with Pedal() as p:
                print("flash: replacing " + p.id().removeprefix("id "), flush=True)
                p.command("bootloader")
        except (PedalError, OSError) as e:
            sys.exit(f"flash: the firmware did not go into the bootloader ({e}); {BUTTONS}")
    if wait_for("a bootloader", dfu_state, 10) == "rom":
        sys.exit("flash: the board is in the ROM's DFU, not the Daisy Bootloader; nothing was "
                 "flashed. Press RESET, then " + BUTTONS)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--target", required=True, help="project name the new firmware must report")
    p.add_argument("--bin", required=True, type=Path, help="the image being flashed")
    p.add_argument("command", nargs="+", help="command that flashes it")
    a = p.parse_args()
    if not a.bin.exists():
        sys.exit(f"flash: {a.bin} doesn't exist")
    t0 = time.time()
    enter_bootloader()
    r = subprocess.run(a.command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    # The exit status says nothing: "Error 74" after a complete download is
    # normal (docs/flashing.md).
    if "File downloaded successfully" not in r.stdout:
        sys.exit(r.stdout + "\nflash: the download did not complete")
    line = wait_for("the new firmware on J7", read_id, 15)
    # id <project> <rev> built <date time> app=<where> flowerbox=<rev>
    head, _, tail = line.partition(" built ")
    built = tail.partition(" app=")[0]
    if head.split()[1] != a.target or not built or built.encode() not in a.bin.read_bytes():
        sys.exit(f"flash: the pedal runs {line!r}, which is not {a.bin}")
    print(f"flash: running {line.removeprefix('id ')} ({time.time() - t0:.1f} s)")


if __name__ == "__main__":
    main()
