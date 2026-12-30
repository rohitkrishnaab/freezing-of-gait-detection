"""Draw results/figures/early_warning.png from the saved result files."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INK, MUTED, BLUE, ORANGE = "#191919", "#666666", "#257de0", "#f47230"

with open(os.path.join(ROOT, "results", "combine_personalise_v4.json")) as f:
    res = json.load(f)["personalise"]
old, new = res["freeze_index"], res["wavetcn personalised"]
val = lambda r, s: 100 * r[s]["10"]["early"]  # noqa: E731
subj = sorted(old, key=lambda s: val(new, s))
mean = lambda r: sum(val(r, s) for s in r) / len(r)  # noqa: E731
rows = [("Mean", mean(old), mean(new))] + [(s, val(old, s), val(new, s)) for s in subj]
ys = [0] + [i + 1.5 for i in range(len(subj))]

plt.rcParams["font.family"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=160)
for y, (_, a, b) in zip(ys, rows):
    ax.plot([a, b], [y, y], color="#d0d0d0", lw=2, zorder=1)
ax.scatter([r[1] for r in rows], ys, s=70, color=ORANGE, edgecolor="white", lw=1.5, zorder=3, label="Freeze Index (standard method)")
ax.scatter([r[2] for r in rows], ys, s=70, color=BLUE, edgecolor="white", lw=1.5, zorder=3, label="Personalised Wavelet-TCN")
ax.text(rows[0][1] - 2.5, 0, f"{rows[0][1]:.0f}%", ha="right", va="center", color=INK, fontsize=10)
ax.text(rows[0][2] + 2.5, 0, f"{rows[0][2]:.0f}%", ha="left", va="center", color=INK, fontsize=10)
ax.set_yticks(ys, [r[0] for r in rows], color=INK)
ax.get_yticklabels()[0].set_fontweight("bold")
ax.set_xlim(-4, 104); ax.set_xticks(range(0, 101, 25), [f"{t}%" for t in range(0, 101, 25)], color=MUTED)
ax.grid(axis="x", color="#ececec", lw=0.8); ax.set_axisbelow(True)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
fig.suptitle("Freezes warned about before they start, for each test patient", x=0.02, ha="left", fontsize=12, color=INK, fontweight="bold")
ax.set_title("At the same budget: at most 10 false alarms per 10 minutes of walking", loc="left", x=-0.07, fontsize=9.5, color=MUTED, pad=26)
ax.legend(loc="lower left", bbox_to_anchor=(-0.07, 1.0), ncol=2, frameon=False, fontsize=9, handletextpad=0.2, borderaxespad=0)
fig.tight_layout()
out = os.path.join(ROOT, "results", "figures", "early_warning.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, facecolor="white")
print(out)
