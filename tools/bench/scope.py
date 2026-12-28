#!/usr/bin/env python3
"""Drive the Analog Discovery 2 for pedal measurements.

Modes:
  capture  play a tone on W1, record CH1 (and CH2), save CSV + PNG, print
           level, gain and harmonic figures
  watch    repeat short captures and print one line per capture while
           knobs are turned; saves a metrics log at the end (Ctrl-C)
  sweep    stepped-sine frequency response: CH1 level vs W1 level per
           frequency; saves CSV + PNG
  param    step one pedal parameter over the remote-control port (e.g. the
           drive from 0 to 1) and capture at each value; saves CSV + PNG
  response frequency response with a multitone stimulus (many sines at
           once, so level matching can't flatten it), relative to the
           pedal in bypass; optionally stepping one parameter over J7

Part of flowerbox (tools/bench/); run it from the project's top
directory. When the pedal's
remote-control port (kit USB-C J7, pedal_remote.py next to this script)
is connected, the manifest's firmware column gives the flashed build's
revision as the pedal reports it, and the note ends with the pedal's state
line (exact knob values) and its "cpu" line (audio callback cycles). --set "drive=0.7 fx=on" sets controls before
the capture (parameter names are the firmware's own).

Every saved file lands in the project's bench/ directory (default: bench/
at the top of the git repository containing the current directory;
--bench-dir overrides) with a row appended to its MANIFEST.md (policy:
docs/bench.md). Close WaveForms first: only one
program can hold the device.

Run from the project, with a venv made from tools/bench/requirements.txt:
  .venv/bin/python tools/bench/scope.py capture
See tools/bench/README.md and docs/bench.md for the standard setup and
examples.
"""

import argparse
import ctypes as C
import csv
import datetime as dt
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import awake  # noqa: E402
import pedal_remote as pedal_mod  # noqa: E402

# Set by set_paths() from --bench-dir or the current git repository.
REPO = None
BENCH = None
MANIFEST = None
SCRIPT_SECTION = "## Script captures (scope.py)"
DEFAULT_SETUP = "standard (docs/bench.md)"


