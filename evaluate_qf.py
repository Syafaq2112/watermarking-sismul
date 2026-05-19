"""
Evaluasi Kinerja Watermark terhadap Kompresi JPEG
dengan berbagai nilai Quality Factor (QF)
"""

import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import os
import io

from watermark import (
    create_binary_watermark,
    embed_watermark,
    extract_watermark,
    calculate_psnr,
    calculate_ber,
    nc_score,
)


def compress_to_qf(image_array: np.ndarray, qf: int) -> np.ndarray:
    """Simpan gambar ke buffer JPEG dengan QF tertentu, lalu baca kembali."""
    img = Image.fromarray(image_array, "RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=qf)
    buf.seek(0)
    return np.array(Image.open(buf).convert("RGB"))


def evaluate(watermarked_arr: np.ndarray, watermark: np.ndarray,
             original_path: str, qf_values: list) -> dict:
    results = {}

    for qf in qf_values:
        print(f"  QF = {qf:3d} ...", end=" ")

        # Kompresi JPEG
        compressed = compress_to_qf(watermarked_arr, qf)

        # Simpan sementara untuk ekstraksi
        tmp_path = f"images/results/compressed_qf{qf}.jpg"
        Image.fromarray(compressed, "RGB").save(tmp_path, quality=qf)

        # Ekstrak watermark
        extracted = extract_watermark(tmp_path, watermark.shape)

        # Metrik
        ber  = calculate_ber(watermark, extracted)
        nc   = nc_score(watermark, extracted)
        psnr = calculate_psnr(original_path, compressed)

        results[qf] = {
            "ber": ber,
            "nc": nc,
            "psnr": psnr,
            "extracted": extracted,
            "compressed": compressed,
        }
        print(f"BER={ber:.4f}  NC={nc:.4f}  PSNR={psnr:.2f}dB")

    return results


def plot_results(results: dict, watermark: np.ndarray, qf_values: list):
    os.makedirs("images/results", exist_ok=True)

    qfs  = sorted(results.keys())
    bers = [results[q]["ber"]  for q in qfs]
    ncs  = [results[q]["nc"]   for q in qfs]
    psnrs= [results[q]["psnr"] for q in qfs]

    # --- Plot 1: BER & NC vs QF ---
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    fig.suptitle("Evaluasi Watermark terhadap Kompresi JPEG", fontsize=14, fontweight="bold")

    ax1 = axes[0]
    ax1.plot(qfs, bers, "o-", color="crimson", linewidth=2, markersize=6, label="BER")
    ax1.axhline(y=0.1, color="gray", linestyle="--", linewidth=1, label="Threshold BER=0.1")
    ax1.set_xlabel("Quality Factor (QF)")
    ax1.set_ylabel("Bit Error Rate (BER)")
    ax1.set_title("BER vs Quality Factor")
    ax1.set_xticks(qfs)
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.invert_xaxis()  # QF rendah = kompresi tinggi

    ax2 = axes[1]
    ax2.plot(qfs, ncs, "s-", color="steelblue", linewidth=2, markersize=6, label="NC")
    ax2.axhline(y=0.5, color="gray", linestyle="--", linewidth=1, label="Threshold NC=0.5")
    ax2.set_xlabel("Quality Factor (QF)")
    ax2.set_ylabel("Normalized Correlation (NC)")
    ax2.set_title("NC vs Quality Factor")
    ax2.set_xticks(qfs)
    ax2.set_ylim(0, 1.05)
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.invert_xaxis()

    plt.tight_layout()
    plt.savefig("images/results/ber_nc_vs_qf.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("  Tersimpan: images/results/ber_nc_vs_qf.png")

    # --- Plot 2: PSNR vs QF ---
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(qfs, psnrs, "^-", color="seagreen", linewidth=2, markersize=6)
    ax.set_xlabel("Quality Factor (QF)")
    ax.set_ylabel("PSNR (dB)")
    ax.set_title("PSNR Gambar Terkompresi vs Quality Factor")
    ax.set_xticks(qfs)
    ax.grid(True, alpha=0.3)
    ax.invert_xaxis()
    plt.tight_layout()
    plt.savefig("images/results/psnr_vs_qf.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("  Tersimpan: images/results/psnr_vs_qf.png")

    # --- Plot 3: Visual ekstraksi watermark per QF ---
    selected_qfs = [q for q in [90, 70, 50, 30, 20, 10] if q in results]
    n = len(selected_qfs) + 1  # +1 untuk watermark asli
    fig = plt.figure(figsize=(3 * n, 4))
    gs = gridspec.GridSpec(1, n)

    ax0 = fig.add_subplot(gs[0])
    ax0.imshow(watermark, cmap="gray", vmin=0, vmax=1)
    ax0.set_title("Watermark\nAsli", fontsize=9)
    ax0.axis("off")

    for i, qf in enumerate(selected_qfs):
        ax = fig.add_subplot(gs[i + 1])
        ext = results[qf]["extracted"]
        ber_val = results[qf]["ber"]
        nc_val  = results[qf]["nc"]
        ax.imshow(ext, cmap="gray", vmin=0, vmax=1)
        ax.set_title(f"QF={qf}\nBER={ber_val:.3f}\nNC={nc_val:.3f}", fontsize=9)
        ax.axis("off")

    plt.suptitle("Hasil Ekstraksi Watermark pada Berbagai QF", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig("images/results/extracted_watermarks.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("  Tersimpan: images/results/extracted_watermarks.png")

    # --- Plot 4: Gambar terkompresi pada QF rendah vs tinggi ---
    fig, axes = plt.subplots(1, 3, figsize=(12, 5))
    original = np.array(Image.open("images/original.jpg").convert("RGB"))
    axes[0].imshow(original)
    axes[0].set_title("Gambar Asli", fontsize=10)
    axes[0].axis("off")

    if 10 in results:
        axes[1].imshow(results[10]["compressed"])
        axes[1].set_title(f"Terkompresi QF=10\n(PSNR={results[10]['psnr']:.1f} dB)", fontsize=10)
        axes[1].axis("off")

    if 90 in results:
        axes[2].imshow(results[90]["compressed"])
        axes[2].set_title(f"Terkompresi QF=90\n(PSNR={results[90]['psnr']:.1f} dB)", fontsize=10)
        axes[2].axis("off")

    plt.suptitle("Perbandingan Visual Kualitas Kompresi", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig("images/results/compression_comparison.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("  Tersimpan: images/results/compression_comparison.png")


def print_summary_table(results: dict):
    qfs = sorted(results.keys(), reverse=True)
    print("\n" + "=" * 60)
    print(f"{'QF':>5} | {'BER':>8} | {'NC':>8} | {'PSNR (dB)':>10} | Status")
    print("-" * 60)
    for qf in qfs:
        r = results[qf]
        ber, nc, psnr = r["ber"], r["nc"], r["psnr"]
        # Watermark dianggap tidak bisa diekstrak jika BER > 0.3 atau NC < 0.5
        status = "✓ Terekstrak" if ber <= 0.3 and nc >= 0.5 else "✗ Gagal"
        print(f"{qf:>5} | {ber:>8.4f} | {nc:>8.4f} | {psnr:>10.2f} | {status}")
    print("=" * 60)


if __name__ == "__main__":
    os.makedirs("images/results", exist_ok=True)

    QF_VALUES = [10, 20, 30, 40, 50, 60, 70, 80, 90]

    print("=" * 50)
    print("  Evaluasi Watermark DCT - Kompresi JPEG")
    print("=" * 50)

    # Buat watermark
    print("\n[1] Membuat watermark...")
    wm = create_binary_watermark("SYAFAQ2112", width=128, height=32)

    # Embed watermark
    print("[2] Embedding watermark...")
    watermarked_arr = embed_watermark("images/original.jpg", wm)

    # Evaluasi setiap QF
    print(f"\n[3] Evaluasi pada {len(QF_VALUES)} nilai QF...")
    results = evaluate(watermarked_arr, wm, "images/original.jpg", QF_VALUES)

    # Tampilkan tabel ringkasan
    print_summary_table(results)

    # Buat plot
    print("\n[4] Membuat visualisasi...")
    plot_results(results, wm, QF_VALUES)

    # Simpan watermark hasil ekstraksi per QF
    for qf in QF_VALUES:
        ext = results[qf]["extracted"]
        Image.fromarray(ext * 255, "L").save(f"images/results/extracted_qf{qf}.png")

    print("\nEvaluasi selesai! Semua hasil tersimpan di images/results/")
