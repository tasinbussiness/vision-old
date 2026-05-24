import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw, ImageFont
import os
from config import BRAND, OUTPUT_DIR


def render_chart(analysis, output_path="outputs/signal_chart.png"):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    recon = analysis["reconstruction"]
    candles = recon["candles_compact"]
    pair = recon["pair_name"]
    timeframe = recon["timeframe"]
    current_price = recon.get("current_price")
    round_levels = recon.get("round_levels", [])

    if not candles:
        print("⚠️  No candles to render")
        return None

    fig, ax = plt.subplots(figsize=(16, 9), facecolor=BRAND["bg_color"])
    ax.set_facecolor(BRAND["bg_color"])

    for i, c in enumerate(candles):
        o, h, l, cl, color = c
        is_bull = color == "bullish"
        candle_color = BRAND["bullish_color"] if is_bull else BRAND["bearish_color"]
        ax.plot([i, i], [l, h], color=candle_color, linewidth=1, zorder=2)
        body_bottom = min(o, cl)
        body_height = abs(cl - o)
        if body_height < (h - l) * 0.01:
            body_height = (h - l) * 0.01
        rect = Rectangle((i - 0.35, body_bottom), 0.7, body_height,
                         facecolor=candle_color, edgecolor=candle_color, zorder=3)
        ax.add_patch(rect)

    all_prices = [p for c in candles for p in [c[1], c[2]]]
    if all_prices:
        ymin, ymax = min(all_prices), max(all_prices)
        padding = (ymax - ymin) * 0.1
        ax.set_ylim(ymin - padding, ymax + padding)
        for lvl in round_levels:
            if ymin - padding <= lvl <= ymax + padding:
                ax.axhline(lvl, color=BRAND["grid_color"], linewidth=0.5,
                           linestyle='--', zorder=1)
                ax.text(len(candles) + 0.5, lvl, f"{lvl}",
                        color=BRAND["text_color"], fontsize=9, va='center')

    if current_price:
        ax.axhline(current_price, color="#ffeb3b", linewidth=1,
                   linestyle='--', alpha=0.7, zorder=4)
        ax.text(len(candles) + 0.5, current_price, f"{current_price}",
                color="#000", fontsize=10, va='center', weight='bold',
                bbox=dict(facecolor='#ffeb3b', edgecolor='none', pad=2))

    ax.set_title(f"{pair}   •   {timeframe}",
                 color=BRAND["text_color"], fontsize=18, weight='bold',
                 loc='left', pad=15)

    ax.set_xlim(-1, len(candles) + 3)
    ax.tick_params(colors=BRAND["text_color"], labelsize=9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(BRAND["grid_color"])
    ax.spines['bottom'].set_color(BRAND["grid_color"])
    ax.set_xticks([])

    plt.tight_layout()
    temp_path = output_path.replace(".png", "_base.png")
    plt.savefig(temp_path, facecolor=BRAND["bg_color"], dpi=120)
    plt.close()

    add_watermark(temp_path, output_path)
    os.remove(temp_path)
    print(f"✅ Chart saved: {output_path}")
    return output_path


def add_watermark(input_path, output_path):
    base = Image.open(input_path).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    text = BRAND["name"]
    font_size = int(min(w, h) * 0.18)
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", font_size)
        except:
            font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    pos = ((w - text_w) // 2, (h - text_h) // 2)
    alpha = int(255 * BRAND["watermark_opacity"])
    draw.text(pos, text, font=font, fill=(100, 180, 255, alpha))
    combined = Image.alpha_composite(base, overlay)
    combined.convert("RGB").save(output_path, "PNG")