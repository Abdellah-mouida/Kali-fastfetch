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


def format_rate(bps: float) -> str:
    """Format byte-per-second throughput using B/s, KB/s, or MB/s."""
    bps = max(0.0, float(bps))
    if bps < 1024.0:
        return f"{int(round(bps))} B/s"
    kbps = bps / 1024.0
    if kbps < 1024.0:
        return f"{kbps:.1f} KB/s"
    mbps = kbps / 1024.0
    if mbps < 100.0:
        return f"{mbps:.2f} MB/s"
    return f"{mbps:.1f} MB/s"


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
    """Non-blocking telemetry aggregator combining /proc & /sys probes and Fastfetch JSON."""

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
        self._prev_net: tuple[str, float, int, int] | None = None
        self._prev_disk: tuple[float, int] | None = None

        self._cpu_hist: deque[float] = deque(maxlen=24)
        self._mem_hist: deque[float] = deque(maxlen=24)
        self._swap_hist: deque[float] = deque(maxlen=24)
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

    @staticmethod
    def _detect_default_iface() -> str:
        try:
            with open("/proc/net/route", "r", encoding="utf-8") as fh:
                for line in fh.readlines()[1:]:
                    cols = line.split()
                    if len(cols) >= 4 and cols[1] == "00000000":
                        return cols[0]
        except OSError:
            pass
        return ""

    @staticmethod
    def _iface_operstate(ifname: str) -> str:
        if not ifname:
            return "down"
        p = f"/sys/class/net/{ifname}/operstate"
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    return fh.read().strip().lower()
            except OSError:
                pass
        return "unknown"

    def _read_net_rates(self) -> tuple[float, float, str, bool, str]:
        """Return (rx_bps, tx_bps, active_iface, is_connected, link_desc)."""
        default_if = self._detect_default_iface()
        per_iface: dict[str, tuple[int, int]] = {}
        try:
            with open("/proc/net/dev", "r", encoding="utf-8") as fh:
                for line in fh.readlines()[2:]:
                    iface, _, rest = line.partition(":")
                    name = iface.strip()
                    if not name or name == "lo":
                        continue
                    cols = rest.split()
                    if len(cols) >= 9:
                        per_iface[name] = (int(cols[0]), int(cols[8]))
        except (OSError, ValueError):
            pass

        chosen = ""
        if default_if and default_if in per_iface and self._iface_operstate(default_if) == "up":
            chosen = default_if
        else:
            for name in per_iface:
                if self._iface_operstate(name) == "up":
                    chosen = name
                    break
            if not chosen and default_if in per_iface:
                chosen = default_if

        connected = bool(chosen and self._iface_operstate(chosen) == "up")
        rx_b, tx_b = per_iface.get(chosen, (0, 0)) if chosen else (0, 0)

        now = time.monotonic()
        rx_bps = 0.0
        tx_bps = 0.0
        if connected and self._prev_net is not None and self._prev_net[0] == chosen:
            _, pt, prx, ptx = self._prev_net
            dt = max(0.05, now - pt)
            if rx_b >= prx and tx_b >= ptx:
                rx_bps = (rx_b - prx) / dt
                tx_bps = (tx_b - ptx) / dt
        self._prev_net = (chosen, now, rx_b, tx_b) if connected else None

        link_desc = "DISCONNECTED"
        if connected:
            if os.path.isdir(f"/sys/class/net/{chosen}/wireless"):
                link_desc = "WIFI UP"
                try:
                    with open("/proc/net/wireless", "r", encoding="utf-8") as fh:
                        for ln in fh.readlines()[2:]:
                            cols = ln.split()
                            if cols and cols[0].rstrip(":") == chosen:
                                link_val = float(cols[2].rstrip("."))
                                sig_dbm = int(float(cols[3].rstrip(".")))
                                pct = max(0, min(100, int(round(link_val / 70.0 * 100.0))))
                                link_desc = f"WIFI {pct}% ({sig_dbm} dBm)"
                                break
                except (OSError, ValueError, IndexError):
                    pass
            else:
                link_desc = "LINK UP"
        return rx_bps, tx_bps, chosen, connected, link_desc

    @staticmethod
    def _read_root_storage() -> tuple[int, int, int, float]:
        """Return (used_bytes, avail_bytes, total_bytes, pct) for `/` without spawning subprocesses."""
        try:
            st = os.statvfs("/")
            tot = st.f_blocks * st.f_frsize
            avail = st.f_bavail * st.f_frsize
            free_root = st.f_bfree * st.f_frsize
            used = max(0, tot - free_root)
            pct = (used / tot * 100.0) if tot > 0 else 0.0
            return used, avail, tot, pct
        except OSError:
            return 0, 0, 0, 0.0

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

    @staticmethod
    def _read_gpu_metrics() -> dict:
        """Read genuine GPU utilization/VRAM/temperature/clock from Linux sysfs DRM & hwmon when exposed."""
        res = {
            "gpu_util_pct": None,
            "gpu_vram_used": None,
            "gpu_vram_tot": None,
            "gpu_temp_c": None,
            "gpu_freq_mhz": None,
            "gpu_max_mhz": None,
        }
        drm_root = "/sys/class/drm"
        if os.path.isdir(drm_root):
            try:
                cards = sorted(
                    c for c in os.listdir(drm_root)
                    if c.startswith("card") and "-" not in c
                )
            except OSError:
                cards = []
            for card in cards:
                cdir = os.path.join(drm_root, card)
                dev_dir = os.path.join(cdir, "device")
                # AMD/other DRM utilization & VRAM sysfs
                for p in (os.path.join(dev_dir, "gpu_busy_percent"), os.path.join(cdir, "gpu_busy_percent")):
                    if res["gpu_util_pct"] is None and os.path.isfile(p):
                        try:
                            with open(p, "r", encoding="utf-8") as fh:
                                res["gpu_util_pct"] = max(0.0, min(100.0, float(fh.read().strip())))
                        except (OSError, ValueError):
                            pass
                vram_u = os.path.join(dev_dir, "mem_info_vram_used")
                vram_t = os.path.join(dev_dir, "mem_info_vram_total")
                if res["gpu_vram_tot"] is None and os.path.isfile(vram_u) and os.path.isfile(vram_t):
                    try:
                        with open(vram_u, "r", encoding="utf-8") as fu, open(vram_t, "r", encoding="utf-8") as ft:
                            res["gpu_vram_used"] = int(fu.read().strip())
                            res["gpu_vram_tot"] = int(ft.read().strip())
                    except (OSError, ValueError):
                        pass
                # Intel i915 frequency counters (genuinely exposed on Intel GPUs)
                act_p = os.path.join(cdir, "gt_act_freq_mhz")
                max_p = os.path.join(cdir, "gt_max_freq_mhz")
                if res["gpu_freq_mhz"] is None and os.path.isfile(act_p):
                    try:
                        with open(act_p, "r", encoding="utf-8") as fh:
                            res["gpu_freq_mhz"] = int(fh.read().strip())
                        if os.path.isfile(max_p):
                            with open(max_p, "r", encoding="utf-8") as fm:
                                res["gpu_max_mhz"] = int(fm.read().strip())
                    except (OSError, ValueError):
                        pass
                # GPU hwmon temp if linked under DRM device
                hw_dir = os.path.join(dev_dir, "hwmon")
                if res["gpu_temp_c"] is None and os.path.isdir(hw_dir):
                    try:
                        for hm in sorted(os.listdir(hw_dir)):
                            tp = os.path.join(hw_dir, hm, "temp1_input")
                            if os.path.isfile(tp):
                                with open(tp, "r", encoding="utf-8") as fh:
                                    res["gpu_temp_c"] = float(fh.read().strip()) / 1000.0
                                break
                    except (OSError, ValueError):
                        pass
        return res

    @staticmethod
    def _read_thermal_c() -> float | None:
        """Read genuine CPU/package temperature from Linux thermal_zone or hwmon sysfs."""
        tz_root = "/sys/class/thermal"
        best: float | None = None
        if os.path.isdir(tz_root):
            try:
                zones = sorted(z for z in os.listdir(tz_root) if z.startswith("thermal_zone"))
            except OSError:
                zones = []
            preferred: list[float] = []
            fallback: list[float] = []
            for z in zones:
                zdir = os.path.join(tz_root, z)
                tp = os.path.join(zdir, "temp")
                ty = os.path.join(zdir, "type")
                if not os.path.isfile(tp):
                    continue
                try:
                    with open(tp, "r", encoding="utf-8") as fh:
                        val = float(fh.read().strip()) / 1000.0
                    if not (5.0 <= val <= 125.0):
                        continue
                    ztype = ""
                    if os.path.isfile(ty):
                        with open(ty, "r", encoding="utf-8") as fh:
                            ztype = fh.read().strip().lower()
                    if any(k in ztype for k in ("x86_pkg", "k10temp", "tctl", "cpu", "core", "acpitz")):
                        preferred.append(val)
                    else:
                        fallback.append(val)
                except (OSError, ValueError):
                    pass
            if preferred:
                best = preferred[0]
            elif fallback:
                best = fallback[0]
        if best is not None:
            return best
        hw_root = "/sys/class/hwmon"
        if os.path.isdir(hw_root):
            try:
                for hm in sorted(os.listdir(hw_root)):
                    hdir = os.path.join(hw_root, hm)
                    np = os.path.join(hdir, "name")
                    tp = os.path.join(hdir, "temp1_input")
                    if not os.path.isfile(tp):
                        continue
                    name = ""
                    if os.path.isfile(np):
                        with open(np, "r", encoding="utf-8") as fh:
                            name = fh.read().strip().lower()
                    if any(k in name for k in ("coretemp", "k10temp", "zenpower", "cpu")):
                        with open(tp, "r", encoding="utf-8") as fh:
                            val = float(fh.read().strip()) / 1000.0
                        if 5.0 <= val <= 125.0:
                            return val
            except (OSError, ValueError):
                pass
        return None

    @staticmethod
    def _read_power() -> tuple[float | None, str]:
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
        rx_bps, tx_bps, active_if, net_connected, net_link_desc = self._read_net_rates()
        disk_used, disk_avail, disk_tot, disk_pct = self._read_root_storage()
        disk_kbps = self._read_disk_io_kbps()
        gpu_metrics = self._read_gpu_metrics()
        temp_c = self._read_thermal_c()
        bat_cap, bat_st = self._read_power()

        self._cpu_hist.append(cpu_pct)
        self._mem_hist.append(mem_pct)
        self._swap_hist.append(swap_pct)
        self._net_rx_hist.append(rx_bps / 1024.0)
        self._net_tx_hist.append(tx_bps / 1024.0)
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
            "net_rx_bps": rx_bps,
            "net_tx_bps": tx_bps,
            "net_rx_kbps": rx_bps / 1024.0,
            "net_tx_kbps": tx_bps / 1024.0,
            "net_iface": active_if,
            "net_connected": net_connected,
            "net_link_desc": net_link_desc,
            "disk_used": disk_used,
            "disk_avail": disk_avail,
            "disk_tot": disk_tot,
            "disk_pct": disk_pct,
            "disk_kbps": disk_kbps,
            "temp_c": temp_c,
            "bat_cap": bat_cap,
            "bat_status": bat_st,
            "cpu_hist": list(self._cpu_hist),
            "mem_hist": list(self._mem_hist),
            "swap_hist": list(self._swap_hist),
            "net_rx_hist": list(self._net_rx_hist),
            "net_tx_hist": list(self._net_tx_hist),
            "disk_hist": list(self._disk_hist),
            "sampled_at": time.time(),
        }
        live.update(gpu_metrics)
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
