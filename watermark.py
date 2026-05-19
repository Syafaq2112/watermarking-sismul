"""
DCT-based Digital Watermarking menggunakan Quantization Index Modulation (QIM)
Sistem Multimedia

Metode:
  - Embed watermark biner pada koefisien DCT mid-frequency blok 8x8
  - Channel Y (luminance) dari ruang warna YCbCr
  - Quantization Index Modulation (QIM) untuk embedding dan ekstraksi blind
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.fftpack import dct, idct
import os


BLOCK_SIZE = 8
ALPHA = 40          # langkah kuantisasi (semakin besar = lebih robust, lebih visible)
COEFF_POS = (1, 2)  # posisi koefisien DCT mid-frequency (diagonal=3, low-mid freq)


def create_binary_watermark(text: str, width: int = 128, height: int = 32) -> np.ndarray:
    """Buat citra biner dari teks sebagai watermark."""
    img = Image.new("L", (width, height), color=0)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    x = (width - (bbox[2] - bbox[0])) // 2
    y = (height - (bbox[3] - bbox[1])) // 2
    draw.text((x, y), text, fill=255, font=font)

    arr = np.array(img)
    binary = (arr > 127).astype(np.uint8)
    return binary


def dct2(block: np.ndarray) -> np.ndarray:
    return dct(dct(block.T, norm="ortho").T, norm="ortho")


def idct2(block: np.ndarray) -> np.ndarray:
    return idct(idct(block.T, norm="ortho").T, norm="ortho")


def _embed_bit(val: float, bit: int, alpha: float) -> float:
    """
    QIM: Quantize nilai DCT ke grid bit-0 atau bit-1.
    - bit=0: quantize ke kelipatan alpha terdekat       → val % alpha ≈ 0
    - bit=1: quantize ke kelipatan alpha + alpha/2 terdekat → val % alpha ≈ alpha/2
    """
    if bit == 0:
        return round(val / alpha) * alpha
    else:
        return (round((val - alpha / 2) / alpha) + 0.5) * alpha


def _extract_bit(val: float, alpha: float) -> int:
    """
    QIM decoding: bandingkan jarak ke grid bit-0 vs bit-1.
    """
    d0 = abs(val - round(val / alpha) * alpha)
    d1 = abs(val - ((round((val - alpha / 2) / alpha) + 0.5) * alpha))
    return 0 if d0 <= d1 else 1


def embed_watermark(image_path: str, watermark: np.ndarray,
                    alpha: float = ALPHA) -> np.ndarray:
    """
    Embed watermark ke gambar menggunakan DCT-QIM.
    Mengembalikan numpy array RGB.
    """
    img = Image.open(image_path).convert("YCbCr")
    img_array = np.array(img, dtype=np.float64)

    Y = img_array[:, :, 0]
    h, w = Y.shape

    h_pad = (BLOCK_SIZE - h % BLOCK_SIZE) % BLOCK_SIZE
    w_pad = (BLOCK_SIZE - w % BLOCK_SIZE) % BLOCK_SIZE
    Y_padded = np.pad(Y, ((0, h_pad), (0, w_pad)), mode="edge")

    wm_bits = watermark.flatten()
    num_bits = len(wm_bits)
    blocks_per_row = Y_padded.shape[1] // BLOCK_SIZE
    total_blocks = (Y_padded.shape[0] // BLOCK_SIZE) * blocks_per_row

    if num_bits > total_blocks:
        raise ValueError(
            f"Watermark terlalu besar ({num_bits} bit) untuk gambar ini ({total_blocks} blok)."
        )

    Y_watermarked = Y_padded.copy()
    r, c = COEFF_POS

    for idx, bit in enumerate(wm_bits):
        br = (idx // blocks_per_row) * BLOCK_SIZE
        bc = (idx % blocks_per_row) * BLOCK_SIZE

        block = Y_padded[br:br + BLOCK_SIZE, bc:bc + BLOCK_SIZE]
        D = dct2(block)
        D[r, c] = _embed_bit(D[r, c], bit, alpha)
        Y_watermarked[br:br + BLOCK_SIZE, bc:bc + BLOCK_SIZE] = idct2(D)

    Y_watermarked = np.clip(Y_watermarked[:h, :w], 0, 255)
    img_array[:, :, 0] = Y_watermarked

    result_rgb = Image.fromarray(np.uint8(img_array), "YCbCr").convert("RGB")
    return np.array(result_rgb)


def extract_watermark(image_path: str, wm_shape: tuple,
                      alpha: float = ALPHA) -> np.ndarray:
    """
    Ekstrak watermark dari gambar (blind – tidak perlu gambar asli).
    """
    img = Image.open(image_path).convert("YCbCr")
    img_array = np.array(img, dtype=np.float64)

    Y = img_array[:, :, 0]
    h, w = Y.shape

    h_pad = (BLOCK_SIZE - h % BLOCK_SIZE) % BLOCK_SIZE
    w_pad = (BLOCK_SIZE - w % BLOCK_SIZE) % BLOCK_SIZE
    Y_padded = np.pad(Y, ((0, h_pad), (0, w_pad)), mode="edge")

    wm_h, wm_w = wm_shape
    num_bits = wm_h * wm_w
    blocks_per_row = Y_padded.shape[1] // BLOCK_SIZE
    r, c = COEFF_POS

    bits = []
    for idx in range(num_bits):
        br = (idx // blocks_per_row) * BLOCK_SIZE
        bc = (idx % blocks_per_row) * BLOCK_SIZE

        block = Y_padded[br:br + BLOCK_SIZE, bc:bc + BLOCK_SIZE]
        D = dct2(block)
        bits.append(_extract_bit(D[r, c], alpha))

    return np.array(bits, dtype=np.uint8).reshape(wm_h, wm_w)


def calculate_psnr(original_path: str, watermarked: np.ndarray) -> float:
    original = np.array(Image.open(original_path).convert("RGB"), dtype=np.float64)
    mse = np.mean((original - watermarked.astype(np.float64)) ** 2)
    if mse == 0:
        return float("inf")
    return 10 * np.log10(255.0 ** 2 / mse)


def calculate_ber(original_wm: np.ndarray, extracted_wm: np.ndarray) -> float:
    return np.sum(original_wm != extracted_wm) / original_wm.size


def nc_score(original_wm: np.ndarray, extracted_wm: np.ndarray) -> float:
    orig = original_wm.astype(np.float64).flatten()
    ext = extracted_wm.astype(np.float64).flatten()
    num = np.sum(orig * ext)
    denom = np.sqrt(np.sum(orig ** 2) * np.sum(ext ** 2))
    return float(num / denom) if denom != 0 else 0.0


if __name__ == "__main__":
    os.makedirs("images/results", exist_ok=True)
    os.makedirs("watermarks", exist_ok=True)

    print("Membuat watermark biner...")
    wm = create_binary_watermark("SYAFAQ2112", width=128, height=32)
    Image.fromarray(wm * 255, "L").save("watermarks/watermark_original.png")
    print(f"  Ukuran watermark: {wm.shape} ({wm.size} bit)")

    print("\nMeng-embed watermark...")
    watermarked_arr = embed_watermark("images/original.jpg", wm)
    watermarked_img = Image.fromarray(watermarked_arr, "RGB")
    watermarked_img.save("images/watermarked.png")
    print("  Tersimpan: images/watermarked.png")

    psnr = calculate_psnr("images/original.jpg", watermarked_arr)
    print(f"  PSNR: {psnr:.2f} dB")

    print("\nMengekstrak watermark (tanpa kompresi)...")
    watermarked_img.save("images/_tmp_wm.png")
    extracted = extract_watermark("images/_tmp_wm.png", wm.shape)
    os.remove("images/_tmp_wm.png")

    ber = calculate_ber(wm, extracted)
    nc  = nc_score(wm, extracted)
    print(f"  BER : {ber:.4f}  (ideal=0)")
    print(f"  NC  : {nc:.4f}  (ideal=1)")

    Image.fromarray(extracted * 255, "L").save("watermarks/extracted_no_compression.png")
    print("\nSelesai. Jalankan evaluate_qf.py untuk evaluasi JPEG.")