def set_paths(bench_dir):
    """Point REPO, BENCH and MANIFEST at the project being measured."""
    global REPO, BENCH, MANIFEST
    if bench_dir:
        BENCH = Path(bench_dir).expanduser().resolve()
    else:
        try:
            top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                                 text=True, check=True).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            sys.exit("not inside a git repository: run from the project's directory or pass --bench-dir")
        BENCH = Path(top).resolve() / "bench"
    try:
        top = subprocess.run(["git", "-C", str(BENCH.parent if not BENCH.exists() else BENCH),
                              "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        REPO = Path(top).resolve()
    except (subprocess.CalledProcessError, FileNotFoundError):
        REPO = BENCH.parent
    MANIFEST = BENCH / "MANIFEST.md"

# Constants from Digilent's dwfconstants.py (WaveForms 3.25.1 samples)
HDWF_NONE = 0
NODE_CARRIER = 0
FUNC_SINE = 1
FUNC_CUSTOM = 30
ACQMODE_SINGLE = 0
FILTER_AVERAGE = 1
STATE_DONE = 2
PARAM_ON_CLOSE = 4  # 0 continue, 1 stop, 2 shutdown

PEDAL = None  # pedal_mod.Pedal when the remote-control port is connected


# ---------------------------------------------------------------- device

class AD2:
    """Minimal wrapper over libdwf for W1 and the two scope channels."""

    def __init__(self, vrange=5.0):
        self.dwf = C.cdll.LoadLibrary("libdwf.so")
        self.h = C.c_int()
        self._ok(self.dwf.FDwfParamSet(PARAM_ON_CLOSE, 1), "set on-close")
        if not self.dwf.FDwfDeviceOpen(-1, C.byref(self.h)) or self.h.value == HDWF_NONE:
            raise SystemExit(
                "Could not open the Analog Discovery: " + self._err()
                + "\nIs WaveForms still running? Close it (or release the device) and retry.")
        awake.hold("measuring with the Analog Discovery")
        self.dwf.FDwfDeviceAutoConfigureSet(self.h, 0)
        nbuf = C.c_int()
        self.dwf.FDwfAnalogInBufferSizeInfo(self.h, 0, C.byref(nbuf))
        self.bufmax = nbuf.value
        self.vrange = vrange
        d = self.dwf
        d.FDwfAnalogInChannelEnableSet(self.h, -1, 1)
        d.FDwfAnalogInChannelRangeSet(self.h, -1, C.c_double(vrange))
        d.FDwfAnalogInChannelOffsetSet(self.h, -1, C.c_double(0))
        d.FDwfAnalogInChannelFilterSet(self.h, -1, FILTER_AVERAGE)
        d.FDwfAnalogInAcquisitionModeSet(self.h, ACQMODE_SINGLE)
        self._ok(d.FDwfAnalogInConfigure(self.h, 1, 0), "configure scope")
        time.sleep(2)  # Digilent: wait for the input offset to settle

    def _err(self):
        buf = C.create_string_buffer(512)
        self.dwf.FDwfGetLastErrorMsg(buf)
        return buf.value.decode(errors="replace").strip()

    def _ok(self, ret, what):
        if not ret:
            raise RuntimeError(f"{what}: {self._err()}")

    def tone(self, freq, amp):
        d, h = self.dwf, self.h
        d.FDwfAnalogOutNodeEnableSet(h, 0, NODE_CARRIER, 1)
        d.FDwfAnalogOutNodeFunctionSet(h, 0, NODE_CARRIER, FUNC_SINE)
        d.FDwfAnalogOutNodeFrequencySet(h, 0, NODE_CARRIER, C.c_double(freq))
        d.FDwfAnalogOutNodeAmplitudeSet(h, 0, NODE_CARRIER, C.c_double(amp))
        d.FDwfAnalogOutNodeOffsetSet(h, 0, NODE_CARRIER, C.c_double(0))
        self._ok(d.FDwfAnalogOutConfigure(h, 0, 1), "start W1")

    def custom(self, data, f_rep, amp):
        """Play one period of `data` (normalised to +-1) repeatedly on W1."""
        d, h = self.dwf, self.h
        buf = (C.c_double * len(data))(*data)
        d.FDwfAnalogOutNodeEnableSet(h, 0, NODE_CARRIER, 1)
        d.FDwfAnalogOutNodeFunctionSet(h, 0, NODE_CARRIER, FUNC_CUSTOM)
        self._ok(d.FDwfAnalogOutNodeDataSet(h, 0, NODE_CARRIER, buf, len(data)), "W1 data")
        d.FDwfAnalogOutNodeFrequencySet(h, 0, NODE_CARRIER, C.c_double(f_rep))
        d.FDwfAnalogOutNodeAmplitudeSet(h, 0, NODE_CARRIER, C.c_double(amp))
        d.FDwfAnalogOutNodeOffsetSet(h, 0, NODE_CARRIER, C.c_double(0))
        self._ok(d.FDwfAnalogOutConfigure(h, 0, 1), "start W1")
        got = C.c_double()
        d.FDwfAnalogOutNodeFrequencyGet(h, 0, NODE_CARRIER, C.byref(got))
        return got.value

    def tone_off(self):
        self.dwf.FDwfAnalogOutConfigure(self.h, 0, 0)
        self.dwf.FDwfAnalogOutReset(self.h, 0)

    def set_rate(self, fs, n):
        d, h = self.dwf, self.h
        n = min(n, self.bufmax)
        d.FDwfAnalogInFrequencySet(h, C.c_double(fs))
        d.FDwfAnalogInBufferSizeSet(h, n)
        self._ok(d.FDwfAnalogInConfigure(h, 1, 0), "configure scope")
        got, nb = C.c_double(), C.c_int()
        d.FDwfAnalogInFrequencyGet(h, C.byref(got))
        d.FDwfAnalogInBufferSizeGet(h, C.byref(nb))
        return got.value, nb.value

    def acquire(self, n):
        d, h = self.dwf, self.h
        self._ok(d.FDwfAnalogInConfigure(h, 0, 1), "start scope")
        sts = C.c_byte()
        t0 = time.time()
        while True:
            self._ok(d.FDwfAnalogInStatus(h, 1, C.byref(sts)), "scope status")
            if sts.value == STATE_DONE:
                break
            if time.time() - t0 > 30:
                raise RuntimeError("scope acquisition timed out")
            time.sleep(0.005)
        out = []
        for ch in (0, 1):
            buf = (C.c_double * n)()
            d.FDwfAnalogInStatusData(h, ch, buf, n)
            out.append(np.frombuffer(buf, dtype=np.float64).copy())
        return out

    def close(self):
        try:
            self.tone_off()
        finally:
            self.dwf.FDwfDeviceClose(self.h)


# -------------------------------------------------------------- analysis

def bh4(n):
    """4-term Blackman-Harris window (main lobe +-4 bins, sidelobes -92 dB)."""
    k = np.arange(n) / n
    a = (0.35875, 0.48829, 0.14128, 0.01168)
    return a[0] - a[1] * np.cos(2 * np.pi * k) + a[2] * np.cos(4 * np.pi * k) - a[3] * np.cos(6 * np.pi * k)


def spectrum(x):
    w = bh4(len(x))
    X = np.fft.rfft((x - x.mean()) * w)
    return X, w


def tone_at(X, w, fs, f, search=5, lobe=5):
    """Amplitude (V peak) and phase of the tone nearest f, from lobe energy."""
    n = len(w)
    b = int(round(f * n / fs))
    lo, hi = max(1, b - search), min(len(X) - 1, b + search)
    if lo >= hi:
        return 0.0, 0.0, f
    pk = lo + int(np.argmax(np.abs(X[lo:hi + 1])))
    s = slice(max(1, pk - lobe), min(len(X), pk + lobe + 1))
    energy = np.sum(np.abs(X[s]) ** 2)
    amp = math.sqrt(4 * energy / (n * np.sum(w ** 2)))
    return amp, float(np.angle(X[pk])), pk * fs / n


def analyze(x, fs, f0, ref_amp=None, ref=None, nharm=9, fmax=20000.0):
    """Level, gain and harmonic figures for one channel."""
    dc = float(x.mean())
    r = {
        "dc": dc,
        "pk_pos": float(x.max() - dc),
        "pk_neg": float(dc - x.min()),
        "rms_ac": float(x.std()),
        "clip_scope": bool(np.max(np.abs(x)) > 0.98 * RANGE_HALF[0]),
    }
    if not f0:
        return r
    X, w = spectrum(x)
    a1, ph1, f1 = tone_at(X, w, fs, f0)
    r.update(f1=f1, a1=a1)
    harm = []
    for k in range(2, nharm + 2):
        fk = k * f1
        if fk > min(fs / 2 * 0.9, fmax):
            break
        ak, _, _ = tone_at(X, w, fs, fk, search=2)
        harm.append((k, ak))
    r["harm"] = harm
    if a1 > 0 and harm:
        r["harm_dbc"] = {k: 20 * math.log10(max(ak, 1e-12) / a1) for k, ak in harm}
        r["thd"] = math.sqrt(sum(ak ** 2 for _, ak in harm)) / a1
        even = sum(ak ** 2 for k, ak in harm if k % 2 == 0)
        odd = sum(ak ** 2 for k, ak in harm if k % 2 == 1)
        r["even_odd_db"] = 10 * math.log10(max(even, 1e-24) / max(odd, 1e-24))
    if ref is not None:
        Xr, wr = spectrum(ref)
        ar, phr, _ = tone_at(Xr, wr, fs, f0)
        r["ref_amp"] = ar
        r["phase_deg"] = (math.degrees(ph1 - phr) + 180) % 360 - 180
    elif ref_amp:
        r["ref_amp"] = ref_amp
    if r.get("ref_amp") and a1 > 0:
        r["gain_db"] = 20 * math.log10(a1 / r["ref_amp"])
    return r


RANGE_HALF = [2.5]  # set from --range in main()


def mv(v):
    return f"{v * 1000:+.1f} mV"


def summary_line(r):
    s = f"DC {mv(r['dc'])}  pk +{r['pk_pos'] * 1000:.1f}/-{r['pk_neg'] * 1000:.1f} mV  RMS {r['rms_ac'] * 1000:.1f} mV"
    if "a1" in r:
        s += f"  fund {r['a1'] * 1000:.1f} mV"
    if "gain_db" in r:
        s += f"  gain {r['gain_db']:+.2f} dB"
    if "phase_deg" in r:
        s += f"  phase {r['phase_deg']:+.1f} deg"
    if "thd" in r:
        s += f"  THD {r['thd'] * 100:.2f}%"
        h = r["harm_dbc"]
        s += "  " + " ".join(f"H{k} {h[k]:.0f}" for k in sorted(h)[:4]) + " dBc"
    if r.get("clip_scope"):
        s += "  [SCOPE RANGE EXCEEDED: use --range 50]"
    return s


# ------------------------------------------------------------ record keeping

def firmware_ref():
    if PEDAL is not None:
        try:
            return f"flashed: {PEDAL.id().removeprefix('id ')} (reported over J7)"
        except pedal_mod.PedalError:
            pass
    try:
        sha = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--untracked-files=no",
                                "--", ".", ":!bench", ":!docs", ":!*.md", ":!.gitignore"],
                               capture_output=True, text=True).stdout.strip()
        return f"repo HEAD {sha}{'-dirty' if dirty else ''} (flashed build not checked)"
    except Exception:
        return "unknown"


