"""Run all experiments and write the results to results/.

1. Replication of the Setiawati et al. (2023) setup (same host resolutions and label sizes):
   imperceptibility of plain LSB and LSB + Hamming (7,4).
2. Robustness against seven attacks, five seeds each, paired between the two methods.
3. Quantitative analysis of the Hamming (7,4) correction limit:
   bit-flip sweep (theory vs. experiment), per-block error distribution under salt-and-pepper,
   and LSB flip probability under Gaussian noise.

Usage (from the project root):  python -m scripts.run_experiments
"""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from watermarking import attacks, hamming, lsb, metrics, theory

ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "archive" / "wm-nowm" / "train" / "no-watermark"
WATERMARK = ROOT / "assets" / "watermark.png"
RESULTS = ROOT / "results"

SEEDS = [42, 43, 44, 45, 46]
SWEEP_SEEDS = list(range(100, 130))  # more repetitions: block failures are rare at small p
SWEEP_P = [0.001, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.4]
SALT_PEPPER_AMOUNTS = [0.005, 0.01, 0.02, 0.05]
GAUSSIAN_SIGMAS = [0.5, 1.0, 2.0]
SAMPLE_HOST = "animal-sitting-animals-inside.jpg"

# Table 1 of Setiawati et al. (2023): file, label, host size (w, h), watermark size, reported LSB PSNR (dB).
REFERENCE_SETUP = [
    ("animal-cute-fur-white.jpg", "Cut fur white", (513, 341), 50, 70.0),
    ("animal-owl-eagle-owl-wisdom-48155.jpeg", "Owl eagle owl wisdom", (488, 350), 50, 69.3),
    ("animal-sitting-animals-inside.jpg", "Sitting animals inside", (467, 350), 124, 61.5),
    ("bouquet-young-animal-ostrich-farm-cute-162172.jpeg", "Bouquet young animal ostrich", (500, 333), 124, 61.6),
    ("canada-geese-geese-animals-water-53531.jpeg", "Canada geese", (512, 301), 124, 61.2),
    ("grey-crowned-crane-bird-crane-animal-45853.jpeg", "Crane bird", (490, 350), 80, 65.5),
    ("cat-feline-furry-pet-53446.jpeg", "Cat feline furry pet", (500, 332), 80, 63.4),
    ("chihuahua-dog-puppy-cute-39388.jpeg", "Dog puppy cute", (400, 266), 80, 63.8),
    ("common-redstart-phoenicurus-phoenicurus-bird-garden.jpg", "Common redstart bird garden", (500, 308), 50, 69.0),
]

METHODS = {"LSB": False, "LSB+Hamming74": True}

ATTACKS = {
    "No Attack": lambda im, s: im,
    "Bit-Flip 1%": lambda im, s: attacks.bit_flip(im, 0.01, seed=s),
    "Bit-Flip 3%": lambda im, s: attacks.bit_flip(im, 0.03, seed=s),
    "Bit-Flip 5%": lambda im, s: attacks.bit_flip(im, 0.05, seed=s),
    "Salt & Pepper 0.5%": lambda im, s: attacks.salt_and_pepper(im, 0.005, seed=s),
    "Salt & Pepper 1.0%": lambda im, s: attacks.salt_and_pepper(im, 0.01, seed=s),
    "Gaussian sigma=1.0": lambda im, s: attacks.gaussian_noise(im, 1.0, seed=s),
    "JPEG Q=90": lambda im, s: attacks.jpeg(im, 90),
}
DETERMINISTIC = {"No Attack", "JPEG Q=90"}
SAMPLE_ATTACKS = {"No Attack": "no_attack", "Bit-Flip 3%": "bit-flip_3pct",
                  "Salt & Pepper 1.0%": "salt_and_pepper_1pct", "JPEG Q=90": "jpeg_q90"}


# --------------------------------------------------------------------------- setup
def make_label(size: int) -> Image.Image:
    gray = Image.open(WATERMARK).convert("L").resize((size, size), Image.Resampling.LANCZOS)
    return Image.fromarray((np.asarray(gray) >= 200).astype(np.uint8) * 255, mode="L")


