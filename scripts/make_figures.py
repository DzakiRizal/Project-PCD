"""Single-column (3.5 in) IEEE-style figures from the CSV files in results/.

Usage (from the project root):  python -m scripts.make_figures
"""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image

from watermarking import metrics, theory

RESULTS = Path(__file__).resolve().parents[1] / "results"
FIG_DIR = RESULTS / "figures"
SAMPLES = RESULTS / "samples"
COL_W = 3.5  # IEEE single-column width (inches)

C_LSB = "#475569"
C_HAM = "#0F766E"
C_REF = "#B45309"


def style() -> None:
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman"],
        "mathtext.fontset": "stix",
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "axes.linewidth": 0.6,
        "axes.edgecolor": "#334155",
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.5,
        "savefig.dpi": 600,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
    })


def read(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fig_block_diagram(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(COL_W, 2.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    def box(x, y, w, h, text, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.5",
                                    fc=fc, ec="#334155", lw=0.6))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=5.7, linespacing=1.1)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=6, lw=0.6, color="#334155"))

    w, h, gap = 21.5, 15, 4.0
    xs = [1 + i * (w + gap) for i in range(4)]
    ax.text(1, 56.5, "(a) Penyisipan", fontsize=7, fontweight="bold")
    emb = ["Label biner\n$N\\times N$", "Aliran bit\n$N^2$ bit", "Encoder\nHamming (7,4)\n$\\mathbf{x}=\\mathbf{m}\\mathbf{G}$",
           "Penyisipan\nLSB kanal\nR, G, B"]
    for i, t in enumerate(emb):
        box(xs[i], 36, w, h, t, "#F1F5F9" if i != 2 else "#CCFBF1")
        if i:
            arrow(xs[i - 1] + w + 0.6, 43.5, xs[i] - 0.6, 43.5)
    ax.text(xs[3] + w / 2, 31.0, "+ citra host $\\rightarrow$ stego", ha="center", fontsize=5.6, style="italic", color="#475569")

    ax.text(1, 26.0, "(b) Ekstraksi", fontsize=7, fontweight="bold")
    ext = ["Stego-image\n(terserang)", "Ekstraksi\nbit LSB", "Decoder\nsindrom\n$\\mathbf{s}=\\mathbf{r}\\mathbf{H}^T$",
           "Rekonstruksi\nlabel $N\\times N$"]
    for i, t in enumerate(ext):
        box(xs[i], 6, w, h, t, "#F1F5F9" if i != 2 else "#CCFBF1")
        if i:
            arrow(xs[i - 1] + w + 0.6, 13.5, xs[i] - 0.6, 13.5)
    ax.text(50, 0.3, "Blok berwarna = tahap tambahan terhadap metode LSB Setiawati dkk.",
            ha="center", fontsize=5.8, style="italic", color="#475569")
    fig.savefig(out)
    plt.close(fig)


def fig_psnr(out: Path) -> None:
    rows = read("imperceptibility.csv")
    labels, ref, lsb, ham = [], [], [], []
    for r in rows:
        if r["method"] == "LSB":
            n = r["label_size"].split("x")[0]
            labels.append(f"{r['image']} ({n}$^2$)")
            ref.append(float(r["setiawati_psnr_db"]))
            lsb.append(float(r["psnr_db"]))
        else:
            ham.append(float(r["psnr_db"]))
    y = np.arange(len(labels))[::-1]
    hgt = 0.27
    fig, ax = plt.subplots(figsize=(COL_W, 3.3))
    ax.barh(y + hgt, ref, hgt, color=C_REF, label="LSB, dilaporkan Setiawati dkk.")
    ax.barh(y, lsb, hgt, color=C_LSB, label="LSB, replikasi (penelitian ini)")
    ax.barh(y - hgt, ham, hgt, color=C_HAM, label="LSB + Hamming (7,4) (penelitian ini)")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(55, 77)
    ax.set_xticks(range(55, 80, 5))
    ax.set_xlabel("PSNR (dB)")
    ax.grid(axis="x")
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.38, -0.13), ncol=1, frameon=False)
    fig.savefig(out)
    plt.close(fig)


