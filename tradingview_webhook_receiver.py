# tradingview_webhook_receiver.py
from flask import Flask, request, jsonify
import json, os, datetime, re

app = Flask(__name__)

OPTIONS_FILE = "options_signal.json"
FUTURES_FILE = "futures_signal.json"

# Symbol mapping (short names → full Fyers names)
SYMBOL_MAP = {
    "NIFTY": "NSE:NIFTY50-INDEX",
    "BANKNIFTY": "NSE:NIFTYBANK-INDEX",
    "SENSEX": "BSE:SENSEX-INDEX",
    "RELIANCE": "NSE:RELIANCE-EQ",
    "SBIN": "NSE:SBIN-EQ",
    "BAJFINANCE": "NSE:BAJFINANCE-EQ",
    "TCS": "NSE:TCS-EQ",
    "TATAMOTORS": "NSE:TATAMOTORS-EQ"
}


def save_signal(file, signal):
    """Save only the latest signal as a dict (not a list)."""
    try:
        with open(file, "w") as f:
            json.dump(signal, f, indent=2)
        #print(f"✅ Saved {file} with {signal}")
    except Exception as e:
        print(f"❌ Error saving {file}: {e}")



@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        raw_data = request.get_data(as_text=True).strip()
        print(f"📩 Received raw alert: {raw_data}")

        # Normalize text (remove non-letters, uppercase everything)
        clean = re.sub(r"[^A-Za-z]", " ", raw_data).upper().split()

        # Detect side (BUY/SELL even if stuck with other letters, e.g. BUYPIN)
        side = None
        for word in clean:
            if "BUY" in word:
                side = "BUY"
                break
            elif "SELL" in word:
                side = "SELL"
                break
        if not side:
            return jsonify({"status": "error", "message": "No BUY/SELL found"}), 400


        # Detect symbol (anywhere in the message)
        name = None
        for word in clean:
            if word in SYMBOL_MAP:
                name = word
                break

        # Handle combined text like "BUYRELIANCE" or "SELLTCS"
        if not name:
            for key in SYMBOL_MAP:
                for word in clean:
                    if key in word:  # partial match inside a word
                        name = key
                        break
                if name:
                    break

        if not name:
            print("⚠️ Unknown symbol in alert")
            return jsonify({"status": "error", "message": "Unknown symbol"}), 400

        symbol = SYMBOL_MAP[name]
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        signal = {"symbol": symbol, "type": side, "time": timestamp}

        # Save in correct JSON
        if name in ["NIFTY", "BANKNIFTY", "SENSEX"]:
            save_signal(OPTIONS_FILE, signal)
            print(f"✅ Saved OPTIONS signal → {signal}")
        else:
            save_signal(FUTURES_FILE, signal)
            print(f"✅ Saved FUTURES signal → {signal}")

        return jsonify({"status": "ok", "signal": signal}), 200

    except Exception as e:
        print("❌ Error:", str(e))
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
