import requests
import time
import json

# ----------------- CONFIG -----------------
TOKEN = "8755140489:AAFfvsvDYA6UlKc0Xgw2tjFrF16iWcRtD_c"
CHAT_ID = "7678212227"
HEADERS = {"User-Agent": "Mozilla/5.0"}
CHAINS = ["solana", "ethereum", "bsc"]
PUMPFUN_URL = "https://frontend-api.pump.fun/coins"
SEEN_FILE = "seen_tokens.json"
# -----------------------------------------

# Load seen tokens from file
def load_seen():
    try:
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    except:
        return set()

# Save seen tokens to file
def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)

seen_pairs = load_seen()

# Telegram message sender
def send(msg):
    try:
        requests.get(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            params={
                "chat_id": CHAT_ID,
                "text": msg,
                "disable_web_page_preview": True
            },
            timeout=5
        )
    except Exception as e:
        print("Telegram send error:", e)

# Scan Dexscreener for all chains
def scan_dex():
    global seen_pairs
    while True:
        for chain in CHAINS:
            url = f"https://api.dexscreener.com/latest/dex/search/?q={chain}"
            try:
                r = requests.get(url, headers=HEADERS, timeout=10)
                r.raise_for_status()
            except Exception as e:
                print(f"API request error ({chain}):", e)
                continue

            data = r.json()
            pairs = data.get("pairs", [])
            print(f"Scanning {chain} - found {len(pairs)} pairs")

            for pair in pairs:
                address = pair.get("pairAddress")
                if not address or address in seen_pairs:
                    continue

                seen_pairs.add(address)
                save_seen(seen_pairs)

                name = pair.get("baseToken", {}).get("name", "Unknown")
                symbol = pair.get("baseToken", {}).get("symbol", "UNK")
                liquidity = pair.get("liquidity", {}).get("usd", 0)
                volume = pair.get("volume", {}).get("h24", 0)
                buys = pair.get("txns", {}).get("h24", {}).get("buys", 0)
                sells = pair.get("txns", {}).get("h24", {}).get("sells", 0)
                created = pair.get("pairCreatedAt", int(time.time()*1000))
                age = (time.time()*1000 - created) / 60000

                msg = f"""
🚀 NEW TOKEN ALERT

{name} ({symbol})
Chain: {chain.upper()}

💧 Liquidity: ${liquidity:,.0f}
📊 Volume: ${volume:,.0f}

🟢 Buys: {buys}
🔴 Sells: {sells}

⏱ Age: {int(age)} min

{pair.get("url", "No URL available")}
"""
                send(msg)
                print(f"DEX alert sent for {name} ({symbol}) on {chain.upper()}")
        time.sleep(20)

# Scan Pump.fun for early launch tokens
def scan_pumpfun():
    global seen_pairs
    while True:
        try:
            r = requests.get(PUMPFUN_URL, headers=HEADERS, timeout=10)
            if r.status_code != 200:
                time.sleep(10)
                continue
            coins = r.json()
            print(f"Scanning Pump.fun - found {len(coins)} coins")
            for coin in coins[:50]:
                addr = coin.get("mint")
                if not addr or addr in seen_pairs:
                    continue

                seen_pairs.add(addr)
                save_seen(seen_pairs)

                name = coin.get("name", "Unknown")
                symbol = coin.get("symbol", "UNK")
                mc = coin.get("market_cap", 0)
                vol = coin.get("volume_24h", 0)

                msg = f"""
🔥 EARLY PUMPFUN ALERT

{name} ({symbol})

Market Cap: ${mc:,.0f}
Volume: ${vol:,.0f}

https://pump.fun/{addr}
"""
                send(msg)
                print(f"PUMPFUN alert sent for {name} ({symbol})")
        except Exception as e:
            print("Pumpfun error:", e)
        time.sleep(12)

# ----------------- RUN BOT -----------------
print("Multi-chain sniper bot started (all alerts + Pump.fun)")

import threading
threading.Thread(target=scan_dex).start()
threading.Thread(target=scan_pumpfun).start()

while True:
    time.sleep(60)