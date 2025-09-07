import os
from datetime import datetime
from flask import Flask, jsonify, render_template_string
import pandas as pd
import requests
from ta.momentum import RSIIndicator
from ta.trend import EMAIndicator, MACD

app = Flask(__name__)

def fetch_klines(symbol: str = "EURUSDT", interval: str = "1m", limit: int = 120) -> pd.DataFrame:
    """Fetch recent candles from Binance public API and return a DataFrame with a 'close' column."""
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    cols = ['open_time','open','high','low','close','volume','close_time','qav','num_trades','taker_base','taker_quote','ignore']
    df = pd.DataFrame(data, columns=cols)
    df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
    df['close'] = df['close'].astype(float)
    return df

def get_signal(symbol: str = "EURUSDT", interval: str = "1m") -> dict:
    df = fetch_klines(symbol=symbol, interval=interval, limit=200)
    # Indicators
    rsi = RSIIndicator(close=df['close'], window=14).rsi()
    ema_fast = EMAIndicator(close=df['close'], window=9).ema_indicator()
    ema_slow = EMAIndicator(close=df['close'], window=21).ema_indicator()
    macd = MACD(close=df['close'])
    macd_line = macd.macd()
    macd_signal = macd.macd_signal()

    latest = {
        'rsi': float(rsi.iloc[-1]),
        'ema_fast': float(ema_fast.iloc[-1]),
        'ema_slow': float(ema_slow.iloc[-1]),
        'macd': float(macd_line.iloc[-1]),
        'macd_signal': float(macd_signal.iloc[-1]),
        'price': float(df['close'].iloc[-1]),
        'time': df['open_time'].iloc[-1].isoformat()
    }

    score = 0
    rules = {}

    # RSI rule
    if latest['rsi'] < 30:
        score += 1
        rules['rsi_rule'] = 'CALL (oversold)'
    elif latest['rsi'] > 70:
        score -= 1
        rules['rsi_rule'] = 'PUT (overbought)'
    else:
        rules['rsi_rule'] = 'Neutral'

    # EMA crossover rule
    if latest['ema_fast'] > latest['ema_slow']:
        score += 1
        rules['ema_rule'] = 'CALL (fast>slow)'
    elif latest['ema_fast'] < latest['ema_slow']:
        score -= 1
        rules['ema_rule'] = 'PUT (fast<slow)'
    else:
        rules['ema_rule'] = 'Neutral'

    # MACD rule
    if latest['macd'] > latest['macd_signal']:
        score += 1
        rules['macd_rule'] = 'CALL (macd>signal)'
    elif latest['macd'] < latest['macd_signal']:
        score -= 1
        rules['macd_rule'] = 'PUT (macd<signal)'
    else:
        rules['macd_rule'] = 'Neutral'

    if score >= 2:
        decision = 'CALL'
    elif score <= -2:
        decision = 'PUT'
    else:
        decision = 'NO_TRADE'

    return {
        'symbol': symbol,
        'interval': interval,
        'decision': decision,
        'score': score,
        'latest': latest,
        'rules': rules,
        'generated_at': datetime.utcnow().isoformat() + 'Z'
    }

TEMPLATE = """
<!doctype html>
<html lang="ar" dir="rtl">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta http-equiv="refresh" content="15" />
    <title>إشارات الخيارات الثنائية - Quotex Signals</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif; margin: 24px; background: #0b0f14; color: #e6eef6; }
      .card { max-width: 780px; margin: 0 auto; background: #111826; padding: 24px; border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.25); }
      h1 { margin-top: 0; font-size: 1.6rem; }
      .signal { font-size: 2rem; font-weight: 800; padding: 12px 16px; border-radius: 12px; display: inline-block; }
      .CALL { background: rgba(16,185,129,0.15); color: #34d399; }
      .PUT { background: rgba(239,68,68,0.15); color: #f87171; }
      .NO_TRADE { background: rgba(107,114,128,0.15); color: #9ca3af; }
      .row { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 12px; margin-top: 12px; }
      .box { background: #0d1420; padding: 12px; border-radius: 10px; }
      code { background: #0d1420; padding: 2px 6px; border-radius: 6px; }
      a { color: #60a5fa; }
      footer { margin-top: 18px; font-size: 0.9rem; color: #93a4b8; }
    </style>
  </head>
  <body>
    <div class="card">
      <h1>📊 إشارات الخيارات الثنائية (تجريبية)</h1>
      <div class="signal {{ decision }}">{{ decision }}</div>
      <p>الرمز: <b>{{ symbol }}</b> — الإطار الزمني: <b>{{ interval }}</b> — السعر الحالي: <b>{{ price }}</b></p>
      <div class="row">
        <div class="box">RSI: <b>{{ rsi }}</b> · قاعدة: {{ rsi_rule }}</div>
        <div class="box">EMA9/EMA21: <b>{{ ema_fast }}</b> / <b>{{ ema_slow }}</b> · قاعدة: {{ ema_rule }}</div>
        <div class="box">MACD: <b>{{ macd }}</b> · Signal: <b>{{ macd_signal }}</b> · قاعدة: {{ macd_rule }}</div>
        <div class="box">درجة الثقة (Score): <b>{{ score }}</b></div>
      </div>
      <footer>
        آخر تحديث: {{ time }} — يتم التحديث تلقائيًا كل 15 ثانية.<br/>
        واجهة برمجية: <code><a href="/api/signal" target="_blank">/api/signal</a></code>
      </footer>
    </div>
  </body>
</html>
"""

@app.route("/")
def index():
    info = get_signal(symbol=os.environ.get("SYMBOL", "EURUSDT"), interval=os.environ.get("INTERVAL", "1m"))
    return render_template_string(
        TEMPLATE,
        decision=info['decision'],
        symbol=info['symbol'],
        interval=info['interval'],
        price=f"{info['latest']['price']:.5f}",
        rsi=f"{info['latest']['rsi']:.2f}",
        ema_fast=f"{info['latest']['ema_fast']:.5f}",
        ema_slow=f"{info['latest']['ema_slow']:.5f}",
        macd=f"{info['latest']['macd']:.5f}",
        macd_signal=f"{info['latest']['macd_signal']:.5f}",
        rsi_rule=info['rules']['rsi_rule'],
        ema_rule=info['rules']['ema_rule'],
        macd_rule=info['rules']['macd_rule'],
        score=info['score'],
        time=info['latest']['time']
    )

@app.route("/api/signal")
def api_signal():
    info = get_signal(symbol=os.environ.get("SYMBOL", "EURUSDT"), interval=os.environ.get("INTERVAL", "1m"))
    return jsonify(info)

if __name__ == "__main__":
    # Railway provides a PORT env var
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)