def out_path(stamp, label, ext):
    BENCH.mkdir(parents=True, exist_ok=True)
    base = f"{stamp.strftime('%Y-%m-%d-%H%M')}-{label}"
    p = BENCH / f"{base}.{ext}"
    i = 2
    while p.exists():
        p = BENCH / f"{base}-{i}.{ext}"
        i += 1
    return p


def manifest_row(files, mode_signal, capture, results, setup, note):
    text = MANIFEST.read_text() if MANIFEST.exists() else "# Bench captures\n"
    headings = [ln for ln in text.splitlines() if ln.startswith("## ")]
    if not headings or headings[-1] != SCRIPT_SECTION:
        text = text.rstrip("\n") + "\n\n" + SCRIPT_SECTION + "\n\n" + (
            "Rows appended by the script. \"Setup\" refers to the standard setup in\n"
            "docs/bench.md unless it says otherwise; the\n"
            "firmware column is the repo HEAD at capture time, not a check of what\n"
            "was flashed, unless it says \"reported over J7\". Add knob positions\n"
            "and readings to \"Note\".\n\n"
            "| File | Firmware | Mode / signal | Capture | Results | Setup | Note |\n"
            "|------|----------|---------------|---------|---------|-------|------|\n")
    if PEDAL is not None:
        try:
            note = (note + " " if note else "") + "Pedal " + PEDAL.get()
        except pedal_mod.PedalError as e:
            note = (note + " " if note else "") + f"(pedal state not read: {e})"
        try:
            note += " " + PEDAL.command("cpu")
        except pedal_mod.PedalError:
            pass  # firmware from before the "cpu" command
    cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    flist = "<br>".join(f"`{f.name}`" for f in files)
    row = "| " + " | ".join(cell(c) for c in (flist, firmware_ref(), mode_signal, capture, results, setup, note or "")) + " |\n"
    if not text.endswith("\n"):
        text += "\n"
    MANIFEST.write_text(text + row)


