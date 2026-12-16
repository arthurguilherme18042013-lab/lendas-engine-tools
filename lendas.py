"""Lendas Engine Tools | compare frame-time captures locally."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import fmean


def read_frames(path, column="FrameTime"):
    """Read milliseconds, skipping repeated headers and trailing UE metadata."""
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        delimiter = ";" if first.count(";") > first.count(",") else ","
        stream.seek(0)
        rows = csv.reader(stream, delimiter=delimiter)
        header = [h.strip().casefold() for h in next(rows, [])]
        if column.casefold() not in header:
            raise ValueError(f"Missing column {column!r}. Try --column.")
        index = header.index(column.casefold())
        frames = []
        for row in rows:
            if not row or not any(cell.strip() for cell in row):
                continue
            if row[0].strip().casefold() in ("[metadata]", "[hasheaderrowatend]"):
                break
            if row[index:index+1] and row[index].strip().casefold() == column.casefold() and [
                cell.strip().casefold() for cell in row[:len(header)]
            ] == header:
                continue
            try:
                cell = row[index].strip()
                ms = float(cell.replace(",", ".") if delimiter == ";" else cell)
                if not math.isfinite(ms) or ms <= 0:
                    raise ValueError
            except (IndexError, ValueError) as exc:
                raise ValueError(f"Invalid frame time at line {rows.line_num}") from exc
            frames.append(ms)
        return frames


def report(frames, target=60, skip=0):
    if target <= 0 or skip < 0 or skip >= len(frames):
        raise ValueError("Need a positive FPS target and at least one frame after skip")
    sample = frames[skip:]
    ordered = sorted(sample)
    count = len(sample)
    budget = 1000 / target
    late = streak = longest = 0
    for ms in sample:
        if ms > budget:
            late += 1
            streak += 1
            longest = max(streak, longest)
        else:
            streak = 0
    metrics = {
        "frames": count,
        "mean_fps": 1000 / fmean(sample),
        "low_1pct_fps": 1000 / fmean(ordered[-math.ceil(count / 100):]),
        "p99_ms": ordered[math.ceil(0.99 * count) - 1],
        "over_budget_pct": 100 * late / count,
        "longest_over_budget_run": longest,
        "worst_frame": skip + sample.index(ordered[-1]) + 1,
        "worst_ms": ordered[-1],
    }
    return {k: round(v, 3) for k, v in metrics.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--compare", type=Path, help="second capture")
    parser.add_argument("--column", default="FrameTime", help="column in ms")
    parser.add_argument("--target", type=int, default=60)
    parser.add_argument("--skip", type=int, default=0, help="ignore warmup frames")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    output = {"target_fps": args.target, "skipped": args.skip}
    try:
        for key, path in [("baseline", args.capture), ("candidate", args.compare)]:
            if path:
                output[key] = report(read_frames(path, args.column), args.target, args.skip)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(output, indent=2))
        return
    print(f"Target {args.target} FPS | Budget {1000/args.target:.2f} ms")
    print(f"{'Metric':<26} {'Baseline':>12}", "   Candidate" if args.compare else "")
    for key, value in output["baseline"].items():
        second = f"{output['candidate'][key]:>12}" if args.compare else ""
        print(f"{key:<26} {value:>12} {second}")


if __name__ == "__main__":
    main()
