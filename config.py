# config.py
# Quotex Desktop Dark Theme Configuration - TUNED

ROI = {
    "pair_name":     (0.10, 0.13, 0.20, 0.20),
    "timeframe":     (0.09, 0.83, 0.13, 0.89),
    "current_price": (0.83, 0.13, 0.87, 0.95),
    "chart_area":    (0.10, 0.13, 0.83, 0.93),
    "time_axis":     (0.10, 0.95, 0.83, 0.99),
    "live_price_box": (0.83, 0.45, 0.88, 0.60),
}

GREEN_HSV = {
    "low":  (40, 60, 60),
    "high": (90, 255, 255),
}

RED_HSV = [
    {"low": (0, 60, 60),    "high": (12, 255, 255)},
    {"low": (160, 60, 60),  "high": (180, 255, 255)},
]

BRAND = {
    "name": "Struggle AI",
    "watermark_opacity": 0.08,
    "bg_color": "#0a0e1a",
    "bullish_color": "#26a69a",
    "bearish_color": "#ef5350",
    "text_color": "#e0e0e0",
    "grid_color": "#1a1f2e",
}

OUTPUT_DIR = "outputs"