def results_cell(r):
    parts = [f"DC {mv(r['dc'])}", f"pk +{r['pk_pos'] * 1000:.0f}/-{r['pk_neg'] * 1000:.0f} mV"]
    if "gain_db" in r:
        parts.append(f"gain {r['gain_db']:+.2f} dB")
    if "thd" in r:
        h = r["harm_dbc"]
        parts.append(f"THD {r['thd'] * 100:.2f}%")
        parts.append(" ".join(f"H{k} {h[k]:.0f}" for k in sorted(h)[:3]) + " dBc")
    return ", ".join(parts)


# ------------------------------------------------------------------ plotting

def plot_capture(path, fs, ch1, ch2, f0, r1, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 8))
    t = np.arange(len(ch1)) / fs
    start = 0
    if f0:
        ac = ch1 - ch1.mean()
        z = np.where((ac[:-1] < 0) & (ac[1:] >= 0))[0]
        start = int(z[0]) if len(z) else 0
        stop = min(len(ch1), start + int(5 * fs / f0))
    else:
        stop = len(ch1)
    sl = slice(start, stop)
    a.plot((t[sl] - t[start]) * 1000, ch1[sl] * 1000, label="CH1")
    if ch2 is not None:
        a.plot((t[sl] - t[start]) * 1000, ch2[sl] * 1000, label="CH2", alpha=0.7)
    a.axhline(0, color="k", lw=0.5)
    a.set_xlabel("ms")
    a.set_ylabel("mV")
    import textwrap
    a.set_title("\n".join(textwrap.wrap(title, 120)), fontsize=9)
    a.legend(loc="upper right")
    a.grid(alpha=0.3)

    X, w = spectrum(ch1)
    f = np.arange(len(X)) * fs / len(ch1)
    amp = np.sqrt(4 * np.abs(X) ** 2 / (len(ch1) * np.sum(w ** 2)))  # per-bin, V peak equiv
    b.semilogx(f[1:], 20 * np.log10(np.maximum(amp[1:], 1e-9)), lw=0.7)
    if "harm" in r1:
        b.plot([r1["f1"]] + [k * r1["f1"] for k, _ in r1["harm"]],
               [20 * math.log10(max(r1["a1"], 1e-12))] + [20 * math.log10(max(ak, 1e-12)) for _, ak in r1["harm"]],
               "rv", ms=5, label="fundamental + harmonics")
        b.legend(loc="upper right")
    b.set_xlim(20, min(fs / 2, 24000))
    b.set_xlabel("Hz")
    b.set_ylabel("dBV (peak)")
    b.grid(alpha=0.3, which="both")
    b.text(0.01, 0.02, summary_line(r1), transform=b.transAxes, fontsize=7, family="monospace")
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


# --------------------------------------------------------------------- modes

def plan_rate(dev, f0, n, cycles=None, fs=None):
    """Sample rate and buffer, and f0 snapped to an FFT bin."""
    n = min(n, dev.bufmax)
    if fs is None:
        fs = f0 * n / cycles if (f0 and cycles) else 100_000.0
    fs, n = dev.set_rate(fs, n)
    if f0:
        f0 = max(1, round(f0 * n / fs)) * fs / n
    return fs, n, f0


def cmd_capture(dev, a):
    f0 = None if a.no_gen else a.freq
    fs, n, f0 = plan_rate(dev, f0, a.samples, fs=a.fs)
    if f0:
        dev.tone(f0, a.amp)
        time.sleep(a.settle)
    ch1, ch2 = dev.acquire(n)
    r1 = analyze(ch1, fs, f0, ref_amp=None if a.ch2_ref else (a.amp if f0 else None),
                 ref=ch2 if a.ch2_ref else None)
    print(f"fs {fs:.0f} Hz, {n} samples, tone {f'{f0:.2f} Hz {a.amp * 1000:.0f} mV pk' if f0 else 'off'}")
    print("CH1: " + summary_line(r1))
    if a.ch2 or a.ch2_ref:
        print("CH2: " + summary_line(analyze(ch2, fs, f0)))
    if a.no_save:
        return
    stamp = dt.datetime.now()
    csvp = out_path(stamp, a.label, "csv")
    pngp = csvp.with_suffix(".png")
    cols = [np.arange(n) / fs, ch1] + ([ch2] if (a.ch2 or a.ch2_ref) else [])
    hdr = "t_s,ch1_v" + (",ch2_v" if (a.ch2 or a.ch2_ref) else "")
    np.savetxt(csvp, np.column_stack(cols), delimiter=",", header=hdr, comments="", fmt="%.7g")
    plot_capture(pngp, fs, ch1, ch2 if (a.ch2 or a.ch2_ref) else None, f0, r1,
                 f"{csvp.stem}  ({a.note or 'no note'})")
    sig = f"capture; W1 sine {f0:.1f} Hz {a.amp * 1000:.0f} mV pk" if f0 else "capture; W1 off"
    cap = f"{n} samples at {fs:.0f} Hz, range {a.range:g} V, DC, avg filter"
    manifest_row([csvp, pngp], sig, cap, results_cell(r1), a.setup, a.note)
    print(f"saved {csvp.relative_to(REPO)} and {pngp.name}; manifest row added")


