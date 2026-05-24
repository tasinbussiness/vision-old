import cv2
import numpy as np
import re
import easyocr
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from config import ROI, GREEN_HSV, RED_HSV

print("Loading EasyOCR...")
reader = easyocr.Reader(['en'], gpu=False, verbose=False)
print("EasyOCR ready ✅")


# ============================================================
# TIME HELPERS (UTC+06 Bangladesh)
# ============================================================

BD_TZ = timezone(timedelta(hours=6))


def get_bd_time():
    return datetime.now(BD_TZ)


def get_bd_time_str():
    return get_bd_time().strftime("%Y-%m-%d %H:%M:%S UTC+06")


def is_weekend_bd():
    """Sat/Sun BD time check"""
    return get_bd_time().weekday() >= 5


# ============================================================
# QUOTEX FULL NAMES DATABASE
# ============================================================

FOREX_PAIRS = [
    "CAD/JPY", "EUR/CAD", "USD/COP", "USD/ZAR", "AUD/CHF",
    "USD/BRL", "CHF/JPY", "USD/BDT", "EUR/NZD", "GBP/AUD",
    "AUD/CAD", "AUD/USD", "NZD/CAD", "USD/DZD", "USD/INR",
    "USD/PHP", "USD/PKR", "AUD/JPY", "GBP/NZD", "NZD/JPY",
    "USD/MXN", "EUR/AUD", "GBP/CAD", "GBP/CHF", "USD/ARS",
    "USD/NGN", "CAD/CHF", "EUR/CHF", "EUR/GBP", "EUR/JPY",
    "EUR/USD", "GBP/JPY", "NZD/CHF", "USD/CAD", "USD/CHF",
    "USD/EGP", "USD/IDR", "USD/JPY", "NZD/USD", "AUD/NZD",
    "GBP/USD",
]

FOREX_CURRENCIES = set()
for pair in FOREX_PAIRS:
    base, quote = pair.split("/")
    FOREX_CURRENCIES.add(base)
    FOREX_CURRENCIES.add(quote)

STOCK_NAMES = [
    "Pfizer Inc", "Johnson & Johnson", "Boeing Company", "Intel",
    "American Express", "Microsoft", "FACEBOOK INC", "McDonald's",
]

INDEX_NAMES = [
    "S&P/ASX 200", "FTSE China A50 Index", "CAC 40", "FTSE 100",
    "Hong Kong 50", "IBEX 35", "Nikkei 225", "EURO STOXX 50",
]

COMMODITY_NAMES = [
    "Silver", "USCrude", "Gold", "UKBrent",
]

CRYPTO_NAMES = [
    "Cosmos", "Bitcoin Cash", "Polkadot", "Solana", "Toncoin",
    "Trump", "Zcash", "Dash", "Binance Coin", "Chainlink",
    "Litecoin", "Axie Infinity", "Bitcoin", "Ethereum",
    "Ethereum Classic", "Avalanche", "Ripple",
]


# ============================================================
# OTC DETECTION
# ============================================================

def detect_otc(text):
    upper = text.upper()
    cleaned = re.sub(r'[\(\)\[\]\{\}\s\-_/\.]', '', upper)
    otc_patterns = ["OTC", "0TC", "OTG", "QTC", "OIC", "0IC", "OTO", "0TO"]
    for p in otc_patterns:
        if p in cleaned:
            return True
    return False


# ============================================================
# FUZZY MATCH
# ============================================================

