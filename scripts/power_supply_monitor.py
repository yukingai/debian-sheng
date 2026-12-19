#!/usr/bin/env python3
"""Read live battery/USB voltage, current, and charging wattage on Xiaomi Pad 6S Pro (sheng)."""
import glob
import os


def main() -> None:
    keys = [
        "type",
        "status",
        "online",
        "capacity",
        "voltage_now",
        "current_now",
        "power_now",
        "charge_type",
        "usb_type",
    ]
    for p in sorted(glob.glob("/sys/class/power_supply/*")):
        v = {}
        for k in keys:
            f = os.path.join(p, k)
            if os.path.exists(f):
                try:
                    v[k] = open(f).read().strip()
                except Exception:
                    pass
        if v:
            w = ""
            if "voltage_now" in v and "current_now" in v:
                vn = int(v["voltage_now"])
                cn = int(v["current_now"])
                w = f" => {vn/1e6:.2f}V * {cn/1e6:.2f}A = {abs(vn*cn)/1e12:.1f}W"
            print(os.path.basename(p), v, w)


if __name__ == "__main__":
    main()