def cmd_watch(dev, a):
    f0 = None if a.no_gen else a.freq
    fs, n, f0 = plan_rate(dev, f0, min(a.samples, 4096), fs=a.fs)
    if f0:
        dev.tone(f0, a.amp)
        time.sleep(a.settle)
    rows, t0 = [], time.time()
    print(f"watching: fs {fs:.0f} Hz, {n} samples, tone {f'{f0:.1f} Hz {a.amp * 1000:.0f} mV pk' if f0 else 'off'}; Ctrl-C to stop",
          flush=True)
    try:
        while a.count == 0 or len(rows) < a.count:
            ch1, _ = dev.acquire(n)
            r = analyze(ch1, fs, f0, ref_amp=a.amp if f0 else None)
            t = time.time() - t0
            print(f"{t:6.1f}s  " + summary_line(r), flush=True)
            h = r.get("harm_dbc", {})
            rows.append([round(t, 2), r["dc"], r["pk_pos"], r["pk_neg"], r["rms_ac"], r.get("a1", ""),
                         r.get("gain_db", ""), r.get("thd", ""), h.get(2, ""), h.get(3, ""), h.get(4, ""), h.get(5, "")])
            time.sleep(max(0.0, a.interval - (time.time() - t0 - t)))
    except KeyboardInterrupt:
        print()
    if a.no_save or not rows:
        return
    stamp = dt.datetime.now()
    p = out_path(stamp, a.label, "csv")
    with p.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["t_s", "dc_v", "pk_pos_v", "pk_neg_v", "rms_ac_v", "fund_v", "gain_db", "thd",
                     "h2_dbc", "h3_dbc", "h4_dbc", "h5_dbc"])
        wr.writerows(rows)
    sig = f"watch; W1 sine {f0:.1f} Hz {a.amp * 1000:.0f} mV pk" if f0 else "watch; W1 off"
    gains = [x[6] for x in rows if x[6] != ""]
    res = f"{len(rows)} captures over {rows[-1][0]:.0f} s" + (
        f"; gain {min(gains):+.1f} to {max(gains):+.1f} dB" if gains else "")
    manifest_row([p], sig, f"{n} samples at {fs:.0f} Hz every {a.interval:g} s", res, a.setup, a.note)
    print(f"saved {p.relative_to(REPO)}; manifest row added")


def cmd_sweep(dev, a):
    freqs = np.geomspace(a.start, a.stop, a.points)
    out = []
    for f in freqs:
        fs, n, f0 = plan_rate(dev, f, a.samples, cycles=40)
        dev.tone(f0, a.amp)
        time.sleep(max(a.settle, 10 / f0))
        ch1, ch2 = dev.acquire(n)
        r = analyze(ch1, fs, f0, ref_amp=None if a.ch2_ref else a.amp, ref=ch2 if a.ch2_ref else None)
        out.append((f0, r.get("gain_db", float("nan")), r.get("phase_deg", float("nan")), r.get("thd", float("nan"))))
        print(f"{f0:8.1f} Hz  gain {out[-1][1]:+6.2f} dB" + (f"  phase {out[-1][2]:+6.1f} deg" if a.ch2_ref else "")
              + f"  THD {out[-1][3] * 100:.2f}%", flush=True)
    if a.no_save:
        return
    stamp = dt.datetime.now()
    csvp = out_path(stamp, a.label, "csv")
    pngp = csvp.with_suffix(".png")
    with csvp.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["freq_hz", "gain_db", "phase_deg", "thd"])
        wr.writerows(out)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.semilogx([o[0] for o in out], [o[1] for o in out], "o-")
    ax.set_xlabel("Hz")
    ax.set_ylabel("CH1 / W1 (dB)")
    ax.grid(alpha=0.3, which="both")
    import textwrap
    ax.set_title("\n".join(textwrap.wrap(f"{csvp.stem}  ({a.note or 'no note'})", 110)), fontsize=9)
    fig.tight_layout()
    fig.savefig(pngp, dpi=90)
    plt.close(fig)
    g = [o[1] for o in out]
    res = f"gain {min(g):+.1f} to {max(g):+.1f} dB"
    manifest_row([csvp, pngp], f"sweep; W1 sine {a.start:g}-{a.stop:g} Hz, {a.points} points, {a.amp * 1000:.0f} mV pk",
                 "40 cycles per point", res, a.setup, a.note)
    print(f"saved {csvp.relative_to(REPO)} and {pngp.name}; manifest row added")


def parse_values(spec):
    """"0:1:11" -> 11 values from 0 to 1; "0,0.25,0.5" -> that list."""
    if ":" in spec:
        lo, hi, n = spec.split(":")
        return [float(v) for v in np.linspace(float(lo), float(hi), int(n))]
    return [float(v) for v in spec.split(",")]