def fuzzy_match_name(text, name_list, threshold=0.65):
    if not text or not text.strip():
        return None, 0

    clean_text = re.sub(
        r'[\(\)\[\]\{\}]*\s*(OTC|0TC|OTG|QTC)\s*[\(\)\[\]\{\}]*',
        '', text.upper()
    ).strip()
    clean_text = re.sub(r'\s+', ' ', clean_text)

    if not clean_text:
        return None, 0

    best_match = None
    best_score = 0

    for name in name_list:
        name_upper = name.upper()
        if name_upper in clean_text or clean_text in name_upper:
            score = (
                min(len(name_upper), len(clean_text))
                / max(len(name_upper), len(clean_text))
            )
            if score > best_score:
                best_score = score
                best_match = name

        ratio = SequenceMatcher(None, clean_text, name_upper).ratio()
        if ratio > best_score:
            best_score = ratio
            best_match = name

        text_words = set(clean_text.split())
        name_words = set(name_upper.split())
        if text_words and name_words:
            common = text_words & name_words
            if common:
                word_score = len(common) / max(
                    len(text_words), len(name_words)
                )
                if word_score >= 0.5 and word_score > best_score:
                    best_score = word_score
                    best_match = name

    if best_score >= threshold:
        return best_match, best_score
    return None, best_score


# ============================================================
# FOREX PAIR PARSER
# ============================================================

def parse_forex_pair(text):
    cleaned = re.sub(
        r'[\(\)\[\]\{\}\s\-_/]*(OTC|0TC|OTG|QTC|OIC|0IC)[\(\)\[\]\{\}\s\-_/]*',
        ' ',
        text.upper()
    )
    cleaned = re.sub(r'[^\w/\-\s]', ' ', cleaned).strip()

    if "/" in cleaned:
        parts = [p.strip() for p in cleaned.split("/") if p.strip()]
        if len(parts) >= 2:
            base = re.sub(r'[^A-Z]', '', parts[0])[:3]
            quote = re.sub(r'[^A-Z]', '', parts[1])[:3]
            if base in FOREX_CURRENCIES and quote in FOREX_CURRENCIES:
                pair = f"{base}/{quote}"
                if pair in FOREX_PAIRS:
                    return pair

    if "-" in cleaned:
        parts = [p.strip() for p in cleaned.split("-") if p.strip()]
        if len(parts) >= 2:
            base = re.sub(r'[^A-Z]', '', parts[0])[:3]
            quote = re.sub(r'[^A-Z]', '', parts[1])[:3]
            if base in FOREX_CURRENCIES and quote in FOREX_CURRENCIES:
                pair = f"{base}/{quote}"
                if pair in FOREX_PAIRS:
                    return pair

    if " " in cleaned:
        parts = [p.strip() for p in cleaned.split() if p.strip()]
        if len(parts) >= 2:
            base = re.sub(r'[^A-Z]', '', parts[0])[:3]
            quote = re.sub(r'[^A-Z]', '', parts[1])[:3]
            if base in FOREX_CURRENCIES and quote in FOREX_CURRENCIES:
                pair = f"{base}/{quote}"
                if pair in FOREX_PAIRS:
                    return pair

    no_space = re.sub(r'[^A-Z]', '', cleaned)
    if len(no_space) >= 6:
        base = no_space[:3]
        quote = no_space[3:6]
        if base in FOREX_CURRENCIES and quote in FOREX_CURRENCIES:
            pair = f"{base}/{quote}"
            if pair in FOREX_PAIRS:
                return pair

    found = []
    for i in range(len(no_space) - 2):
        chunk = no_space[i:i + 3]
        if chunk in FOREX_CURRENCIES:
            found.append((i, chunk))

    if len(found) >= 2:
        first = found[0]
        for nxt in found[1:]:
            if nxt[0] >= first[0] + 3:
                pair = f"{first[1]}/{nxt[1]}"
                if pair in FOREX_PAIRS:
                    return pair

    return None


# ============================================================
# IMAGE HELPERS
# ============================================================

def crop_roi(img, roi_ratio):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = roi_ratio
    return img[int(h * y1):int(h * y2), int(w * x1):int(w * x2)]


def read_text(img_crop):
    if img_crop is None or img_crop.size == 0:
        return []
    try:
        result = reader.readtext(img_crop)
        return [(item[1], item[2]) for item in result]
    except Exception as e:
        print(f"OCR error: {e}")
        return []


def read_text_with_box(img_crop):
    if img_crop is None or img_crop.size == 0:
        return []
    try:
        return reader.readtext(img_crop)
    except Exception as e:
        print(f"OCR error: {e}")
        return []


# ============================================================
# PAYOUT % EXTRACTOR (image-based ROI)
# ============================================================

