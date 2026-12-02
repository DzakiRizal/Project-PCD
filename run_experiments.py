import csv
from pathlib import Path
from PIL import Image, ImageDraw
import watermark_lab as wl

DATASET_DIR = Path("archive/wm-nowm/train/no-watermark")
OUTPUT_DIR = Path("outputs")
SAMPLES_DIR = OUTPUT_DIR / "samples"

# Nine host images matching Setiawati et al. (2023) from the Kaggle dataset.
HOST_FILES = [
    "animal-cute-fur-white.jpg",
    "animal-owl-eagle-owl-wisdom-48155.jpeg",
    "animal-sitting-animals-inside.jpg",
    "bouquet-young-animal-ostrich-farm-cute-162172.jpeg",
    "canada-geese-geese-animals-water-53531.jpeg",
    "grey-crowned-crane-bird-crane-animal-45853.jpeg",
    "cat-feline-furry-pet-53446.jpeg",
    "chihuahua-dog-puppy-cute-39388.jpeg",
    "common-redstart-phoenicurus-phoenicurus-bird-garden.jpg",
]


def load_or_create_watermark(path: Path, size: tuple[int, int] = (64, 64)) -> Image.Image:
    """Load custom watermark.png if present; otherwise generate a crisp binary test logo."""
    custom_path = Path("watermark.png")
    if custom_path.exists():
        import numpy as np

        gray = Image.open(custom_path).convert("L").resize(size, Image.Resampling.LANCZOS)
        # Threshold at 200 preserves light-colored logos (such as cyan/blue) on white backgrounds.
        binary = ((np.asarray(gray) >= 200).astype(np.uint8)) * 255
        img = Image.fromarray(binary, mode="L")
        img.save(path)
        return img

    w, h = size
    img = Image.new("L", (w, h), 255)
    draw = ImageDraw.Draw(img)
    draw.rectangle([2, 2, w - 3, h - 3], outline=0, width=3)
    draw.ellipse([10, 10, w - 11, h - 11], outline=0, width=3)
    draw.rectangle([22, 22, w - 23, h - 23], fill=0)
    img.save(path)
    return img


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    wm_path = OUTPUT_DIR / "watermark_64x64.png"
    wm_img = load_or_create_watermark(wm_path, size=(64, 64))
    orig_bits, _ = wl.image_to_bits(wm_img, mode="1")

    attacks = [
        ("No Attack", lambda im: im),
        ("Bit-Flip 1%", lambda im: wl.attack_lsb_bit_flip(im, prob=0.01, seed=42)),
        ("Bit-Flip 3%", lambda im: wl.attack_lsb_bit_flip(im, prob=0.03, seed=42)),
        ("Bit-Flip 5%", lambda im: wl.attack_lsb_bit_flip(im, prob=0.05, seed=42)),
        ("Salt & Pepper 0.5%", lambda im: wl.attack_salt_and_pepper(im, amount=0.005, seed=42)),
        ("Salt & Pepper 1.0%", lambda im: wl.attack_salt_and_pepper(im, amount=0.01, seed=42)),
        ("Gaussian sigma=1.0", lambda im: wl.attack_gaussian_noise(im, sigma=1.0, seed=42)),
        ("JPEG Q=90", lambda im: wl.attack_jpeg_compression(im, quality=90)),
    ]

    imp_rows = []
    rob_rows = []

    for idx, fname in enumerate(HOST_FILES):
        host_path = DATASET_DIR / fname
        if not host_path.exists():
            print(f"[SKIP] Missing host image: {host_path}")
            continue

        host_img = Image.open(host_path).convert("RGB")
        w, h = host_img.size
        capacity_bits = w * h * 3

        for method_name, use_hamming in [("LSB", False), ("LSB+Hamming74", True)]:
            stego_img, meta = wl.embed_watermark(
                host_img, wm_img, use_hamming=use_hamming, wm_mode="1"
            )
            psnr = wl.compute_psnr(host_img, stego_img)
            mse = wl.compute_mse(host_img, stego_img)
            ssim = wl.compute_ssim(host_img, stego_img)
            cap_pct = (meta["embedded_bits"] / capacity_bits) * 100.0

            imp_rows.append(
                {
                    "image": fname,
                    "resolution": f"{w}x{h}",
                    "method": method_name,
                    "embedded_bits": meta["embedded_bits"],
                    "capacity_used_pct": round(cap_pct, 4),
                    "mse": round(mse, 6),
                    "psnr_db": round(psnr, 4),
                    "ssim": round(ssim, 6),
                }
            )

            if idx == 0:
                stego_img.save(SAMPLES_DIR / f"stego_{method_name}_{Path(fname).stem}.png")

            for atk_name, atk_fn in attacks:
                attacked = atk_fn(stego_img)
                rec_wm, rec_bits = wl.extract_watermark(attacked, meta)
                ber = wl.compute_ber(orig_bits, rec_bits)
                nc = wl.compute_nc(orig_bits, rec_bits)

                rob_rows.append(
                    {
                        "image": fname,
                        "method": method_name,
                        "attack": atk_name,
                        "ber": round(ber, 6),
                        "nc": round(nc, 6),
                    }
                )

                if idx == 0 and atk_name in {"No Attack", "Bit-Flip 3%", "Salt & Pepper 1.0%", "JPEG Q=90"}:
                    safe_atk = atk_name.lower().replace(" ", "_").replace("%", "pct").replace("=", "")
                    rec_wm.save(SAMPLES_DIR / f"wm_{method_name}_{safe_atk}.png")

    imp_csv = OUTPUT_DIR / "imperceptibility_results.csv"
    with imp_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(imp_rows[0].keys()))
        writer.writeheader()
        writer.writerows(imp_rows)

    rob_csv = OUTPUT_DIR / "robustness_results.csv"
    with rob_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rob_rows[0].keys()))
        writer.writeheader()
        writer.writerows(rob_rows)

    print("=== Imperceptibility (Average over 9 images) ===")
    for method_name in ["LSB", "LSB+Hamming74"]:
        subset = [r for r in imp_rows if r["method"] == method_name]
        avg_psnr = sum(r["psnr_db"] for r in subset) / len(subset)
        avg_ssim = sum(r["ssim"] for r in subset) / len(subset)
        avg_cap = sum(r["capacity_used_pct"] for r in subset) / len(subset)
        print(
            f"{method_name:15s} | Avg PSNR: {avg_psnr:.2f} dB | Avg SSIM: {avg_ssim:.6f} | Avg Cap: {avg_cap:.2f}%"
        )

    print("\n=== Robustness (Average BER & NC over 9 images) ===")
    for atk_name, _ in attacks:
        lsb_sub = [r for r in rob_rows if r["method"] == "LSB" and r["attack"] == atk_name]
        ham_sub = [r for r in rob_rows if r["method"] == "LSB+Hamming74" and r["attack"] == atk_name]
        lsb_ber = sum(r["ber"] for r in lsb_sub) / len(lsb_sub)
        ham_ber = sum(r["ber"] for r in ham_sub) / len(ham_sub)
        lsb_nc = sum(r["nc"] for r in lsb_sub) / len(lsb_sub)
        ham_nc = sum(r["nc"] for r in ham_sub) / len(ham_sub)
        print(
            f"{atk_name:20s} | LSB BER={lsb_ber:.4f} NC={lsb_nc:.4f} | Hamming74 BER={ham_ber:.4f} NC={ham_nc:.4f}"
        )


if __name__ == "__main__":
    main()