def cmd_param(dev, a):
    if PEDAL is None:
        sys.exit("param mode needs the pedal's remote-control port (pedal_remote.py)")
    values = parse_values(a.values)
    before = PEDAL.value(a.param)
    f0 = None if a.no_gen else a.freq
    fs, n, f0 = plan_rate(dev, f0, a.samples, fs=a.fs)
    if f0:
        dev.tone(f0, a.amp)
        time.sleep(a.settle)
    rows = []
    for v in values:
        PEDAL.set(a.param, float(v))
        time.sleep(a.step_settle)
        ch1, _ = dev.acquire(n)
        r = analyze(ch1, fs, f0, ref_amp=a.amp if f0 else None)
        print(f"{a.param} {v:.3f}  " + summary_line(r), flush=True)
        h = r.get("harm_dbc", {})
        rows.append([v, r["dc"], r["pk_pos"], r["pk_neg"], r["rms_ac"], r.get("a1", ""),
                     r.get("gain_db", ""), r.get("thd", ""), h.get(2, ""), h.get(3, ""), h.get(4, ""), h.get(5, "")])
    if a.no_save:
        if not a.keep:
            PEDAL.set(a.param, before)
        return
    stamp = dt.datetime.now()
    csvp = out_path(stamp, a.label, "csv")
    pngp = csvp.with_suffix(".png")
    with csvp.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow([a.param, "dc_v", "pk_pos_v", "pk_neg_v", "rms_ac_v", "fund_v", "gain_db", "thd",
                     "h2_dbc", "h3_dbc", "h4_dbc", "h5_dbc"])
        wr.writerows(rows)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import textwrap
    fig, ax = plt.subplots(figsize=(10, 5))
    xs = [r[0] for r in rows]
    if f0:
        ax.plot(xs, [r[7] * 100 for r in rows], "o-", label="THD (%)")
        ax2 = ax.twinx()
        ax2.plot(xs, [r[6] for r in rows], "s--", color="tab:orange", label="gain (dB)")
        ax2.set_ylabel("gain (dB)")
        ax.set_ylabel("THD (%)")
    else:
        ax.plot(xs, [r[4] * 1e6 for r in rows], "o-")
        ax.set_ylabel("AC rms (uV)")
    ax.set_xlabel(f"{a.param} (0..1, set over J7)")
    ax.grid(alpha=0.3)
    ax.set_title("\n".join(textwrap.wrap(f"{csvp.stem}  ({a.note or 'no note'})", 110)), fontsize=9)
    fig.tight_layout()
    fig.savefig(pngp, dpi=90)
    plt.close(fig)
    sig = (f"param; {a.param} {values[0]:g}..{values[-1]:g} in {len(values)} steps; "
           + (f"W1 sine {f0:.1f} Hz {a.amp * 1000:.0f} mV pk" if f0 else "W1 off"))
    cap = f"{n} samples at {fs:.0f} Hz per step, {a.step_settle:g} s settle, range {a.range:g} V, DC, avg filter"
    if f0:
        thd = [r[7] for r in rows]
        res = f"THD {min(thd) * 100:.2f}% to {max(thd) * 100:.2f}%"
    else:
        res = f"AC rms {min(r[4] for r in rows) * 1e6:.0f} to {max(r[4] for r in rows) * 1e6:.0f} uV"
    manifest_row([csvp, pngp], sig, cap, res, a.setup, a.note)
    if not a.keep:
        PEDAL.set(a.param, before)
    print(f"saved {csvp.relative_to(REPO)} and {pngp.name}; manifest row added")


# ------------------------------------------------------------ multitone

AWG_N = 4096          # W1 custom buffer (device config 0)
MT_FS = 100_000.0     # scope rate; 100 MHz / 1000
MT_N = 8192           # scope buffer: 81.92 ms = one W1 period at 50 kS/s


