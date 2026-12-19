#!/usr/bin/env python3
"""3-minute 8-core CPU thermal & frequency throttling monitor for Xiaomi Pad 6S Pro (sheng)."""
import glob
import subprocess
import sys
import time


def mhz(cpu: int) -> str:
    p = f"/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_cur_freq"
    try:
        return f"{int(open(p).read().strip()) // 1000:4d}MHz"
    except Exception:
        return "   N/A "


def temps():
    cpu_max, bat = 0.0, None
    for z in glob.glob("/sys/class/thermal/thermal_zone*"):
        try:
            t = open(f"{z}/type").read().strip().lower()
            v = int(open(f"{z}/temp").read().strip()) / 1000.0
            if "cpu" in t and 0 < v < 150 and v > cpu_max:
                cpu_max = v
            if ("bat" in t or "skin" in t) and 0 < v < 100:
                bat = v if bat is None else max(bat, v)
        except Exception:
            pass
    return cpu_max, bat


def main() -> None:
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else 180
    print("Time  | Silver(cpu0) | Gold(cpu3)  | Prime(cpu7) | CPU Max  | Battery/Skin")
    print("-" * 74)
    proc = subprocess.Popen(
        ["sysbench", "cpu", "--threads=8", f"--time={duration}", "run"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        t0 = time.time()
        while proc.poll() is None:
            dt = int(time.time() - t0)
            cmax, btmp = temps()
            bstr = f"{btmp:5.1f}C" if btmp is not None else "   N/A "
            print(
                f"{dt:3d}s  |   {mhz(0)}    |   {mhz(3)}   |   {mhz(7)}   |  {cmax:5.1f}C  |   {bstr}",
                flush=True,
            )
            time.sleep(10)
    finally:
        if proc.poll() is None:
            proc.terminate()
    print("=== Thermal stress test completed ===")


if __name__ == "__main__":
    main()
