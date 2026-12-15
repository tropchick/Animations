"""Local contact sheets and shot diagnostics. Python 3, pip install opencv-python numpy."""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video")
    p.add_argument("out", type=Path)
    p.add_argument("--step", type=float, default=1.0, help="seconds between thumbnails")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float)
    p.add_argument("--width", type=int, default=180)
    p.add_argument("--columns", type=int, default=6)
    p.add_argument(
        "--stills", type=float, nargs="*", default=[], help="seconds for original size stills"
    )
    args = p.parse_args()
    v = cv.VideoCapture(args.video)
    fps = v.get(cv.CAP_PROP_FPS)
    if not v.isOpened() or fps <= 0:
        p.error("Cannot open video or read fps")
    if args.step <= 0 or args.width < 96 or args.columns < 1 or args.start < 0:
        p.error("Check step / dimensions / start")
    a = int(round(args.start * fps))
    end = int(round(fps * args.end)) if args.end is not None else int(v.get(cv.CAP_PROP_FRAME_COUNT))
    if end <= a:
        p.error("Empty interval")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if a:
        v.set(cv.CAP_PROP_POS_FRAMES, a)
    w = args.width
    h = round(w * v.get(4) / v.get(3))
    cols = args.columns
    size = (192, round(192 * h / w))
    sheets = []
    stats = []
    prev = None
    stills = {round(j * fps) for j in args.stills}
    sheet = np.zeros(((h + 23) * 4, w * cols, 3), np.uint8)

    def flush():
        cv.imwrite(str(out / f"grid-{(len(sheets) - 1) // (cols * 4):02d}.jpg"), sheet, [1, 95])
        sheet[:] = 0

    for i in range(a, end):
        ok, img = v.read()
        if not ok:
            break
        if i in stills:
            cv.imwrite(str(out / f"{i:05d}.png"), img)
        if (i - a) % max(1, round(args.step * fps)) == 0:
            j = len(sheets) % (cols * 4)
            if len(sheets) > 0 and j == 0:
                flush()
            x = j % cols * w
            y = j // cols * (h + 23)
            sheet[y : y + h, x : x + w] = cv.resize(img, (w, h), interpolation=cv.INTER_AREA)
            cv.putText(
                sheet,
                f"{i / fps:.2f}  #{i}",
                (x + 3, y + h + 16),
                0,
                0.41,
                (240, 240, 240),
                1,
                cv.LINE_AA,
            )
            sheets.append(i)
        im = cv.resize(img, size, interpolation=cv.INTER_AREA)
        gray = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
        hsv = cv.cvtColor(im, cv.COLOR_BGR2HSV)
        delta = np.mean(cv.absdiff(im, prev)) if prev is not None else 0
        prev = im
        stats.append(
            [
                i,
                i / fps,
                delta,
                *np.percentile(gray, [5, 50, 95]),
                np.mean(gray < 65) * 100,
                np.mean(gray > 220) * 100,
                np.median(hsv[:, :, 1]) * 100 / 255,
            ]
        )
    if not stats:
        p.error("No decodable frames")
    # use the last populated page index, also when the final page is full
    flush()
    v.release()
    t = np.array(stats)
    np.savetxt(
        out / "frames.csv",
        t,
        fmt="%.3f",
        delimiter=",",
        header="frame,seconds,delta,p05,p50,p95,pct_dark,pct_light,sat_median",
        comments="",
    )
    spikes = [
        j
        for j in range(1, len(t))
        if t[j, 2] >= 19
        and t[j, 2] > max(9, np.median(t[max(0, j - 5) : j + 6, 2])) * 2.0
        and t[j, 2] == max(t[max(0, j - 2) : j + 3, 2])
    ]
    data = dict(
        fps=fps,
        frames=len(t),
        resolution=[img.shape[1], img.shape[0]],
        frame_medians=np.round(np.median(t[:, 2:], axis=0), 2).tolist(),
        inspect_seconds=np.round(t[spikes, 1], 3).tolist(),
    )
    (out / "summary.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(data)


if __name__ == "__main__":
    main()