def load_hosts() -> list[dict]:
    hosts = []
    for index, (file, name, size, label_size, reference_psnr) in enumerate(REFERENCE_SETUP):
        path = DATASET_DIR / file
        if not path.exists():
            raise SystemExit(f"Host image not found: {path}\nExtract the Kaggle dataset into archive/ (see README).")
        image = Image.open(path).convert("RGB")
        if image.size != size:
            image = image.resize(size, Image.Resampling.LANCZOS)
        label = make_label(label_size)
        hosts.append({
            "file": file, "name": name, "image": image, "size": size, "label_size": label_size,
            "label": label, "label_bits": lsb.image_to_bits(label)[0], "reference_psnr": reference_psnr,
            # Embedding is sequential, so one seed for every host would give all hosts the same
            # error pattern on their embedded values. Each host therefore gets its own seed range.
            "seed_offset": 1000 * index,
        })
    return hosts


def write_csv(name: str, rows: list[dict]) -> None:
    with (RESULTS / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def mean_sd(values) -> list[float]:
    values = np.asarray(values, dtype=float)
    return [round(float(values.mean()), 6), round(float(values.std(ddof=1)) if values.size > 1 else 0.0, 6)]


# --------------------------------------------------------------------------- experiments
def embed_all(hosts: list[dict]) -> dict:
    """Stego image and embedding info for every (host, method)."""
    return {(h["file"], m): lsb.embed(h["image"], h["label"], use_hamming=use_h)
            for h in hosts for m, use_h in METHODS.items()}


def imperceptibility(hosts: list[dict], stegos: dict) -> list[dict]:
    rows = []
    for h in hosts:
        width, height = h["size"]
        channel_values = width * height * 3
        for method in METHODS:
            stego, info = stegos[(h["file"], method)]
            rows.append({
                "image": h["name"], "host_size": f"{width}x{height}",
                "label_size": f"{h['label_size']}x{h['label_size']}", "method": method,
                "embedded_bits": info.embedded_bits,
                "capacity_used_pct": round(100 * info.embedded_bits / channel_values, 4),
                "mse": round(metrics.mse(h["image"], stego), 6),
                "psnr_db": round(metrics.psnr(h["image"], stego), 4),
                "psnr_theory_db": round(theory.expected_psnr(info.embedded_bits, channel_values), 4),
                "ssim": round(metrics.ssim(h["image"], stego), 6),
                "setiawati_psnr_db": h["reference_psnr"],
            })
    return rows


def robustness(hosts: list[dict], stegos: dict) -> list[dict]:
    rows = []
    for h in hosts:
        for method in METHODS:
            stego, info = stegos[(h["file"], method)]
            for attack, apply in ATTACKS.items():
                for seed in [SEEDS[0]] if attack in DETERMINISTIC else SEEDS:
                    _, recovered = lsb.extract(apply(stego, seed + h["seed_offset"]), info)
                    rows.append({
                        "image": h["name"], "method": method, "attack": attack, "seed": seed,
                        "ber": round(metrics.ber(h["label_bits"], recovered), 6),
                        "nc": round(metrics.nc(h["label_bits"], recovered), 6),
                    })
    return rows


def robustness_summary(rows: list[dict]) -> list[dict]:
    summary = []
    for attack in ATTACKS:
        row = {"attack": attack}
        ber_by_method = {}
        for method in METHODS:
            subset = [r for r in rows if r["attack"] == attack and r["method"] == method]
            ber_by_method[method] = {(r["image"], r["seed"]): r["ber"] for r in subset}
            row[f"{method}_ber_mean"], row[f"{method}_ber_std"] = mean_sd([r["ber"] for r in subset])
            row[f"{method}_nc_mean"], row[f"{method}_nc_std"] = mean_sd([r["nc"] for r in subset])
            row["n"] = len(subset)
        plain, coded = row["LSB_ber_mean"], row["LSB+Hamming74_ber_mean"]
        row["ber_reduction_pct"] = round(100 * (plain - coded) / plain, 2) if plain > 0 else 0.0
        pairs = ber_by_method["LSB"]
        wins = sum(ber_by_method["LSB+Hamming74"][k] < pairs[k] for k in pairs)
        row["hamming_better_pairs"] = f"{wins}/{len(pairs)}"
        summary.append(row)
    return summary


def bitflip_sweep(hosts: list[dict], stegos: dict) -> list[dict]:
    rows = []
    for p in SWEEP_P:
        for method, use_h in METHODS.items():
            bers = []
            for h in hosts:
                stego, info = stegos[(h["file"], method)]
                for seed in SWEEP_SEEDS:
                    _, recovered = lsb.extract(attacks.bit_flip(stego, p, seed=seed + h["seed_offset"]), info)
                    bers.append(metrics.ber(h["label_bits"], recovered))
            mean, sd = mean_sd(bers)
            rows.append({"p": p, "method": method, "ber_empirical_mean": mean, "ber_empirical_std": sd,
                         "ber_theory": round(theory.hamming_ber(p) if use_h else p, 6), "n": len(bers)})
    return rows


def block_errors(hosts: list[dict], stegos: dict) -> list[dict]:
    """Errors per 7-bit code block: salt-and-pepper vs. i.i.d. bit flips with the same expected raw error rate."""
    rows = []
    for kind in ["Salt & Pepper", "Bit-Flip (i.i.d.)"]:
        for amount in SALT_PEPPER_AMOUNTS:
            counts, raw_rates, post_bers = [], [], []
            for h in hosts:
                stego, info = stegos[(h["file"], "LSB+Hamming74")]
                sent = hamming.encode(h["label_bits"])[0]
                for seed in SEEDS:
                    s = seed + h["seed_offset"]
                    attacked = (attacks.salt_and_pepper(stego, amount, seed=s) if kind == "Salt & Pepper"
                                else attacks.bit_flip(stego, amount / 2, seed=s))
                    received = lsb.extract_bits(attacked, sent.size)
                    n = sent.size // 7 * 7
                    counts.append((sent[:n] != received[:n]).reshape(-1, 7).sum(axis=1))
                    raw_rates.append(float(np.mean(sent != received)))
                    post_bers.append(metrics.ber(h["label_bits"], lsb.extract(attacked, info)[1]))
            c = np.concatenate(counts)
            p_raw = float(np.mean(raw_rates))
            rows.append({
                "attack": kind, "level_pct": amount * 100 if kind == "Salt & Pepper" else amount * 50,
                "raw_bit_error_rate": round(p_raw, 6),
                "blocks_0_err": round(float(np.mean(c == 0)), 6),
                "blocks_1_err": round(float(np.mean(c == 1)), 6),
                "blocks_ge2_err": round(float(np.mean(c >= 2)), 6),
                "blocks_ge2_iid_theory": round(theory.block_failure_prob(p_raw), 6),
                "post_ber_empirical": round(float(np.mean(post_bers)), 6),
                "post_ber_iid_theory": round(theory.hamming_ber(p_raw), 6),
            })
    return rows


def gaussian(hosts: list[dict], stegos: dict) -> list[dict]:
    rows = []
    for sigma in GAUSSIAN_SIGMAS:
        flips, post = [], {m: [] for m in METHODS}
        for h in hosts:
            for method in METHODS:
                stego, info = stegos[(h["file"], method)]
                for seed in SEEDS:
                    attacked = attacks.gaussian_noise(stego, sigma, seed=seed + h["seed_offset"])
                    if method == "LSB":
                        before = lsb.extract_bits(stego, info.embedded_bits)
                        flips.append(float(np.mean(before != lsb.extract_bits(attacked, info.embedded_bits))))
                    post[method].append(metrics.ber(h["label_bits"], lsb.extract(attacked, info)[1]))
        p_flip = theory.gaussian_lsb_flip_prob(sigma)
        rows.append({
            "sigma": sigma, "lsb_flip_theory": round(p_flip, 6), "lsb_flip_empirical": round(float(np.mean(flips)), 6),
            "lsb_ber": round(float(np.mean(post["LSB"])), 6),
            "hamming_ber_empirical": round(float(np.mean(post["LSB+Hamming74"])), 6),
            "hamming_ber_theory": round(theory.hamming_ber(p_flip), 6),
        })
    return rows


def save_samples(hosts: list[dict], stegos: dict) -> None:
    """Images for the visual figures (one host, first seed).

    host.png / stego_{method}.png        : host image before and after embedding
    attacked_{method}_{slug}.png         : stego image after an attack
    {method}_{slug}.png, label.png       : extracted and original watermark
    """
    folder = RESULTS / "samples"
    folder.mkdir(exist_ok=True)
    h = next(h for h in hosts if h["file"] == SAMPLE_HOST)
    h["image"].save(folder / "host.png")
    h["label"].save(folder / "label.png")
    for method in METHODS:
        stego, info = stegos[(h["file"], method)]
        stego.save(folder / f"stego_{method}.png")
        for attack, slug in SAMPLE_ATTACKS.items():
            attacked = ATTACKS[attack](stego, SEEDS[0] + h["seed_offset"])
            if attack != "No Attack":
                attacked.save(folder / f"attacked_{method}_{slug}.png")
            image, _ = lsb.extract(attacked, info)
            image.save(folder / f"{method}_{slug}.png")


def summarize(imp_rows: list[dict]) -> dict:
    by_method = {m: [r for r in imp_rows if r["method"] == m] for m in METHODS}
    summary = {m: {k: mean_sd([r[k] for r in rows]) for k in ["psnr_db", "psnr_theory_db", "ssim", "capacity_used_pct", "mse"]}
               for m, rows in by_method.items()}
    deltas = [a["psnr_db"] - b["psnr_db"] for a, b in zip(by_method["LSB"], by_method["LSB+Hamming74"])]
    return {
        "imperceptibility": {
            **summary,
            "Setiawati_reported_psnr_mean": round(float(np.mean([r["setiawati_psnr_db"] for r in by_method["LSB"]])), 4),
            "delta_psnr_measured_mean": round(float(np.mean(deltas)), 4),
            "delta_psnr_theory": round(float(10 * np.log10(7 / 4)), 4),
            "max_abs_psnr_error_vs_theory": round(max(abs(r["psnr_db"] - r["psnr_theory_db"]) for r in imp_rows), 4),
        },
        "bitflip_theory": {
            "crossover_p": round(theory.crossover_p(), 4),
            "max_p_for_ber_1pct_hamming": round(theory.max_tolerable_p(0.01), 4),
            "max_p_for_ber_0.1pct_hamming": round(theory.max_tolerable_p(0.001), 4),
        },
    }


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    hosts = load_hosts()
    stegos = embed_all(hosts)

    print("[1/5] Imperceptibility")
    imp_rows = imperceptibility(hosts, stegos)
    print("[2/5] Robustness")
    rob_rows = robustness(hosts, stegos)
    rob_summary = robustness_summary(rob_rows)
    print("[3/5] Bit-flip sweep")
    sweep_rows = bitflip_sweep(hosts, stegos)
    print("[4/5] Block errors")
    block_rows = block_errors(hosts, stegos)
    print("[5/5] Gaussian noise")
    gaussian_rows = gaussian(hosts, stegos)
    save_samples(hosts, stegos)

    write_csv("imperceptibility.csv", imp_rows)
    write_csv("robustness.csv", rob_rows)
    write_csv("robustness_summary.csv", rob_summary)
    write_csv("bitflip_sweep.csv", sweep_rows)
    write_csv("block_errors.csv", block_rows)
    write_csv("gaussian.csv", gaussian_rows)
    summary = summarize(imp_rows)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"\nPSNR  LSB {summary['imperceptibility']['LSB']['psnr_db'][0]:.2f} dB | "
          f"LSB+Hamming {summary['imperceptibility']['LSB+Hamming74']['psnr_db'][0]:.2f} dB")
    for r in rob_summary:
        print(f"{r['attack']:20s} BER LSB {r['LSB_ber_mean']:.4f} | LSB+Hamming {r['LSB+Hamming74_ber_mean']:.4f}"
              f" | Hamming better in {r['hamming_better_pairs']}")
    print(f"\nResults written to {RESULTS}")


if __name__ == "__main__":
    main()
