"""Download only the labelled Kaggle recordings we need, not the full 70 GB.

Safe to stop and restart. The files appear in data/kaggle/train
only when everything has arrived, so run_external.py can never pick up half a dataset.
"""
import csv
import os
import shutil
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kagglehub  # noqa: E402
from kagglehub.exceptions import KaggleApiHTTPError  # noqa: E402

COMP = "tlvmc-parkinsons-freezing-gait-prediction"
FINAL = os.path.join(ROOT, "data", "kaggle")
PART = os.path.join(ROOT, "data", "kaggle_downloading")
PAGE = f"https://www.kaggle.com/competitions/{COMP}/data"


def status(err):
    return getattr(getattr(err, "response", None), "status_code", None)


def fetch(path):
    """True = downloaded, False = not in the dataset."""
    dst = os.path.join(PART, *path.split("/"))
    if os.path.exists(dst):
        return True
    attempt, limited = 0, 0
    while attempt < 8:
        try:
            got = kagglehub.competition_download(COMP, path=path, force_download=attempt + limited > 0)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(got, dst + ".tmp"); os.replace(dst + ".tmp", dst)
            time.sleep(1)                                     # be gentle with Kaggle
            os.remove(got)                                    # do not keep a second copy in the cache
            return True
        except KaggleApiHTTPError as e:
            if status(e) == 404:
                return False
            if status(e) in (401, 403):
                sys.exit(f"\nKaggle refused access. Sign in and accept the rules here first:\n  {PAGE}\nThen run this again.")
            if status(e) == 429:                              # asked too fast: wait, do not give up
                after = str(e.response.headers.get("Retry-After", ""))
                wait = min(int(after), 3600) + 5 if after.isdigit() else min(900, 120 * 2 ** limited)
                limited += 1
                if limited > 30:
                    sys.exit("\nKaggle is still limiting downloads. Try again tomorrow; finished files are kept.")
                print(f"  Kaggle asked us to slow down. Waiting {wait // 60 + 1} min, then continuing by itself "
                      f"({time.strftime('%H:%M')})...", flush=True)
                time.sleep(wait)
                continue
            err = e
        except Exception as e:                                # dropped connection and similar
            err = e
        attempt += 1
        time.sleep(min(120, 5 * 2 ** attempt))
    sys.exit(f"\nStopped at {path}: {err}\nFinished files are kept. Run this again to continue.")


def ids(name):
    with open(os.path.join(PART, name), newline="") as f:
        return [r["Id"] for r in csv.DictReader(f)]


def main():
    if os.path.isdir(os.path.join(FINAL, "train")):
        print("Already downloaded."); return
    if kagglehub.config.get_kaggle_credentials() is None:
        print("Paste your Kaggle token when asked. Nothing appears while you paste; that is normal.\n")
        kagglehub.login()
    metas = ["tdcsfog_metadata.csv", "defog_metadata.csv"]
    for m in metas:
        if not fetch(m):
            sys.exit(f"{m} was not found on Kaggle.")
    # defog_metadata also lists recordings without freeze types; those are not in train/defog and are skipped
    todo = [f"train/{s}/{i}.csv" for s in ("tdcsfog", "defog") for i in ids(f"{s}_metadata.csv")]
    print(f"{len(todo)} recordings to check", flush=True)
    found = 0
    for n, path in enumerate(todo, 1):
        found += fetch(path)
        if n % 25 == 0 or n == len(todo):
            print(f"  {n}/{len(todo)} checked, {found} downloaded", flush=True)
    per = {s: len([f for f in os.listdir(os.path.join(PART, "train", s)) if f.endswith(".csv")])
           if os.path.isdir(os.path.join(PART, "train", s)) else 0 for s in ("tdcsfog", "defog")}
    if not all(per.values()):
        sys.exit(f"Something is missing: {per}. Nothing was installed. Run it again.")
    os.makedirs(FINAL, exist_ok=True)
    for m in metas:
        shutil.move(os.path.join(PART, m), os.path.join(FINAL, m))
    shutil.move(os.path.join(PART, "train"), os.path.join(FINAL, "train"))
    print(f"\nDone: {per['tdcsfog']} lab and {per['defog']} home recordings are in {FINAL}")


if __name__ == "__main__":
    main()