def extract_payout_percentage(img):
    """
    Quotex payout % extractor.
    
    Strategy:
    1. Multiple ROI try kore (pair dropdown niche + top-right panel)
    2. Image 3x upscale kore OCR run (small text er jonno)
    3. "%" symbol optional - OCR jodi miss kore tao number nibo
    4. Range filter: 30-100% (profit bar 19%/81% avoid)
    5. Position-aware: jodi pair area te shudhu 2-digit number pai, 
       oita payout dhore nibo
    """
    h, w = img.shape[:2]

    # ROI list: (y1, y2, x1, x2) ratios + region_type
    candidate_regions = [
        # 1. Orange "93%" pair name er thik niche (TIGHT)
        (0.155, 0.190, 0.103, 0.155, "pair_area"),
        # 2. Pair area wider (catches "CAD/JPY (OTC)" + "93%" together)
        (0.130, 0.215, 0.100, 0.200, "pair_area"),
        # 3. Top-right corner "93%" (right of pair name in trade panel)
        (0.148, 0.185, 0.972, 0.999, "panel"),
        # 4. Top-right panel wider
        (0.140, 0.200, 0.890, 1.000, "panel"),
        # 5. Whole pair dropdown including header
        (0.120, 0.230, 0.095, 0.220, "pair_area"),
    ]

    all_candidates = []

    for y1, y2, x1, x2, region_type in candidate_regions:
        crop = img[int(h * y1):int(h * y2), int(w * x1):int(w * x2)]
        if crop is None or crop.size == 0:
            continue

        # Try original + 3x upscaled version (small text needs zoom)
        crops_to_try = [crop]
        try:
            upscaled = cv2.resize(
                crop, None, fx=3.0, fy=3.0,
                interpolation=cv2.INTER_CUBIC
            )
            crops_to_try.append(upscaled)
        except Exception:
            pass

        for c in crops_to_try:
            texts = read_text(c)
            for text, conf in texts:
                # Skip if it's the pair name itself
                if "/" in text or any(
                    cur in text.upper()
                    for cur in ["CAD", "JPY", "EUR", "USD", "GBP",
                                "AUD", "NZD", "CHF", "OTC"]
                ):
                    # But still check for embedded %
                    pct_match = re.findall(
                        r'(\d{2,3})\s*[%/]', text
                    )
                    for m in pct_match:
                        try:
                            val = int(m)
                            if 30 <= val <= 100:
                                all_candidates.append(
                                    (val, conf, region_type)
                                )
                        except ValueError:
                            continue
                    continue

                # Match with % symbol (preferred)
                with_pct = re.findall(
                    r'([+\-]?\s*\d{1,3})\s*%', text
                )
                for m in with_pct:
                    try:
                        val = int(re.sub(r'[^\d\-+]', '', m))
                        if 30 <= abs(val) <= 100:
                            # Higher weight for % matched
                            all_candidates.append(
                                (abs(val), conf + 0.2, region_type)
                            )
                    except ValueError:
                        continue

                # Fallback: just 2-3 digit number (OCR missed %)
                clean = text.strip()
                num_only = re.findall(r'^\s*(\d{2,3})\s*$', clean)
                for m in num_only:
                    try:
                        val = int(m)
                        if 30 <= val <= 100:
                            # Lower weight for no %
                            all_candidates.append(
                                (val, conf * 0.7, region_type)
                            )
                    except ValueError:
                        continue

                # Also try: number followed by ANY symbol (e.g., "93%" -> "93°")
                num_sym = re.findall(r'(\d{2,3})\s*[%°*]', text)
                for m in num_sym:
                    try:
                        val = int(m)
                        if 30 <= val <= 100:
                            all_candidates.append(
                                (val, conf, region_type)
                            )
                    except ValueError:
                        continue

    if not all_candidates:
        return None, 0

    # Sort by confidence (highest first)
    all_candidates.sort(key=lambda x: -x[1])
    best_val, best_conf, _ = all_candidates[0]
    # Cap confidence at 1.0
    return best_val, round(min(best_conf, 1.0), 2)


