#!/home/aya/miniconda3/envs/tf211-env/bin/python
"""
Handmade synthesis only (clock-period search + utilization). No simulation, no HLS, no CSV row.
RHEED_BASE must point at the design folder.

    python synth_only.py          # 8_2
    python synth_only.py 10_3
"""
import sys

import sweep
import synth_reports
from common import BASE


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "8_2"
    bits, int_bits = (int(part) for part in tag.split("_"))
    settings = sweep.settings_for(bits, int_bits)
    log_dir = BASE / "results" / tag / "sweep_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    period, slack, util = sweep.handmade_synthesis(settings, log_dir)

    print(f"\n{BASE.name}  {tag}")
    print(f"  period {period:g} ns   slack {slack:+.3f} ns")
    print(f"  LUTs {util['total_luts']}  ({100 * util['total_luts'] / synth_reports.DEVICE_LUTS:.2f} %)")
    print(f"  FFs  {util['ffs']}  ({100 * util['ffs'] / synth_reports.DEVICE_FFS:.2f} %)")
    print(f"  BRAM {synth_reports.bram_tiles(util)}")
    print(f"  DSPs {util['dsp48']}  ({100 * util['dsp48'] / synth_reports.DEVICE_DSPS:.2f} %)")


if __name__ == "__main__":
    main()
