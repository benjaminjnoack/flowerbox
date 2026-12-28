#!/usr/bin/env python3
"""Keep the computer from going to sleep while a measurement runs.

scope.py (whenever it opens the AD2) and the bench tests call hold()
themselves. For any other long job, run it under this script:
  .venv/bin/python tools/bench/awake.py -- <command> [arguments]
which exits with the command's own status.

It asks the desktop's idle service over D-Bus not to act on idleness
(org.freedesktop.ScreenSaver.Inhibit,
https://specifications.freedesktop.org/idle-inhibit-spec/latest). The
request ends with the process that made it, however that ends. The screen
stays on and unlocked meanwhile. Suspending by hand, or by closing the lid,
still works.

Not systemd-inhibit: COSMIC's idle service runs a plain "systemctl suspend",
and systemctl ignores inhibitors when it isn't run from a terminal
(systemctl(1), --check-inhibitors, systemd 255).
"""

import signal
import subprocess
import sys

_connection = None  # the request lasts as long as this stays open


def hold(why):
    """Keep the computer awake until this process ends. Returns whether that
    worked; if not, says so on stderr, and the measurement can go on."""
    global _connection
    if _connection is not None:
        return True
    conn = None
    try:
        from jeepney import DBusAddress, new_method_call
        from jeepney.io.blocking import open_dbus_connection
        from jeepney.wrappers import unwrap_msg

        service = DBusAddress("/org/freedesktop/ScreenSaver", bus_name="org.freedesktop.ScreenSaver",
                              interface="org.freedesktop.ScreenSaver")
        conn = open_dbus_connection(bus="SESSION")
        unwrap_msg(conn.send_and_get_reply(
            new_method_call(service, "Inhibit", "ss", ("flowerbox bench tools", why)), timeout=5))
    except ImportError:
        problem = "jeepney is missing: run tools/setup.sh, and use .venv/bin/python"
    except Exception as e:  # no session bus, no such service, no answer: never stop a measurement
        problem = str(e) or type(e).__name__
    else:
        _connection = conn
        return True
    if conn is not None:
        conn.close()
    print(f"warning: the computer may go to sleep during this run ({problem})", file=sys.stderr)
    return False


def main():
    command = sys.argv[1:]
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or command[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if command else 2
    hold(" ".join(command)[:200])
    try:
        child = subprocess.Popen(command)
    except OSError as e:
        print(f"{command[0]}: {e.strerror}", file=sys.stderr)
        return 127
    # Ctrl-C reaches the command by itself; stay until it has finished with it.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, lambda *_: child.terminate())
    status = child.wait()
    return status if status >= 0 else 128 - status


if __name__ == "__main__":
    sys.exit(main())