def fig_host_images(out: Path) -> None:
    """Host before/after embedding, amplified difference, and the stego image after attacks."""
    host = Image.open(SAMPLES / "host.png").convert("RGB")
    label = np.asarray(Image.open(SAMPLES / "label.png").convert("L")) >= 128
    stego = {m: Image.open(SAMPLES / f"stego_{m}.png").convert("RGB") for m in ("LSB", "LSB+Hamming74")}
    diff = np.any(np.asarray(host, dtype=int) != np.asarray(stego["LSB+Hamming74"], dtype=int), axis=2)

    def ber_of(slug: str) -> str:
        bits = np.asarray(Image.open(SAMPLES / f"LSB+Hamming74_{slug}.png").convert("L")) >= 128
        return f"BER watermark {np.mean(bits != label):.4f}".replace(".", ",")

    def psnr_of(image: Image.Image) -> str:
        return f"PSNR {metrics.psnr(host, image):.2f} dB".replace(".", ",")

    panels = [
        ("(a) Host asli", host, ""),
        ("(b) Stego LSB", stego["LSB"], psnr_of(stego["LSB"])),
        ("(c) Stego LSB+Hamming", stego["LSB+Hamming74"], psnr_of(stego["LSB+Hamming74"])),
        ("(d) Piksel berubah", ~diff, f"{diff.mean() * 100:.1f}% piksel".replace(".", ",")),
        ("(e) S&P 1%", Image.open(SAMPLES / "attacked_LSB+Hamming74_salt_and_pepper_1pct.png"),
         ber_of("salt_and_pepper_1pct")),
        ("(f) JPEG Q=90", Image.open(SAMPLES / "attacked_LSB+Hamming74_jpeg_q90.png"), ber_of("jpeg_q90")),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(COL_W, 2.05))
    for ax, (title, image, note) in zip(axes.ravel(), panels):
        if isinstance(image, np.ndarray):
            ax.imshow(image, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
        else:
            ax.imshow(np.asarray(image))
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_linewidth(0.4)
            s.set_color("#94A3B8")
        ax.set_title(title, fontsize=6.3, pad=2)
        if note:
            ax.set_xlabel(note, fontsize=5.8, labelpad=1.5)
    fig.subplots_adjust(wspace=0.06, hspace=0.32)
    fig.savefig(out)
    plt.close(fig)


def fig_visual(out: Path) -> None:
    label = np.asarray(Image.open(SAMPLES / "label.png").convert("L")) >= 128
    cols = [("Asli", None), ("Tanpa\nserangan", "no_attack"), ("Bit-flip\n3%", "bit-flip_3pct"),
            ("Salt & pepper\n1%", "salt_and_pepper_1pct"), ("JPEG\nQ=90", "jpeg_q90")]
    rows = [("LSB", "LSB"), ("LSB+\nHamming", "LSB+Hamming74")]
    fig, axes = plt.subplots(2, len(cols), figsize=(COL_W, 1.72))
    for ri, (rname, method) in enumerate(rows):
        for ci, (cname, slug) in enumerate(cols):
            ax = axes[ri, ci]
            if slug is None:
                img = label
                cap = ""
            else:
                img = np.asarray(Image.open(SAMPLES / f"{method}_{slug}.png").convert("L")) >= 128
                cap = f"BER {np.mean(img != label):.4f}".replace(".", ",")
            ax.imshow(img, cmap="gray", interpolation="nearest", vmin=0, vmax=1)
            ax.set_xticks([])
            ax.set_yticks([])
            for s in ax.spines.values():
                s.set_linewidth(0.4)
                s.set_color("#94A3B8")
            if ri == 0:
                ax.set_title(cname, fontsize=6.5, pad=2, linespacing=1.0)
            if ci == 0:
                ax.set_ylabel(rname, fontsize=6.5, linespacing=1.0)
            if cap:
                ax.set_xlabel(cap, fontsize=5.8, labelpad=1.5)
    fig.subplots_adjust(wspace=0.08, hspace=0.2)
    fig.savefig(out)
    plt.close(fig)


def fig_ber_curve(out: Path, summary: dict) -> None:
    rows = read("bitflip_sweep.csv")
    pc = np.logspace(-3, np.log10(0.45), 200)
    fig, ax = plt.subplots(figsize=(COL_W, 2.45))
    ax.loglog(pc, pc, color=C_LSB, lw=0.9, label="LSB, teori (BER $=p$)")
    ax.loglog(pc, [theory.hamming_ber(p) for p in pc], color=C_HAM, lw=0.9,
              label="LSB + Hamming (7,4), teori (Pers. 6)")
    for method, color, marker in [("LSB", C_LSB, "o"), ("LSB+Hamming74", C_HAM, "s")]:
        sub = [r for r in rows if r["method"] == method and float(r["ber_empirical_mean"]) > 0]
        p = np.array([float(r["p"]) for r in sub])
        m = np.array([float(r["ber_empirical_mean"]) for r in sub])
        ax.loglog(p, m, marker, ms=3.2, mfc="white", mec=color, mew=0.8, ls="none",
                  label=f"{'LSB' if method == 'LSB' else 'LSB + Hamming'}, empiris (9 citra $\\times$ 30 seed)")
    pcross = summary["bitflip_theory"]["crossover_p"]
    ax.axvline(pcross, color="#DC2626", lw=0.6, ls="--")
    ax.text(pcross * 1.07, 1.5e-5, "$p^*$ = " + f"{pcross:.3f}".replace(".", ","), rotation=90, ha="left", va="bottom",
            fontsize=6.5, color="#DC2626")
    ax.axhline(0.01, color="#94A3B8", lw=0.5, ls=":")
    ptol = summary["bitflip_theory"]["max_p_for_ber_1pct_hamming"]
    ax.annotate("", xy=(ptol, 0.01), xytext=(0.01, 0.01), arrowprops=dict(arrowstyle="->", lw=0.6, color="#0F766E"))
    ax.text(0.00108, 0.0125, "BER 1%: $p$ 1% $\\rightarrow$ " + f"{ptol * 100:.2f}%".replace(".", ","),
            fontsize=6.2, color="#0F766E", ha="left", va="bottom")
    ax.set_xlabel("Probabilitas bit-flip $p$")
    ax.set_ylabel("BER watermark")
    ax.set_xlim(1e-3, 0.45)
    ax.set_ylim(5e-6, 40)
    ax.set_yticks([1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1])
    ax.grid(which="major")
    ax.legend(loc="upper left", frameon=True, framealpha=0.95, edgecolor="#CBD5E1", fontsize=6.0)
    fig.savefig(out)
    plt.close(fig)


def fig_block_errors(out: Path) -> None:
    rows = read("block_errors.csv")
    sp = [r for r in rows if r["attack"] == "Salt & Pepper"]
    iid = [r for r in rows if r["attack"].startswith("Bit-Flip")]
    x = np.arange(len(sp))
    w = 0.26
    fig, ax = plt.subplots(figsize=(COL_W, 2.2))
    ax.bar(x - w, [float(r["blocks_ge2_err"]) for r in sp], w, color="#DC2626", label="Salt & pepper, empiris")
    ax.bar(x, [float(r["blocks_ge2_err"]) for r in iid], w, color=C_LSB, label="Error i.i.d. (bit-flip), empiris")
    ax.bar(x + w, [float(r["blocks_ge2_iid_theory"]) for r in sp], w, color="#CBD5E1", ec="#64748B", lw=0.4,
           label="Model i.i.d., teori (Pers. 7)")
    for i, r in enumerate(sp):
        ratio = float(r["blocks_ge2_err"]) / float(r["blocks_ge2_iid_theory"])
        ax.text(i - w, float(r["blocks_ge2_err"]) * 1.15, f"{ratio:.0f}$\\times$", ha="center", fontsize=6.2, color="#DC2626")
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([
        (f"S&P {float(r['level_pct']):g}%\n" + f"$p_{{raw}}$={float(r['raw_bit_error_rate']) * 100:.2f}%").replace(".", ",")
        for r in sp
    ])
    ax.set_ylabel("Proporsi blok dengan $\\geq$2 error")
    ax.set_ylim(5e-5, 0.3)
    ax.grid(axis="y", which="major")
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=False, fontsize=6.2)
    fig.savefig(out)
    plt.close(fig)


def main() -> None:
    style()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    fig_block_diagram(FIG_DIR / "fig1_diagram_metode.png")
    fig_psnr(FIG_DIR / "fig2_psnr_replikasi.png")
    fig_host_images(FIG_DIR / "fig3_citra_sebelum_sesudah.png")
    fig_visual(FIG_DIR / "fig4_visual_ekstraksi.png")
    fig_ber_curve(FIG_DIR / "fig5_ber_teori_empiris.png", summary)
    fig_block_errors(FIG_DIR / "fig6_error_per_blok.png")
    print("Generated 6 IEEE figures in", FIG_DIR)


if __name__ == "__main__":
    main()
