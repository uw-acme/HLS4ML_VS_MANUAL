#!/home/aya/miniconda3/envs/tf211-env/bin/python
"""
One summary CSV for ONE setup, from its row in results/sweep_results.csv.
Writes results/<tag>/summary.csv  (one row per design: Handmade, HLS4ML).

    python export_summary.py          # 8_2
    python export_summary.py 10_3
"""
import csv
import sys

from common import BASE
from synth_reports import DEVICE_BRAM_TILES, DEVICE_DSPS, DEVICE_FFS, DEVICE_LUTS

RESULTS_CSV = BASE / "results" / "sweep_results.csv"

COLUMNS = [
    "design", "bits", "int_bits",
    "clock_period_ns", "slack_ns",
    "latency_cycles", "latency_ns", "latency_us",
    "ii_cycles", "ii_ns", "ii_us",
    "luts", "luts_pct", "ffs", "ffs_pct", "bram_tiles", "bram_pct", "dsps", "dsps_pct",
    "accuracy_vs_keras_pct", "mean_abs_error_vs_keras", "error_ulp",
]


def number(row, key):
    return float(row[key])


def build_rows(row):
    out = []
    for name, prefix in (("Handmade", "handmade"), ("HLS4ML", "hls")):
        period = number(row, f"{prefix}_period_ns")
        latency_cycles = number(row, f"{prefix}_cycles")
        ii_cycles = number(row, f"{prefix}_interval_cycles")
        if prefix == "handmade":
            keras = "rtl_vs_keras"
        else:
            keras = "hls_vs_keras"
        out.append({
            "design": name, "bits": int(number(row, "bits")), "int_bits": int(number(row, "int_bits")),
            "clock_period_ns": period, "slack_ns": number(row, f"{prefix}_slack_ns"),
            "latency_cycles": int(latency_cycles), "latency_ns": round(latency_cycles * period, 1),
            "latency_us": round(latency_cycles * period / 1000, 2),
            "ii_cycles": int(ii_cycles), "ii_ns": round(ii_cycles * period, 1),
            "ii_us": round(ii_cycles * period / 1000, 2),
            "luts": int(number(row, f"{prefix}_luts")),
            "luts_pct": round(100 * number(row, f"{prefix}_luts") / DEVICE_LUTS, 2),
            "ffs": int(number(row, f"{prefix}_ffs")),
            "ffs_pct": round(100 * number(row, f"{prefix}_ffs") / DEVICE_FFS, 2),
            "bram_tiles": number(row, f"{prefix}_bram_tiles"),
            "bram_pct": round(100 * number(row, f"{prefix}_bram_tiles") / DEVICE_BRAM_TILES, 2),
            "dsps": int(number(row, f"{prefix}_dsps")),
            "dsps_pct": round(100 * number(row, f"{prefix}_dsps") / DEVICE_DSPS, 2),
            "accuracy_vs_keras_pct": round(number(row, f"{keras}_pct"), 2),
            "mean_abs_error_vs_keras": number(row, f"{keras}_error"),
            "error_ulp": number(row, f"{keras}_error_ulp"),
        })
    return out


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "8_2"
    bits, int_bits = (int(part) for part in tag.split("_"))
    with open(RESULTS_CSV) as file:
        rows = list(csv.DictReader(file))
    match = [r for r in rows if int(r["bits"]) == bits and int(r["int_bits"]) == int_bits]
    if not match:
        raise SystemExit(f"ERROR: setup {tag} is not in {RESULTS_CSV.name}")
    row = match[-1]
    if not row.get("handmade_interval_cycles") or not row.get("rtl_vs_keras_pct"):
        raise SystemExit(f"ERROR: setup {tag} has an old-format row. Run sweep.py --setup {bits},{int_bits} again.")
    out_path = BASE / "results" / tag / "summary.csv"
    with open(out_path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(build_rows(row))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()