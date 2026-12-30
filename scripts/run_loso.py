"""Leave-one-subject-out evaluation of Freeze-Index, TCN and Wavelet-TCN.

Usage (from the project root):
    python scripts/run_loso.py                       # all 8 FoG subjects, all models
    python scripts/run_loso.py --folds S02 S05       # quick run on two folds
    python scripts/run_loso.py --models wavetcn --epochs 30
    python scripts/run_loso.py --seeds 1 --no-calibrate --out results/loso_v2style   # previous protocol

S04 and S10 have no freezes, so they are always kept in training. For each test subject the
next two FoG subjects (cyclically) are held out as validation subjects for model selection.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from fogdetect.data import build_dataset, subjects_with_fog, summary  # noqa: E402
from fogdetect.train import freeze_index_fold, train_fold  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "loso_v4"))
    ap.add_argument("--models", nargs="+", default=["freeze_index", "tcn", "wavetcn"])
    ap.add_argument("--folds", nargs="*", default=None, help="test subjects (default: all with FoG)")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--patience", type=int, default=12)
    ap.add_argument("--min-epochs", type=int, default=15)
    ap.add_argument("--norm", choices=["segment", "calib", "global"], default="calib",
                    help="calib = first --calib-sec seconds of each recording (no look-ahead); segment = whole-recording "
                         "statistics (looks ahead, reproduces the old results); global = training-set stats only")
    ap.add_argument("--calib-sec", type=float, default=60.0)
    ap.add_argument("--n-val", type=int, default=2, help="number of validation subjects for early stopping")
    ap.add_argument("--cw-power", type=float, default=0.75, help="class-weight exponent (0 = none, 1 = inverse freq)")
    ap.add_argument("--win", type=float, default=4.0)
    ap.add_argument("--stride", type=float, default=0.5)
    ap.add_argument("--pre-fog", type=float, default=3.0)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--seeds", type=int, default=3, help="ensemble size per fold (v3 default 3)")
    ap.add_argument("--no-calibrate", action="store_true", help="use plain arg-max instead of the validation-tuned alarm rule")
    ap.add_argument("--fa-budget", type=float, default=8.0, help="max false alarms / 10 min walking on validation patients")
    args = ap.parse_args()

    segs, ws = build_dataset(args.data, args.win, args.stride, args.pre_fog, args.norm, args.calib_sec)
    print(summary(segs))
    fog_subj = subjects_with_fog(segs)
    folds = args.folds or fog_subj
    os.makedirs(args.out, exist_ok=True)

    for test in folds:
        i = fog_subj.index(test)
        val = [fog_subj[(i + k) % len(fog_subj)] for k in range(1, args.n_val + 1)]
        for m in args.models:
            path = os.path.join(args.out, f"{m}_{test}.json")
            if os.path.exists(path):
                print(f"skip {path} (exists)"); continue
            print(f"\n=== fold test={test} val={val} model={m} ===", flush=True)
            t0 = time.time()
            if m == "freeze_index":
                res = freeze_index_fold(ws, segs, [test], val)
                with open(path, "w") as f:
                    json.dump(res, f, indent=2)
            else:
                res = train_fold(ws, segs, [test], val, model_name=m, epochs=args.epochs,
                                 patience=args.patience, min_epochs=args.min_epochs,
                                 class_weight_power=args.cw_power, device=args.device, seed=args.seed,
                                 out_dir=args.out, norm_mode=args.norm, n_seeds=args.seeds,
                                 calibrate=not args.no_calibrate, fa_budget=args.fa_budget)
            w, e = res["window"], res["episode"]
            print(f"--> {m} {test}: macroF1 {w['macro_f1']:.3f} FoG sens {w['fog_sensitivity']:.3f} "
                  f"spec {w['fog_specificity']:.3f} | episodes detected {e['episode_detection_rate']:.2f} "
                  f"before onset {e['predicted_before_onset_rate']:.2f} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
