#!/usr/bin/env python3
"""Live Linux /proc & /sys telemetry probes and async Fastfetch JSON cache."""

from collections import deque
import json
import os
import subprocess
import threading
import time

FASTFETCH_MODULES = (
    "title:os:host:kernel:uptime:packages:shell:display:de:wm:"
    "theme:icons:font:terminal:terminalfont:cpu:cpuusage:gpu:"
    "memory:swap:disk:battery:localip"
)

_SPARK_UNI = "▁▂▃▄▅▆▇█"
_SPARK_ASC = "._-=+*#@"


def sparkline(values: list[float], width: int, ascii_mode: bool = False, max_val: float = 100.0) -> str:
    """Render a bounded sparkline string of exact character length `width`."""
    if width <= 0:
        return ""
    glyphs = _SPARK_ASC if ascii_mode else _SPARK_UNI
    empty_ch = "." if ascii_mode else "▁"
    if not values:
        return empty_ch * width
    tail = list(values[-width:])
    pad_n = max(0, width - len(tail))
    hi = max(1.0, float(max_val))
    out = [empty_ch] * pad_n
    n_g = len(glyphs) - 1
    for v in tail:
        ratio = max(0.0, min(1.0, float(v) / hi))
        out.append(glyphs[int(round(ratio * n_g))])
    return "".join(out)


