#!/home/aya/miniconda3/envs/tf211-env/bin/python
"""
Resource-utilization bars for several handmade design folders (and HLS4ML), read straight from
each folder's Vivado reports, so no simulation or sweep_results row is needed.
For every folder it uses the smallest clock period whose timing was met.

    python plot_util_compare.py OUT.png  LABEL=FOLDER  [LABEL=FOLDER ...]  [--hls FOLDER_WITH_sweep_results.csv] [--tag 8_2]

Example:
    python plot_util_compare.py util_dsp.png \
        "Handmade (conv1)=$R/Gaussian-Handmade-pipelined-conv1" \
        "Handmade (conv1 + DSP)=$R/Gaussian-Handmade-pipelined-conv1_dsp" \
        --hls $R/Gaussian-Handmade-pipelined-conv1
"""
import argparse
import csv
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import synth_reports
from synth_reports import DEVICE_BRAM_TILES, DEVICE_DSPS, DEVICE_FFS, DEVICE_LUTS

plt.rcParams.update({"font.size": 14})
COLORS = ["darkorange", "seagreen", "mediumpurple", "firebrick"]
HLS_COLOR = "steelblue"


def best_report(folder, tag):
    """(period, slack, util) for the smallest period that met timing."""
    best = None
    for util_file in Path(folder, "reports").glob(f"{tag}_*ns_util.rpt"):
        period = float(re.search(rf"{tag}_(.+)ns_util\.rpt", util_file.name).group(1))
        timing_file = util_file.with_name(util_file.name.replace("_util.rpt", "_timing.rpt"))
        if not timing_file.exists():
            continue
        slack, _ = synth_reports.read_timing(timing_file)
        if slack >= 0 and (best is None or period < best[0]):
            best = (period, slack, synth_reports.read_util(util_file, "rheedGaussianWrapper"))
    if best is None:
        raise SystemExit(f"ERROR: no timing-met report for {tag} in {folder}/reports")
    return best


def percents(util):
    return [100 * util["total_luts"] / DEVICE_LUTS, 100 * util["ffs"] / DEVICE_FFS,
            100 * synth_reports.bram_tiles(util) / DEVICE_BRAM_TILES, 100 * util["dsp48"] / DEVICE_DSPS]


def hls_percents(folder, tag):
    bits, int_bits = (int(p) for p in tag.split("_"))
    with open(Path(folder, "results", "sweep_results.csv")) as file:
        for row in csv.DictReader(file):
            if int(row["bits"]) == bits and int(row["int_bits"]) == int_bits:
                return [100 * float(row["hls_luts"]) / DEVICE_LUTS, 100 * float(row["hls_ffs"]) / DEVICE_FFS,
                        100 * float(row["hls_bram_tiles"]) / DEVICE_BRAM_TILES,
                        100 * float(row["hls_dsps"]) / DEVICE_DSPS]
    raise SystemExit(f"ERROR: {tag} not in {folder}/results/sweep_results.csv")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("designs", nargs="+", help="LABEL=FOLDER")
    parser.add_argument("--hls", help="folder whose results/sweep_results.csv has the HLS4ML row")
    parser.add_argument("--tag", default="8_2")
    args = parser.parse_args()

    series = []   # (label, color, percents)
    if args.hls:
        series.append(("HLS4ML", HLS_COLOR, hls_percents(args.hls, args.tag)))
    for index, item in enumerate(args.designs):
        label, folder = item.split("=", 1)
        period, slack, util = best_report(folder, args.tag)
        print(f"{label}: {period:g} ns (slack {slack:+.3f})  LUTs {util['total_luts']}  FFs {util['ffs']}  "
              f"BRAM {synth_reports.bram_tiles(util)}  DSPs {util['dsp48']}")
        series.append((f"{label}, {period:g} ns", COLORS[index % len(COLORS)], percents(util)))

    names = ["LUTs", "FFs", "BRAM", "DSPs"]
    width = 0.8 / len(series)
    figure, axis = plt.subplots(figsize=(11, 6))
    for index, (label, color, values) in enumerate(series):
        offset = (index - (len(series) - 1) / 2) * width
        bars = axis.bar([p + offset for p in range(len(names))], values, width, label=label, color=color)
        axis.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=11)
    axis.set_xticks(range(len(names)))
    axis.set_xticklabels(names)
    axis.set_ylabel("Usage (%)")
    axis.set_ylim(0, max(max(v) for _, _, v in series) * 1.2 + 0.1)
    axis.set_title("Resource Utilization")
    axis.legend()
    figure.savefig(args.out, dpi=150, bbox_inches="tight")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()