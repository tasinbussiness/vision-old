import json
import os
import sys
from analyzer import analyze
from renderer import render_chart
from config import OUTPUT_DIR


def process(image_path):
    print(f"\n🔍 Analyzing: {image_path}")
    print("=" * 50)

    result = analyze(image_path)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    json_path = os.path.join(OUTPUT_DIR, "analysis.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    meta = result['meta']

    # Pair name (with OTC if applicable)
    print(f"📊 Pair: {meta['pair_name']}")

    # Payout % - alada line
    if meta.get('payout_percentage') is not None:
        print(f"💵 Payout: {meta['payout_percentage']}%")

    print(f"🔖 Session: {meta['market_session']}")
    print(f"⏱  Timeframe: {meta['timeframe']}")
    print(f"💰 Current Price: {meta['current_price']}")

    # BD Time (UTC+06)
    print(f"🕐 Time: {meta['analysis_time_bd']}")
    print(f"📅 Day: {meta['day_of_week']}")

    # Chart structure
    print(f"📈 Trend: {result['chart_structure']['trend_direction']}")
    print(f"💪 Momentum: {result['chart_structure']['momentum']}")
    print(f"🌊 Volatility: {result['chart_structure']['volatility_level']}")
    print(f"🕯  Candles detected: {result['quality']['total_candles']}")

    chart_path = os.path.join(OUTPUT_DIR, "signal_chart.png")
    render_chart(result, chart_path)

    print("=" * 50)
    print("🎉 Done!\n")

    return result


def run_api():
    from fastapi import FastAPI, UploadFile, File
    from fastapi.responses import FileResponse, JSONResponse
    import uvicorn
    import shutil

    app = FastAPI(title="Struggle AI")

    @app.get("/")
    def home():
        return {"name": "Struggle AI", "status": "running"}

    @app.post("/analyze")
    async def api_analyze(file: UploadFile = File(...)):
        path = f"samples/{file.filename}"
        os.makedirs("samples", exist_ok=True)
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        result = analyze(path)
        return JSONResponse(result)

    @app.post("/signal-image")
    async def api_signal(file: UploadFile = File(...)):
        path = f"samples/{file.filename}"
        os.makedirs("samples", exist_ok=True)
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        result = analyze(path)
        chart = os.path.join(OUTPUT_DIR, "signal_chart.png")
        render_chart(result, chart)
        return FileResponse(chart, media_type="image/png")

    print("🚀 Struggle AI API: http://localhost:8000")
    print("📖 Docs: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main.py <image_path>")
        print("  python main.py --api")
        sys.exit(1)

    if sys.argv[1] == "--api":
        run_api()
    else:
        process(sys.argv[1])