class TelemetryStore:
    """Non-blocking telemetry aggregator combining /proc probes and Fastfetch JSON."""

    def __init__(self, real_fastfetch_bin: str = "fastfetch", refresh_interval: float = 15.0):
        self.real_fastfetch_bin = real_fastfetch_bin
        self.refresh_interval = max(3.0, float(refresh_interval))
        self._lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._refresh_evt = threading.Event()
        self._thread: threading.Thread | None = None

        self._ff_data: dict = {}
        self._ff_updated_at: float = 0.0
        self._ff_loading: bool = False

        self._prev_cpu: tuple[int, int] | None = None
        self._prev_net: tuple[float, int, int] | None = None
        self._prev_disk: tuple[float, int] | None = None

        self._cpu_hist: deque[float] = deque(maxlen=24)
        self._mem_hist: deque[float] = deque(maxlen=24)
        self._net_rx_hist: deque[float] = deque(maxlen=24)
        self._net_tx_hist: deque[float] = deque(maxlen=24)
        self._disk_hist: deque[float] = deque(maxlen=24)
        self._live: dict = {}

    def start(self, real_fastfetch_bin: str | None = None, refresh_interval: float | None = None) -> None:
        if real_fastfetch_bin:
            self.real_fastfetch_bin = real_fastfetch_bin
        if refresh_interval is not None:
            self.refresh_interval = max(3.0, float(refresh_interval))
        self.sample_live()
        if self._thread and self._thread.is_alive():
            return
        self._stop_evt.clear()
        self._refresh_evt.set()
        self._thread = threading.Thread(target=self._worker_loop, name="kff-telemetry", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        self._refresh_evt.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.3)

    def trigger_refresh(self) -> None:
        self.sample_live()
        self._refresh_evt.set()

    def _fetch_fastfetch_json(self) -> dict:
        if not self.real_fastfetch_bin:
            return {}
        try:
            proc = subprocess.run(
                [self.real_fastfetch_bin, "-s", FASTFETCH_MODULES, "--format", "json"],
                capture_output=True,
                text=True,
                timeout=4.0,
                check=False,
            )
            if proc.returncode != 0 or not proc.stdout.strip():
                return {}
            raw = json.loads(proc.stdout)
            if not isinstance(raw, list):
                return {}
            data = {}
            for entry in raw:
                if isinstance(entry, dict) and entry.get("type") and "result" in entry:
                    data[entry["type"]] = entry["result"]
            return data
        except Exception:
            return {}

    def _worker_loop(self) -> None:
        next_due = 0.0
        while not self._stop_evt.is_set():
            now = time.monotonic()
            if self._refresh_evt.is_set() or now >= next_due:
                self._refresh_evt.clear()
                with self._lock:
                    self._ff_loading = True
                fetched = self._fetch_fastfetch_json()
                with self._lock:
                    if fetched:
                        self._ff_data = fetched
                        self._ff_updated_at = time.time()
                    self._ff_loading = False
                next_due = time.monotonic() + self.refresh_interval
            self._refresh_evt.wait(timeout=0.5)

    def _read_cpu_pct(self) -> float:
        try:
            with open("/proc/stat", "r", encoding="utf-8") as fh:
                line = fh.readline()
            parts = line.split()
            if len(parts) < 5 or parts[0] != "cpu":
                return 0.0
            vals = [int(x) for x in parts[1:9]]
            idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
            total = sum(vals)
            if self._prev_cpu is None:
                self._prev_cpu = (total, idle)
                return 0.0
            prev_total, prev_idle = self._prev_cpu
            self._prev_cpu = (total, idle)
            dt = total - prev_total
            di = idle - prev_idle
            if dt <= 0:
                return 0.0
            return max(0.0, min(100.0, (dt - di) / dt * 100.0))
        except (OSError, ValueError):
            return 0.0

    def _read_mem(self) -> tuple[int, int, float, int, int, float]:
        info: dict[str, int] = {}
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as fh:
                for line in fh:
                    k, _, rest = line.partition(":")
                    toks = rest.strip().split()
                    if toks:
                        info[k] = int(toks[0]) * 1024
        except (OSError, ValueError):
            pass
        mem_tot = info.get("MemTotal", 0)
        mem_avail = info.get("MemAvailable", info.get("MemFree", 0))
        mem_used = max(0, mem_tot - mem_avail) if mem_tot > 0 else 0
        mem_pct = (mem_used / mem_tot * 100.0) if mem_tot > 0 else 0.0

        swap_tot = info.get("SwapTotal", 0)
        swap_free = info.get("SwapFree", 0)
        swap_used = max(0, swap_tot - swap_free) if swap_tot > 0 else 0
        swap_pct = (swap_used / swap_tot * 100.0) if swap_tot > 0 else 0.0
        return mem_used, mem_tot, mem_pct, swap_used, swap_tot, swap_pct

    def _read_loadavg(self) -> str:
        try:
            with open("/proc/loadavg", "r", encoding="utf-8") as fh:
                toks = fh.read().split()
            if len(toks) >= 3:
                return f"{toks[0]} {toks[1]} {toks[2]}"
        except OSError:
            pass
        return "0.00 0.00 0.00"

    def _read_uptime_sec(self) -> int:
        try:
            with open("/proc/uptime", "r", encoding="utf-8") as fh:
                return int(float(fh.read().split()[0]))
        except (OSError, ValueError, IndexError):
            return 0

    def _read_net_rates(self) -> tuple[float, float, str]:
        rx_total = 0
        tx_total = 0
        active_if = ""
        try:
            with open("/proc/net/dev", "r", encoding="utf-8") as fh:
                for line in fh.readlines()[2:]:
                    iface, _, rest = line.partition(":")
                    name = iface.strip()
                    if not name or name == "lo":
                        continue
                    cols = rest.split()
                    if len(cols) >= 9:
                        rx_b = int(cols[0])
                        tx_b = int(cols[8])
                        rx_total += rx_b
                        tx_total += tx_b
                        if not active_if and (rx_b > 0 or tx_b > 0):
                            active_if = name
        except (OSError, ValueError):
            pass

        now = time.monotonic()
        rx_kbps = 0.0
        tx_kbps = 0.0
        if self._prev_net is not None:
            pt, prx, ptx = self._prev_net
            dt = max(0.05, now - pt)
            rx_kbps = max(0.0, (rx_total - prx) / 1024.0 / dt)
            tx_kbps = max(0.0, (tx_total - ptx) / 1024.0 / dt)
        self._prev_net = (now, rx_total, tx_total)
        return rx_kbps, tx_kbps, active_if

    def _read_disk_io_kbps(self) -> float:
        sectors = 0
        try:
            with open("/proc/diskstats", "r", encoding="utf-8") as fh:
                for line in fh:
                    cols = line.split()
                    if len(cols) >= 10:
                        dev = cols[2]
                        if dev.startswith(("loop", "ram", "zram")):
                            continue
                        sectors += int(cols[5]) + int(cols[9])
        except (OSError, ValueError):
            pass
        now = time.monotonic()
        kbps = 0.0
        if self._prev_disk is not None:
            pt, psec = self._prev_disk
            dt = max(0.05, now - pt)
            kbps = max(0.0, ((sectors - psec) * 512.0) / 1024.0 / dt)
        self._prev_disk = (now, sectors)
        return kbps

    def _read_power(self) -> tuple[float | None, str]:
        base = "/sys/class/power_supply"
        if not os.path.isdir(base):
            return None, ""
        try:
            for entry in sorted(os.listdir(base)):
                if not entry.startswith("BAT"):
                    continue
                cap_p = os.path.join(base, entry, "capacity")
                st_p = os.path.join(base, entry, "status")
                if os.path.isfile(cap_p):
                    with open(cap_p, "r", encoding="utf-8") as fh:
                        cap = float(fh.read().strip())
                    st = ""
                    if os.path.isfile(st_p):
                        with open(st_p, "r", encoding="utf-8") as fh:
                            st = fh.read().strip()
                    return max(0.0, min(100.0, cap)), st
        except (OSError, ValueError):
            pass
        return None, ""

    def sample_live(self) -> dict:
        cpu_pct = self._read_cpu_pct()
        mem_used, mem_tot, mem_pct, swap_used, swap_tot, swap_pct = self._read_mem()
        loadavg = self._read_loadavg()
        uptime_sec = self._read_uptime_sec()
        rx_kbps, tx_kbps, active_if = self._read_net_rates()
        disk_kbps = self._read_disk_io_kbps()
        bat_cap, bat_st = self._read_power()

        self._cpu_hist.append(cpu_pct)
        self._mem_hist.append(mem_pct)
        self._net_rx_hist.append(rx_kbps)
        self._net_tx_hist.append(tx_kbps)
        self._disk_hist.append(disk_kbps)

        live = {
            "cpu_pct": cpu_pct,
            "mem_used": mem_used,
            "mem_tot": mem_tot,
            "mem_pct": mem_pct,
            "swap_used": swap_used,
            "swap_tot": swap_tot,
            "swap_pct": swap_pct,
            "loadavg": loadavg,
            "uptime_sec": uptime_sec,
            "net_rx_kbps": rx_kbps,
            "net_tx_kbps": tx_kbps,
            "net_iface": active_if,
            "disk_kbps": disk_kbps,
            "bat_cap": bat_cap,
            "bat_status": bat_st,
            "cpu_hist": list(self._cpu_hist),
            "mem_hist": list(self._mem_hist),
            "net_rx_hist": list(self._net_rx_hist),
            "net_tx_hist": list(self._net_tx_hist),
            "disk_hist": list(self._disk_hist),
            "sampled_at": time.time(),
        }
        with self._lock:
            self._live = live
        return dict(live)

    def snapshot(self) -> tuple[dict, dict]:
        with self._lock:
            ff_copy = dict(self._ff_data)
            live_copy = dict(self._live)
            live_copy["ff_updated_at"] = self._ff_updated_at
            live_copy["ff_loading"] = self._ff_loading
        return ff_copy, live_copy