def multitone(fmin, fmax, ntones):
    """One W1 period of log-spaced sines on exact FFT bins, Schroeder phases.

    The W1 buffer (4096 samples) plays at 50 kS/s, so one period lasts
    81.92 ms, the same as an 8192-sample capture at 100 kHz: tone k of the
    period lands exactly on FFT bin k (12.2 Hz apart). Both rates divide
    the AD2's 100 MHz clock, so no window is needed.
    """
    f_rep = MT_FS / MT_N
    ks = np.unique(np.round(np.geomspace(fmin, fmax, ntones) / f_rep).astype(int))
    ks = ks[(ks >= 1) & (ks < AWG_N // 2)]
    n = np.arange(AWG_N)
    m = len(ks)
    phases = -np.pi * np.arange(m) * (np.arange(m) + 1) / m  # Schroeder: low crest factor
    x = np.zeros(AWG_N)
    for k, ph in zip(ks, phases):
        x += np.cos(2 * np.pi * k * n / AWG_N + ph)
    crest = np.max(np.abs(x)) / np.sqrt(np.mean(x ** 2))
    return x / np.max(np.abs(x)), ks, f_rep, crest


def mt_measure(dev, n, ks, avg):
    """Mean magnitude (V peak) at the tone bins, and the median of the others."""
    mags, floors = [], []
    for _ in range(avg):
        ch1, _ = dev.acquire(n)
        X = np.abs(np.fft.rfft(ch1 - ch1.mean())) * 2 / n
        mags.append(X[ks])
        other = np.ones(len(X), bool)
        other[ks] = False
        other[:2] = False
        floors.append(np.median(X[other]))
    return np.mean(mags, axis=0), float(np.mean(floors))


def set_match(a, value):
    """Switch the firmware's level follower ('set match'), if it has one.

    Returns False when the firmware rejects the command, so callers don't
    try to restore it."""
    try:
        PEDAL.set("match", value)
        return True
    except pedal_mod.PedalError as e:
        print(f"note: level matching not switched ({e}); a level follower in the firmware "
              "would distort the curves", file=sys.stderr)
        return False


def cmd_response(dev, a):
    if PEDAL is None:
        sys.exit("response mode needs the pedal's remote-control port (pedal_remote.py)")
    before = PEDAL.value(a.param) if a.param else None
    data, ks, f_rep, crest = multitone(a.fmin, a.fmax, a.tones)
    fs, n = dev.set_rate(MT_FS, MT_N)
    if abs(fs - MT_FS) > 1 or n != MT_N:
        sys.exit(f"scope gave {fs} Hz / {n} samples, need {MT_FS} / {MT_N}")
    got = dev.custom(data, f_rep, a.amp)
    if abs(got - f_rep) > 1e-6 * f_rep:
        print(f"warning: W1 period rate {got} Hz, wanted {f_rep} Hz", file=sys.stderr)
    freqs = ks * fs / n
    print(f"multitone: {len(ks)} tones {freqs[0]:.1f}-{freqs[-1]:.0f} Hz, {a.amp * 1000:.0f} mV pk "
          f"(crest {crest:.2f}, about {a.amp / crest / math.sqrt(len(ks) / 2) * 1000:.1f} mV pk per tone)", flush=True)
    time.sleep(a.settle)

    # Level matching (Balance) follows the multitone's 12.2 Hz envelope and
    # modulates the gain, which corrupts strongly attenuated tones; switch
    # it off so the curves show the filters alone (firmware 'set match').
    match_ok = set_match(a, "on" if a.match else "off")
    PEDAL.set("fx", "off")
    time.sleep(a.step_settle)
    ref, ref_floor = mt_measure(dev, n, ks, a.avg)
    print(f"bypass reference: tones {20 * np.log10(np.median(ref)):.1f} dBV median, "
          f"floor {20 * np.log10(ref_floor):.1f} dBV", flush=True)
    PEDAL.set("fx", "on")
    values = parse_values(a.values) if a.param else [None]
    curves, floors = [], []
    for v in values:
        if a.param:
            PEDAL.set(a.param, float(v))
        time.sleep(a.step_settle)
        mag, fl = mt_measure(dev, n, ks, a.avg)
        h = 20 * np.log10(mag / ref)
        curves.append(h)
        floors.append(fl)
        i1k = int(np.argmin(np.abs(freqs - 1000)))
        print(f"{(a.param + ' ' + format(v, '.3f')) if a.param else 'effect'}:  "
              f"{freqs[0]:.0f} Hz {h[0]:+.1f}  100 Hz {h[np.argmin(np.abs(freqs - 100))]:+.1f}  "
              f"1 kHz {h[i1k]:+.1f}  5 kHz {h[np.argmin(np.abs(freqs - 5000))]:+.1f}  "
              f"{freqs[-1] / 1000:.0f} kHz {h[-1]:+.1f} dB", flush=True)
    if a.no_save:
        if match_ok:
            PEDAL.set("match", "on")
        if a.param and not a.keep:
            PEDAL.set(a.param, before)
        return
    stamp = dt.datetime.now()
    csvp = out_path(stamp, a.label, "csv")
    pngp = csvp.with_suffix(".png")
    cols = [f"{a.param}={v:.3f}_db" for v in values] if a.param else ["effect_db"]
    with csvp.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["freq_hz", "bypass_v_pk"] + cols)
        for i, f in enumerate(freqs):
            wr.writerow([f"{f:.3f}", f"{ref[i]:.6g}"] + [f"{c[i]:.3f}" for c in curves])
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import textwrap
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ramp = plt.get_cmap("Blues")(np.linspace(0.35, 0.95, len(curves)))
    for c, col, name in zip(curves, ramp, cols):
        ax.semilogx(freqs, c, "-", color=col, lw=2, label=name.removesuffix("_db"))
    ax.set_xlabel("Hz")
    ax.set_ylabel("effect / bypass (dB)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, frameon=False)
    ax.set_title("\n".join(textwrap.wrap(f"{csvp.stem}  ({a.note or 'no note'})", 110)), fontsize=9)
    fig.tight_layout()
    fig.savefig(pngp, dpi=90)
    plt.close(fig)
    sig = (f"response; multitone {len(ks)} tones {freqs[0]:.0f}-{freqs[-1]:.0f} Hz, {a.amp * 1000:.0f} mV pk, "
           f"crest {crest:.2f}, Schroeder phases; reference = pedal in bypass (fx off over J7); "
           + (f"level matching {'on' if a.match else 'off (set match off)'}" if match_ok
              else "level matching not switchable (firmware has no 'set match')")
           + (f"; {a.param} {values[0]:g}..{values[-1]:g} in {len(values)} steps" if a.param else ""))
    cap = (f"{n} samples at {fs:.0f} Hz (one W1 period, tones on exact bins, no window), mean of {a.avg} "
           f"magnitudes per point, {a.step_settle:g} s settle, range {a.range:g} V, DC, avg filter")
    span = [f"{min(c):+.1f} to {max(c):+.1f} dB" for c in curves]
    res = (f"bypass tones median {20 * np.log10(np.median(ref)):.1f} dBV, off-tone floor "
           f"{20 * np.log10(max(floors + [ref_floor])):.1f} dBV or lower; curves span " + "; ".join(span))
    manifest_row([csvp, pngp], sig, cap, res, a.setup, a.note)
    if match_ok:
        PEDAL.set("match", "on")
    if a.param and not a.keep:
        PEDAL.set(a.param, before)
    print(f"saved {csvp.relative_to(REPO)} and {pngp.name}; manifest row added")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)

    def common(sp, label):
        sp.add_argument("--amp", type=float, default=0.15, help="W1 amplitude, V peak (default 0.15)")
        sp.add_argument("--range", type=float, default=5.0, help="scope range, V span: 5 (+-2.5 V) or 50")
        sp.add_argument("--samples", type=int, default=8192, help="samples per capture (capped at device buffer)")
        sp.add_argument("--settle", type=float, default=0.5, help="seconds to wait after starting the tone")
        sp.add_argument("--ch2-ref", action="store_true", help="CH2 is on the input: gain and phase vs CH2")
        sp.add_argument("--label", default=label, help="file-name label, e.g. j3-drive-max")
        sp.add_argument("--note", default="", help="context for the manifest: knob positions, switch states")
        sp.add_argument("--setup", default=DEFAULT_SETUP, help="connections if not the standard setup")
        sp.add_argument("--no-save", action="store_true", help="print only; save nothing")
        sp.add_argument("--set", default="", help='pedal settings first, e.g. "drive=0.7 fx=on" (needs J7)')
        sp.add_argument("--no-pedal", action="store_true", help="don't use the pedal's remote-control port")
        sp.add_argument("--bench-dir", default="",
                        help="where captures and MANIFEST.md go (default: bench/ at the current git repo's top)")

    c = sub.add_parser("capture", help="one capture, saved with plot")
    common(c, "capture")
    c.add_argument("--freq", type=float, default=1000.0)
    c.add_argument("--fs", type=float, default=None, help="sample rate (default 100 kHz)")
    c.add_argument("--no-gen", action="store_true", help="W1 off (noise / offset only)")
    c.add_argument("--ch2", action="store_true", help="also save and report CH2")

    w = sub.add_parser("watch", help="repeat captures, one line each, until Ctrl-C")
    common(w, "watch")
    w.add_argument("--freq", type=float, default=1000.0)
    w.add_argument("--fs", type=float, default=None)
    w.add_argument("--no-gen", action="store_true")
    w.add_argument("--interval", type=float, default=0.5, help="seconds between captures")
    w.add_argument("--count", type=int, default=0, help="stop after this many captures (0 = until Ctrl-C)")

    s = sub.add_parser("sweep", help="stepped-sine frequency response")
    common(s, "sweep")
    s.add_argument("--start", type=float, default=30.0)
    s.add_argument("--stop", type=float, default=15000.0)
    s.add_argument("--points", type=int, default=30)

    m = sub.add_parser("param", help="step a pedal parameter over J7, capture at each value")
    common(m, "param")
    m.add_argument("--param", required=True, help="parameter name as the firmware's 'set' knows it, e.g. drive")
    m.add_argument("--values", default="0:1:11", help='"lo:hi:n" or "v1,v2,..." (default 0:1:11)')
    m.add_argument("--step-settle", type=float, default=0.5,
                   help="seconds after each change (level matching settles at about 10 Hz)")
    m.add_argument("--keep", action="store_true", help="leave the parameter at the last value (default: restore it)")
    m.add_argument("--freq", type=float, default=1000.0)
    m.add_argument("--fs", type=float, default=None)
    m.add_argument("--no-gen", action="store_true")

    r = sub.add_parser("response", help="multitone frequency response vs bypass, optionally stepping a parameter")
    common(r, "response")
    r.add_argument("--param", default="", help="parameter to step, as the firmware's 'set' knows it (default: none)")
    r.add_argument("--values", default="0:1:5", help='"lo:hi:n" or "v1,v2,..." (default 0:1:5)')
    r.add_argument("--fmin", type=float, default=20.0)
    r.add_argument("--fmax", type=float, default=20000.0)
    r.add_argument("--tones", type=int, default=80, help="number of log-spaced tones (fewer after rounding to bins)")
    r.add_argument("--avg", type=int, default=4, help="captures averaged per point")
    r.add_argument("--step-settle", type=float, default=0.7, help="seconds after each change")
    r.add_argument("--keep", action="store_true", help="leave the parameter at the last value (default: restore it)")
    r.add_argument("--match", action="store_true",
                   help="leave level matching on (default: 'set match off' while measuring, if the firmware has it)")

    a = p.parse_args()
    set_paths(a.bench_dir)
    global PEDAL
    needs_remote = bool(a.set) or a.mode in ("param", "response")
    if not a.no_pedal:
        try:
            PEDAL = pedal_mod.Pedal()
        except pedal_mod.PedalError as e:
            if needs_remote:
                sys.exit(str(e))
        except OSError as e:
            if needs_remote:
                sys.exit(f"pedal port: {e}")
    if needs_remote:
        if PEDAL is None:
            sys.exit("this needs the pedal's remote-control port; drop --no-pedal")
        try:
            PEDAL.require_remote()
        except pedal_mod.PedalError as e:
            sys.exit(str(e))
    if a.set:
        for reply in PEDAL.apply(a.set):
            print("pedal: " + reply)
    RANGE_HALF[0] = a.range / 2
    dev = AD2(vrange=a.range)
    try:
        {"capture": cmd_capture, "watch": cmd_watch, "sweep": cmd_sweep, "param": cmd_param,
         "response": cmd_response}[a.mode](dev, a)
    finally:
        dev.close()


if __name__ == "__main__":
    main()