# ============================================================
# MAIN PAIR NAME EXTRACTOR
# ============================================================

def extract_pair_name(img):
    crop = crop_roi(img, ROI["pair_name"])
    texts = read_text(crop)

    h, w = img.shape[:2]
    wider_crop = img[
        int(h * 0.10):int(h * 0.25),
        int(w * 0.08):int(w * 0.32)
    ]
    wider_texts = read_text(wider_crop)

    all_texts = texts + wider_texts
    if not all_texts:
        return "UNKNOWN", 0.2

    combined_text = " ".join([t[0] for t in all_texts])
    avg_conf = sum([t[1] for t in all_texts]) / len(all_texts)

    has_otc_in_image = detect_otc(combined_text)
    if not has_otc_in_image:
        for text, _ in all_texts:
            if detect_otc(text):
                has_otc_in_image = True
                break

    # FOREX
    forex_pair = parse_forex_pair(combined_text)
    if not forex_pair:
        for text, _ in all_texts:
            forex_pair = parse_forex_pair(text)
            if forex_pair:
                break

    if forex_pair:
        if has_otc_in_image:
            return f"{forex_pair} (OTC)", round(avg_conf, 2)
        return forex_pair, round(avg_conf, 2)

    # STOCKS
    stock_match, stock_score = fuzzy_match_name(
        combined_text, STOCK_NAMES, threshold=0.65
    )
    if not stock_match:
        for text, _ in all_texts:
            m, s = fuzzy_match_name(text, STOCK_NAMES, threshold=0.65)
            if m and s > stock_score:
                stock_match = m
                stock_score = s

    # INDICES
    index_match, index_score = fuzzy_match_name(
        combined_text, INDEX_NAMES, threshold=0.6
    )
    if not index_match:
        for text, _ in all_texts:
            m, s = fuzzy_match_name(text, INDEX_NAMES, threshold=0.6)
            if m and s > index_score:
                index_match = m
                index_score = s

    # COMMODITIES
    commodity_match, commodity_score = fuzzy_match_name(
        combined_text, COMMODITY_NAMES, threshold=0.7
    )
    if not commodity_match:
        for text, _ in all_texts:
            m, s = fuzzy_match_name(text, COMMODITY_NAMES, threshold=0.7)
            if m and s > commodity_score:
                commodity_match = m
                commodity_score = s

    # CRYPTO
    crypto_match, crypto_score = fuzzy_match_name(
        combined_text, CRYPTO_NAMES, threshold=0.65
    )
    if not crypto_match:
        for text, _ in all_texts:
            m, s = fuzzy_match_name(text, CRYPTO_NAMES, threshold=0.65)
            if m and s > crypto_score:
                crypto_match = m
                crypto_score = s

    candidates = []
    if stock_match:
        candidates.append((f"{stock_match} (OTC)", stock_score, "stock"))
    if index_match:
        candidates.append((index_match, index_score, "index"))
    if commodity_match:
        name = (
            f"{commodity_match} (OTC)"
            if has_otc_in_image else commodity_match
        )
        candidates.append((name, commodity_score, "commodity"))
    if crypto_match:
        name = (
            f"{crypto_match} (OTC)"
            if has_otc_in_image else crypto_match
        )
        candidates.append((name, crypto_score, "crypto"))

    if candidates:
        candidates.sort(key=lambda x: -x[1])
        winner = candidates[0]
        return winner[0], round(winner[1] * avg_conf, 2)

    return "UNKNOWN", 0.2


# ============================================================
# TIMEFRAME / PRICE / CANDLES
# ============================================================

def extract_timeframe(img):
    crop = crop_roi(img, ROI["timeframe"])
    for text, conf in read_text(crop):
        clean = text.lower().strip().replace(" ", "")
        if re.match(r'^\d+[smh]$', clean):
            return clean, conf
    return "1m", 0.3


