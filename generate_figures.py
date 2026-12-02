import csv
import os
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("outputs/.mplcache").resolve()))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

OUTPUT_DIR = Path("outputs")
FIGURES_DIR = OUTPUT_DIR / "figures"
SAMPLES_DIR = OUTPUT_DIR / "samples"

COLOR_LSB = "#475569"
COLOR_HAMMING = "#0F766E"

SHORT_IMAGE_LABELS = {
    "animal-cute-fur-white.jpg": "Cut fur white",
    "animal-owl-eagle-owl-wisdom-48155.jpeg": "Owl wisdom",
    "animal-sitting-animals-inside.jpg": "Sitting cat",
    "bouquet-young-animal-ostrich-farm-cute-162172.jpeg": "Ostrich",
    "canada-geese-geese-animals-water-53531.jpeg": "Canada geese",
    "grey-crowned-crane-bird-crane-animal-45853.jpeg": "Crane bird",
    "cat-feline-furry-pet-53446.jpeg": "Cat furry pet",
    "chihuahua-dog-puppy-cute-39388.jpeg": "Dog puppy",
    "common-redstart-phoenicurus-phoenicurus-bird-garden.jpg": "Redstart bird",
}


def setup_plot_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.size": 10,
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def load_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plot_psnr_comparison(imp_rows: list[dict], out_path: Path) -> None:
    images = []
    lsb_vals = []
    ham_vals = []

    by_img = defaultdict(dict)
    for row in imp_rows:
        by_img[row["image"]][row["method"]] = float(row["psnr_db"])

    for img_name, methods in by_img.items():
        images.append(SHORT_IMAGE_LABELS.get(img_name, img_name))
        lsb_vals.append(methods["LSB"])
        ham_vals.append(methods["LSB+Hamming74"])

    x = np.arange(len(images))
    width = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=300)
    bars1 = ax.bar(x - width / 2, lsb_vals, width, label="LSB Murni", color=COLOR_LSB)
    bars2 = ax.bar(x + width / 2, ham_vals, width, label="LSB + Hamming (7,4)", color=COLOR_HAMMING)

    ax.set_ylabel("PSNR (dB)")
    ax.set_title("Perbandingan Kualitas Stego-Image (PSNR) pada 9 Citra Host", pad=12, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(images, rotation=22, ha="right")
    ax.set_ylim(60, 78)
    ax.set_axisbelow(True)
    ax.legend(frameon=True, edgecolor="#CBD5E1")

    for bars in (bars1, bars2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
            )

    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_robustness_metric(rob_rows: list[dict], metric: str, ylabel: str, title: str, ylim: tuple[float, float], out_path: Path) -> None:
    attack_order = []
    agg = defaultdict(lambda: defaultdict(list))

    for row in rob_rows:
        atk = row["attack"]
        if atk not in attack_order:
            attack_order.append(atk)
        agg[atk][row["method"]].append(float(row[metric]))

    lsb_means = [float(np.mean(agg[atk]["LSB"])) for atk in attack_order]
    ham_means = [float(np.mean(agg[atk]["LSB+Hamming74"])) for atk in attack_order]

    x = np.arange(len(attack_order))
    width = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=300)
    bars1 = ax.bar(x - width / 2, lsb_means, width, label="LSB Murni", color=COLOR_LSB)
    bars2 = ax.bar(x + width / 2, ham_means, width, label="LSB + Hamming (7,4)", color=COLOR_HAMMING)

    ax.set_ylabel(ylabel)
    ax.set_title(title, pad=12, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(attack_order, rotation=22, ha="right")
    ax.set_ylim(*ylim)
    ax.set_axisbelow(True)
    ax.legend(frameon=True, edgecolor="#CBD5E1")

    for bars in (bars1, bars2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.4f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7,
            )

    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_visual_comparison(out_path: Path) -> None:
    scenarios = [
        ("No Attack", "no_attack"),
        ("Bit-Flip 3%", "bit-flip_3pct"),
        ("Salt & Pepper 1.0%", "salt_&_pepper_1.0pct"),
        ("JPEG Q=90", "jpeg_q90"),
    ]

    orig_wm = Image.open(OUTPUT_DIR / "watermark_64x64.png").convert("L")

    fig, axes = plt.subplots(2, len(scenarios) + 1, figsize=(11.5, 5.0), dpi=300)

    axes[0, 0].imshow(orig_wm, cmap="gray", interpolation="nearest")
    axes[0, 0].set_title("Watermark Asli\n(64x64)", fontsize=9, fontweight="bold")
    axes[0, 0].set_ylabel("LSB Murni", fontsize=10, fontweight="bold")
    axes[1, 0].imshow(orig_wm, cmap="gray", interpolation="nearest")
    axes[1, 0].set_ylabel("LSB + Hamming (7,4)", fontsize=10, fontweight="bold")

    for col, (label, slug) in enumerate(scenarios, start=1):
        lsb_img = Image.open(SAMPLES_DIR / f"wm_LSB_{slug}.png").convert("L")
        ham_img = Image.open(SAMPLES_DIR / f"wm_LSB+Hamming74_{slug}.png").convert("L")

        axes[0, col].imshow(lsb_img, cmap="gray", interpolation="nearest")
        axes[0, col].set_title(label, fontsize=9, fontweight="bold")
        axes[1, col].imshow(ham_img, cmap="gray", interpolation="nearest")

    for ax in axes.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor("#94A3B8")
            spine.set_linewidth(0.8)

    fig.suptitle(
        "Perbandingan Visual Watermark Hasil Ekstraksi (Sampel: animal-cute-fur-white)",
        fontsize=11,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def main() -> None:
    setup_plot_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    imp_rows = load_csv(OUTPUT_DIR / "imperceptibility_results.csv")
    rob_rows = load_csv(OUTPUT_DIR / "robustness_results.csv")

    plot_psnr_comparison(imp_rows, FIGURES_DIR / "fig1_psnr_comparison.png")
    plot_robustness_metric(
        rob_rows,
        metric="ber",
        ylabel="Bit Error Rate (BER)",
        title="Perbandingan Bit Error Rate (BER) pada Berbagai Skenario Serangan",
        ylim=(0.0, 0.58),
        out_path=FIGURES_DIR / "fig2_robustness_ber.png",
    )
    plot_robustness_metric(
        rob_rows,
        metric="nc",
        ylabel="Normalized Correlation (NC)",
        title="Perbandingan Normalized Correlation (NC) pada Berbagai Skenario Serangan",
        ylim=(0.0, 1.12),
        out_path=FIGURES_DIR / "fig3_robustness_nc.png",
    )
    plot_visual_comparison(FIGURES_DIR / "fig4_visual_comparison.png")
    print("Generated 4 figures in outputs/figures/")


if __name__ == "__main__":
    main()
