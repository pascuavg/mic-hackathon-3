# figure for the c3 video: assets/fig_twinfork.png, mean twin score per tuner vs source size on the forked
# TEM-view (align/results/twinfork.txt, corrector-ronch seeds 1-10)
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

A = Path(__file__).resolve().parent / "assets"
BLUE, ORANGE, INK, GRID = "#257de0", "#f47230", "#333333", "#dddddd"
plt.rcParams.update({"font.size": 15, "font.family": "Calibri", "axes.edgecolor": "#999999",
                     "axes.spines.top": False, "axes.spines.right": False})

src = ["~0", "1", "2"]
ring, scan = [83.7, 67.3, 0.2], [None, 100.0, 100.0]
ring_ok, scan_ok = ["9/10", "4/10", "0/10"], [None, "10/10", "10/10"]
fig, ax = plt.subplots(figsize=(6.4, 5.2))
for i in range(3):
    ax.bar(i - 0.2, ring[i], 0.38, color=ORANGE, label="Ronchigram tuner (our entry)" if i == 0 else None)
    ax.text(i - 0.2, ring[i] - 7 if ring[i] > 10 else ring[i] + 2, ring_ok[i], ha="center", fontsize=13,
            color="white" if ring[i] > 10 else INK)
    if scan[i] is not None:
        ax.bar(i + 0.2, scan[i], 0.38, color=BLUE, label="4D scan tuner" if i == 1 else None)
        ax.text(i + 0.2, scan[i] - 7, scan_ok[i], ha="center", fontsize=13, color="white")
ax.set_xticks(range(3)); ax.set_xticklabels(src); ax.set_xlabel("source size, sd (Å)")
ax.set_ylabel("twin score, mean of 10 seeds"); ax.set_ylim(0, 100)  # the twin score tops out at 100
ax.yaxis.grid(color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, fontsize=12)
ax.set_title("Official TEM-view twin, source blur added", fontsize=15, color=INK)
fig.savefig(A / "fig_twinfork.png", dpi=150, bbox_inches="tight"); plt.close(fig)