def detect_live_price(img):
    h, w = img.shape[:2]
    crop = img[
        int(h * 0.40):int(h * 0.65),
        int(w * 0.83):int(w * 0.89)
    ]
    if crop is None or crop.size == 0:
        return None
    candidates = []
    for bbox, text, conf in read_text_with_box(crop):
        clean = text.replace(",", "").replace(" ", "").strip()
        if re.match(r'^\d+\.\d+$', clean):
            try:
                price = float(clean)
                if 1 < price < 1000000:
                    candidates.append((price, conf))
            except ValueError:
                continue
    if candidates:
        candidates.sort(key=lambda x: -x[1])
        return candidates[0][0]
    return None


def extract_price_axis(img):
    crop = crop_roi(img, ROI["current_price"])
    h_img = img.shape[0]
    y_offset = int(h_img * ROI["current_price"][1])
    if crop is None or crop.size == 0:
        return [], None
    labels = []
    for bbox, text, conf in read_text_with_box(crop):
        clean = text.replace(",", "").replace(" ", "").strip()
        if not re.match(r'^\d+\.\d+$', clean):
            continue
        try:
            price = float(clean)
            if price < 1 or price > 1000000:
                continue
            cy = int((bbox[0][1] + bbox[2][1]) / 2) + y_offset
            labels.append((price, cy, conf))
        except ValueError:
            continue
    if not labels:
        return [], None
    labels.sort(key=lambda x: x[1])
    current_price = detect_live_price(img)
    if current_price is None:
        current_price = labels[len(labels) // 2][0]
    return [(p, y) for p, y, _ in labels], current_price


def pixel_to_price(y_pixel, price_labels):
    if len(price_labels) < 2:
        return None
    top_price, top_y = price_labels[0]
    bot_price, bot_y = price_labels[-1]
    if bot_y == top_y:
        return top_price
    return top_price + (
        (y_pixel - top_y)
        * (bot_price - top_price)
        / (bot_y - top_y)
    )


def detect_candles(img, price_labels):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = ROI["chart_area"]
    cx1, cy1 = int(w * x1), int(h * y1)
    cx2, cy2 = int(w * x2), int(h * y2)
    chart = img[cy1:cy2, cx1:cx2]
    chart_h, chart_w = chart.shape[:2]
    chart = chart[:, :int(chart_w * 0.98)]

    hsv = cv2.cvtColor(chart, cv2.COLOR_BGR2HSV)
    green_mask = cv2.inRange(
        hsv,
        np.array(GREEN_HSV["low"]),
        np.array(GREEN_HSV["high"])
    )
    red_mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    for r in RED_HSV:
        red_mask = red_mask | cv2.inRange(
            hsv,
            np.array(r["low"]),
            np.array(r["high"])
        )

    combined = green_mask | red_mask
    col_sum = combined.sum(axis=0)

    candles = []
    in_candle = False
    start = 0
    threshold = 5

    for x in range(len(col_sum)):
        if col_sum[x] > threshold and not in_candle:
            in_candle = True
            start = x
        elif col_sum[x] <= threshold and in_candle:
            in_candle = False
            end = x
            if end - start >= 2:
                candles.append((start, end))

    if in_candle:
        candles.append((start, len(col_sum)))

    candle_data = []
    for idx, (sx, ex) in enumerate(candles):
        col_slice = combined[:, sx:ex]
        green_slice = green_mask[:, sx:ex]
        red_slice = red_mask[:, sx:ex]

        rows_with_data = np.where(col_slice.any(axis=1))[0]
        if len(rows_with_data) == 0:
            continue

        high_y_local = rows_with_data[0]
        low_y_local = rows_with_data[-1]

        green_count = green_slice.sum()
        red_count = red_slice.sum()
        color = "bullish" if green_count > red_count else "bearish"

        col_widths = col_slice.sum(axis=1)
        max_width = col_widths.max() if len(col_widths) else 0
        body_threshold = max_width * 0.7
        body_rows = np.where(col_widths >= body_threshold)[0]

        if len(body_rows) > 0:
            body_top_local = body_rows[0]
            body_bot_local = body_rows[-1]
        else:
            body_top_local = high_y_local
            body_bot_local = low_y_local

        high_y = high_y_local + cy1
        low_y = low_y_local + cy1
        body_top_y = body_top_local + cy1
        body_bot_y = body_bot_local + cy1

        high = pixel_to_price(high_y, price_labels)
        low = pixel_to_price(low_y, price_labels)
        body_top_price = pixel_to_price(body_top_y, price_labels)
        body_bot_price = pixel_to_price(body_bot_y, price_labels)

        if None in (high, low, body_top_price, body_bot_price):
            continue

        if color == "bullish":
            open_p = body_bot_price
            close_p = body_top_price
        else:
            open_p = body_top_price
            close_p = body_bot_price

        body_size = abs(close_p - open_p)
        full_range = high - low if high > low else abs(high - low)
        upper_wick = high - max(open_p, close_p)
        lower_wick = min(open_p, close_p) - low

        candle_data.append({
            "index": idx,
            "x_center": (sx + ex) // 2 + cx1,
            "open": round(open_p, 5),
            "high": round(high, 5),
            "low": round(low, 5),
            "close": round(close_p, 5),
            "color": color,
            "body_size": round(body_size, 5),
            "full_range": round(full_range, 5),
            "upper_wick": round(max(upper_wick, 0), 5),
            "lower_wick": round(max(lower_wick, 0), 5),
        })

    return candle_data


def analyze_structure(candles):
    if len(candles) < 5:
        return {
            "trend_direction": "unknown",
            "trend_strength": 0,
            "market_type": "insufficient_data",
            "momentum": "neutral",
            "volatility_level": "low"
        }

    closes = [c["close"] for c in candles]
    last_n = closes[-20:] if len(closes) >= 20 else closes
    x = np.arange(len(last_n))
    slope, _ = np.polyfit(x, last_n, 1)

    price_range = max(last_n) - min(last_n)
    norm_slope = slope / (price_range + 1e-9)

    if norm_slope > 0.02:
        trend, market = "up", "uptrend"
    elif norm_slope < -0.02:
        trend, market = "down", "downtrend"
    else:
        trend, market = "sideways", "sideways"

    last5 = candles[-5:]
    bulls = sum(1 for c in last5 if c["color"] == "bullish")

    if bulls >= 4:
        momentum = "strong_bullish"
    elif bulls == 3:
        momentum = "weak_bullish"
    elif bulls == 2:
        momentum = "weak_bearish"
    else:
        momentum = "strong_bearish"

    ranges = [c["full_range"] for c in candles[-10:]]
    avg_range = sum(ranges) / len(ranges) if ranges else 0
    overall_avg = (
        sum(c["full_range"] for c in candles) / len(candles)
    )

    if avg_range > overall_avg * 1.5:
        vol = "high"
    elif avg_range < overall_avg * 0.5:
        vol = "low"
    else:
        vol = "medium"

    return {
        "trend_direction": trend,
        "trend_strength": round(min(abs(norm_slope) * 10, 1.0), 2),
        "market_type": market,
        "momentum": momentum,
        "volatility_level": vol
    }


def detect_patterns(candles):
    gap_up = False
    gap_down = False
    doji_count = 0
    spike_count = 0
    invalid_count = 0

    if len(candles) >= 2:
        for i in range(1, len(candles)):
            if candles[i]["low"] > candles[i - 1]["high"]:
                gap_up = True
            if candles[i]["high"] < candles[i - 1]["low"]:
                gap_down = True

    avg_range = (
        sum(c["full_range"] for c in candles)
        / max(len(candles), 1)
    )

    for c in candles:
        if (
            c["full_range"] > 0
            and c["body_size"] / c["full_range"] < 0.1
        ):
            doji_count += 1
        if c["full_range"] > avg_range * 2.5:
            spike_count += 1
        if c["high"] < c["low"] or c["body_size"] < 0:
            invalid_count += 1

    max_bull = max_bear = 0
    cur_bull = cur_bear = 0
    for c in candles:
        if c["color"] == "bullish":
            cur_bull += 1
            cur_bear = 0
            max_bull = max(max_bull, cur_bull)
        else:
            cur_bear += 1
            cur_bull = 0
            max_bear = max(max_bear, cur_bear)

    return {
        "gap_up": gap_up,
        "gap_down": gap_down,
        "doji_present": doji_count > 0,
        "spike_present": spike_count > 0,
        "long_wick_present": any(
            (c["upper_wick"] + c["lower_wick"]) > c["body_size"] * 2
            for c in candles
            if c["body_size"] > 0
        ),
        "invalid_candles_count": invalid_count,
        "consecutive_bullish_max": max_bull,
        "consecutive_bearish_max": max_bear
    }


# ============================================================
# MAIN ANALYZE FUNCTION
# ============================================================

def analyze(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot read: {image_path}")

    bd_time = get_bd_time()
    bd_time_str = get_bd_time_str()
    weekend_flag = is_weekend_bd()

    pair, pair_conf = extract_pair_name(img)
    timeframe, tf_conf = extract_timeframe(img)
    payout_pct, payout_conf = extract_payout_percentage(img)
    price_labels, current_price = extract_price_axis(img)
    candles = detect_candles(img, price_labels)
    structure = analyze_structure(candles)
    patterns = detect_patterns(candles)
    current_candle = candles[-1] if candles else None

    is_otc_pair = "OTC" in pair.upper()
    market_session = "OTC Market" if is_otc_pair else "Real Market"

    asset_category = "unknown"
    pair_clean = pair.replace(" (OTC)", "").strip()
    if pair_clean in FOREX_PAIRS:
        asset_category = "forex"
    elif pair_clean in STOCK_NAMES:
        asset_category = "stock"
    elif pair_clean in INDEX_NAMES:
        asset_category = "index"
    elif pair_clean in COMMODITY_NAMES:
        asset_category = "commodity"
    elif pair_clean in CRYPTO_NAMES:
        asset_category = "crypto"

    market_display = pair

    price_step = 0.05
    if len(price_labels) >= 2:
        diffs = [
            abs(price_labels[i][0] - price_labels[i + 1][0])
            for i in range(len(price_labels) - 1)
        ]
        diffs = [d for d in diffs if d > 0]
        if diffs:
            price_step = min(diffs)

    if price_step <= 0:
        price_step = 0.05

    return {
        "meta": {
            "platform": "quotex",
            "theme": "dark",
            "pair_name": pair,
            "market_display": market_display,
            "payout_percentage": payout_pct,
            "asset_category": asset_category,
            "is_otc": is_otc_pair,
            "market_session": market_session,
            "timeframe": timeframe,
            "current_price": (
                round(current_price, 5) if current_price else None
            ),
            "price_step": round(price_step, 5),
            "analysis_time_bd": bd_time_str,
            "analysis_time_iso": bd_time.isoformat(),
            "timezone": "UTC+06 (Bangladesh)",
            "day_of_week": bd_time.strftime("%A"),
            "is_weekend": weekend_flag,
        },
        "axis": {
            "y_axis_labels": [p[0] for p in price_labels],
            "price_min_visible": (
                min([p[0] for p in price_labels])
                if price_labels else None
            ),
            "price_max_visible": (
                max([p[0] for p in price_labels])
                if price_labels else None
            ),
        },
        "candles": candles,
        "current_candle": current_candle,
        "chart_structure": structure,
        "patterns": patterns,
        "quality": {
            "ocr_confidence": round((pair_conf + tf_conf) / 2, 2),
            "payout_confidence": payout_conf,
            "candle_detection_confidence": (
                0.85 if len(candles) > 10 else 0.5
            ),
            "total_candles": len(candles),
        },
        "reconstruction": {
            "pair_name": pair,
            "market_display": market_display,
            "payout_percentage": payout_pct,
            "asset_category": asset_category,
            "is_otc": is_otc_pair,
            "timeframe": timeframe,
            "price_step": round(price_step, 5),
            "round_levels": [p[0] for p in price_labels],
            "candles_compact": [
                [c["open"], c["high"], c["low"], c["close"], c["color"]]
                for c in candles
            ],
            "current_price": (
                round(current_price, 5) if current_price else None
            ),
            "analysis_time_bd": bd_time_str,
        }
    }
