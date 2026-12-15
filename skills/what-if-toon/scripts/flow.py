"""Measure visible layer motion between consecutive frames, not a reconstruction of a camera."""

from argparse import ArgumentParser
from pathlib import Path

import cv2 as cv
import numpy as np


def measure(video, start, end, zone, out):
    cap = cv.VideoCapture(video)
    fps = cap.get(cv.CAP_PROP_FPS)
    if not cap.isOpened() or fps <= 0:
        raise ValueError("Cannot open video")
    x0, y0, x1, y1 = zone
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1 and 0 <= start < end):
        raise ValueError("Expected seconds and normalized rectangle x0 y0 x1 y1")
    start_i = round(start * fps)
    cap.set(cv.CAP_PROP_POS_FRAMES, start_i)
    w = 480
    h = round(w * cap.get(4) / cap.get(3))
    mask = np.zeros((h, w), np.uint8)
    mask[int(y0 * h) : int(y1 * h), int(x0 * w) : int(x1 * w)] = 255
    rows = []
    prev = None
    for frame in range(start_i, round(end * fps)):
        ok, src = cap.read()
        if not ok:
            break
        gray = cv.cvtColor(cv.resize(src, (w, h), interpolation=cv.INTER_AREA), cv.COLOR_BGR2GRAY)
        if prev is not None:
            row = [frame, frame / fps, 0, np.nan, np.nan, np.nan]
            pts = cv.goodFeaturesToTrack(
                prev, maxCorners=300, qualityLevel=0.015, minDistance=8, mask=mask
            )
            if pts is not None and len(pts) >= 6:
                forward, st, err = cv.calcOpticalFlowPyrLK(
                    prev, gray, pts, None, winSize=(19, 19), maxLevel=3
                )
                back, bst, _ = cv.calcOpticalFlowPyrLK(
                    gray, prev, forward, None, winSize=(19, 19), maxLevel=3
                )
                sel = (
                    (st != 0) & (bst != 0) & (err < 24) & (np.linalg.norm(back - pts, axis=2) < 0.9)
                ).ravel()
                flows = (forward - pts)[sel].reshape(-1, 2)
                if len(flows) >= 6:
                    med = np.median(flows, axis=0)
                    # dx,dy and median deviation in percent of image width.
                    row[2:] = [
                        len(flows),
                        *(100 * med / w),
                        100 * np.median(np.linalg.norm(flows - med, axis=1)) / w,
                    ]
            rows.append(row)
        prev = gray
    cap.release()
    data = np.array(rows)
    if len(data) == 0:
        raise ValueError("Need at least two decoded frames")
    if out:
        np.savetxt(
            out,
            data,
            fmt="%.5f",
            delimiter=",",
            header="frame,seconds,points,dx_pct_width,dy_pct_width,mad_pct_width",
            comments="",
        )
    ok = data[:, 2] > 0
    if not np.any(ok):
        raise ValueError("Insufficient trackable detail. Choose another anchor")
    med = data[ok, 3:5]
    print(
        "pairs",
        len(rows),
        "tracked",
        len(med),
        "sum of median flow (% width)",
        np.round(np.sum(med, axis=0), 1),
        "median speed (% width/frame)",
        round(float(np.median(np.linalg.norm(med, axis=1))), 3),
        "median dispersion",
        round(float(np.median(data[ok, 5])), 3),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("video")
    cli.add_argument("start", type=float)
    cli.add_argument("end", type=float)
    cli.add_argument("--zone", type=float, nargs=4, default=[0, 0, 1, 1])
    cli.add_argument("--out", type=Path)
    measure(**vars(cli.parse_args()))
