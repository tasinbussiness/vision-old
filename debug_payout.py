"""
Debug script - shudhu payout area te OCR ki dekhche oita check kore.
Usage: python debug_payout.py samples/test.png
"""
import sys
import os
import cv2
import easyocr

if len(sys.argv) < 2:
    print("Usage: python debug_payout.py <image_path>")
    sys.exit(1)

image_path = sys.argv[1]
img = cv2.imread(image_path)
if img is None:
    print(f"Cannot read: {image_path}")
    sys.exit(1)

h, w = img.shape[:2]
print(f"\n📐 Image size: {w} x {h}")
print("=" * 60)

print("Loading EasyOCR...")
reader = easyocr.Reader(['en'], gpu=False, verbose=False)
print("Ready ✅\n")

# Create debug folder
os.makedirs("debug_payout_crops", exist_ok=True)

# Test multiple regions
regions = {
    "1_tight_pair_niche": (0.155, 0.190, 0.103, 0.155),
    "2_wider_pair_area":  (0.130, 0.215, 0.100, 0.200),
    "3_top_right_tight":  (0.148, 0.185, 0.972, 0.999),
    "4_top_right_wider":  (0.140, 0.200, 0.890, 1.000),
    "5_huge_pair_area":   (0.120, 0.230, 0.095, 0.250),
    "6_top_right_huge":   (0.130, 0.220, 0.850, 1.000),
}

for name, (y1, y2, x1, x2) in regions.items():
    py1, py2 = int(h * y1), int(h * y2)
    px1, px2 = int(w * x1), int(w * x2)
    crop = img[py1:py2, px1:px2]

    # Save original crop
    crop_path = f"debug_payout_crops/{name}.png"
    cv2.imwrite(crop_path, crop)

    # Try 3x upscale (better OCR for small text)
    try:
        upscaled = cv2.resize(
            crop, None, fx=3.0, fy=3.0,
            interpolation=cv2.INTER_CUBIC
        )
        cv2.imwrite(
            f"debug_payout_crops/{name}_upscaled.png", upscaled
        )
    except Exception:
        upscaled = crop

    print(f"\n{'='*60}")
    print(f"🔍 {name}")
    print(f"   Pixels: x={px1}-{px2}, y={py1}-{py2}")
    print(f"   Size:   {crop.shape[1]}x{crop.shape[0]}")
    print(f"   Saved:  {crop_path}")

    # OCR original
    print(f"\n   📝 OCR (original):")
    results = reader.readtext(crop)
    if not results:
        print(f"      (no text detected)")
    for bbox, text, conf in results:
        print(f"      '{text}'  conf={conf:.2f}")

    # OCR upscaled
    print(f"\n   📝 OCR (3x upscaled):")
    results_up = reader.readtext(upscaled)
    if not results_up:
        print(f"      (no text detected)")
    for bbox, text, conf in results_up:
        print(f"      '{text}'  conf={conf:.2f}")

print("\n" + "=" * 60)
print("✅ Done! Check 'debug_payout_crops/' folder for cropped images.")
print("=" * 60)
