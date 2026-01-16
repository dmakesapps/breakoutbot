# fetch.py

import time
import requests
import yfinance as yf
from datetime import datetime, timedelta

import config
from utils import log


# ═══════════════════════════════════════════════════════════════
# BINANCE (CRYPTOCURRENCY)
# ═══════════════════════════════════════════════════════════════

BINANCE_BASE_URL = "https://api.binance.us/api/v3"


def _get_binance_symbols():
    """Get all USDT trading pairs from Binance."""
    url = f"{BINANCE_BASE_URL}/exchangeInfo"
    response = requests.get(url, timeout=30)
    
    if response.status_code != 200:
        raise Exception(f"Binance exchangeInfo error: {response.status_code}")
    
    data = response.json()
    
    # Filter for USDT pairs that are actively trading
    symbols = [
        s["symbol"] for s in data["symbols"]
        if s["quoteAsset"] == "USDT" 
        and s["status"] == "TRADING"
        and s["symbol"].endswith("USDT")
    ]
    
    return symbols


def _get_binance_tickers():
    """Get 24h ticker data for all symbols."""
    url = f"{BINANCE_BASE_URL}/ticker/24hr"
    response = requests.get(url, timeout=30)
    
    if response.status_code != 200:
        raise Exception(f"Binance ticker error: {response.status_code}")
    
    return {t["symbol"]: t for t in response.json()}


def _get_binance_klines(symbol, interval="1d", limit=1000):
    """Get historical klines (candlesticks) for ATH/ATL calculation."""
    url = f"{BINANCE_BASE_URL}/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit,
    }
    
    response = requests.get(url, params=params, timeout=30)
    
    if response.status_code != 200:
        return None
    
    return response.json()


def fetch_crypto(cached_ath_atl=None):
    """
    Fetch crypto assets from Binance.
    Returns list of dicts with price, ATH, ATL, volume data.
    """
    log("Fetching crypto data from Binance...")
    
    # Get all USDT trading pairs
    symbols = _get_binance_symbols()
    log(f"   Found {len(symbols):,} USDT pairs")
    
    # Get current 24h tickers
    tickers = _get_binance_tickers()
    
    cached_ath_atl = cached_ath_atl or {}
    all_coins = []
    
    # Limit to top coins by volume for speed
    usdt_tickers = [
        (sym, tickers[sym]) for sym in symbols 
        if sym in tickers and float(tickers[sym].get("quoteVolume", 0)) > 0
    ]
    usdt_tickers.sort(key=lambda x: float(x[1]["quoteVolume"]), reverse=True)
    top_symbols = usdt_tickers[:config.CRYPTO_TOP_N]
    
    log(f"   Processing top {len(top_symbols):,} by volume...")
    
    for i, (symbol, ticker) in enumerate(top_symbols):
        try:
            current_price = float(ticker["lastPrice"])
            volume_24h = float(ticker["quoteVolume"])  # Already in USDT
            price_change_24h = float(ticker.get("priceChangePercent", 0))
            
            base_asset = symbol.replace("USDT", "")
            
            # Check cache first
            if symbol in cached_ath_atl:
                cache = cached_ath_atl[symbol]
                ath = cache.get("ath", current_price)
                atl = cache.get("atl", current_price)
            else:
                # Fetch historical data to calculate ATH/ATL
                klines = _get_binance_klines(symbol)
                
                if klines and len(klines) > 20:
                    highs = [float(k[2]) for k in klines]  # High price
                    lows = [float(k[3]) for k in klines]   # Low price
                    ath = max(highs)
                    atl = min(lows)
                else:
                    ath = current_price
                    atl = current_price
            
            # Update ATH/ATL if current price breaks through
            if current_price > ath:
                ath = current_price
            if current_price < atl:
                atl = current_price
            
            # Get recent bars for momentum analysis
            bars = None
            if symbol not in cached_ath_atl:
                klines = _get_binance_klines(symbol, limit=30)
                if klines:
                    bars = [
                        {
                            "h": float(k[2]),
                            "l": float(k[3]),
                            "c": float(k[4]),
                            "v": float(k[5]),
                        }
                        for k in klines
                    ]
            
            all_coins.append({
                "symbol": base_asset,
                "name": base_asset,
                "asset_class": "crypto",
                "current_price": current_price,
                "ath": ath,
                "ath_date": None,
                "atl": atl,
                "atl_date": None,
                "volume_24h": volume_24h,
                "price_change_24h": price_change_24h,
                "bars": bars,
                "_binance_symbol": symbol,  # Keep for cache key
            })
            
            # Progress update
            if (i + 1) % 100 == 0:
                log(f"   Processed {i + 1}/{len(top_symbols)}")
            
            # Small delay to be nice to API
            if (i + 1) % 50 == 0:
                time.sleep(0.5)
                
        except (KeyError, ValueError, TypeError) as e:
            continue  # Skip problematic symbols
    
    log(f"✓ {len(all_coins):,} crypto assets loaded")
    return all_coins


# ═══════════════════════════════════════════════════════════════
# ALPACA (US STOCKS)
# ═══════════════════════════════════════════════════════════════

def _alpaca_headers():
    """Return Alpaca API headers."""
    return {
        "APCA-API-KEY-ID": config.ALPACA_API_KEY,
        "APCA-API-SECRET-KEY": config.ALPACA_SECRET_KEY,
    }


def _get_tradeable_stocks():
    """Get list of tradeable US stock symbols from Alpaca."""
    url = f"{config.ALPACA_BASE_URL}/v2/assets"
    params = {
        "status": "active",
        "asset_class": "us_equity",
    }
    
    response = requests.get(url, headers=_alpaca_headers(), params=params, timeout=30)
    
    if response.status_code != 200:
        raise Exception(f"Alpaca assets API error: {response.status_code} - {response.text}")
    
    assets = response.json()
    
    # Filter for tradeable, non-OTC stocks
    symbols = [
        a["symbol"] for a in assets
        if a.get("tradable") and a.get("exchange") not in ["OTC", ""]
    ]
    
    return symbols


def _fetch_alpaca_snapshots(symbols):
    """Fetch current snapshots for multiple symbols."""
    # Alpaca data API base URL
    data_url = "https://data.alpaca.markets/v2/stocks/snapshots"
    
    snapshots = {}
    batch_size = 100
    
    for i in range(0, len(symbols), batch_size):
        batch = symbols[i:i + batch_size]
        params = {"symbols": ",".join(batch)}
        
        response = requests.get(data_url, headers=_alpaca_headers(), params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            snapshots.update(data)
        
        time.sleep(0.3)  # Rate limit courtesy
    
    return snapshots


def _fetch_alpaca_bars(symbol, days=365*5):
    """Fetch historical bars for a single symbol to calculate ATH/ATL."""
    data_url = f"https://data.alpaca.markets/v2/stocks/{symbol}/bars"
    
    end = datetime.now()
    start = end - timedelta(days=days)
    
    params = {
        "start": start.strftime("%Y-%m-%d"),
        "end": end.strftime("%Y-%m-%d"),
        "timeframe": "1Day",
        "limit": 10000,
        "feed": "iex",  # Use IEX feed for free tier
    }
    
    response = requests.get(data_url, headers=_alpaca_headers(), params=params, timeout=30)
    
    if response.status_code != 200:
        return None
    
    data = response.json()
    bars = data.get("bars", [])
    
    if not bars:
        return None
    
    return bars


def _fetch_alpaca_bars_batch(symbols, days=30):
    """Fetch recent bars for multiple symbols (for momentum calculation)."""
    data_url = "https://data.alpaca.markets/v2/stocks/bars"
    
    end = datetime.now()
    start = end - timedelta(days=days)
    
    all_bars = {}
    batch_size = 50  # Alpaca allows multiple symbols per request
    
    for i in range(0, len(symbols), batch_size):
        batch = symbols[i:i + batch_size]
        params = {
            "symbols": ",".join(batch),
            "start": start.strftime("%Y-%m-%d"),
            "end": end.strftime("%Y-%m-%d"),
            "timeframe": "1Day",
            "limit": 1000,
            "feed": "iex",  # Use IEX feed for free tier
        }
        
        response = requests.get(data_url, headers=_alpaca_headers(), params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            bars_data = data.get("bars", {})
            all_bars.update(bars_data)
        
        time.sleep(0.3)
    
    return all_bars


def fetch_stocks(cached_ath_atl=None):
    """
    Fetch US stock data from Alpaca.
    Uses cached ATH/ATL if available, otherwise calculates from history.
    Returns list of dicts with price, ATH, ATL, volume data.
    """
    log("Fetching stock data from Alpaca...")
    
    # Get tradeable symbols
    symbols = _get_tradeable_stocks()
    log(f"   Found {len(symbols):,} tradeable symbols")
    
    # Fetch current snapshots
    snapshots = _fetch_alpaca_snapshots(symbols)
    log(f"   Got snapshots for {len(snapshots):,} symbols")
    
    cached_ath_atl = cached_ath_atl or {}
    all_stocks = []
    need_history = []
    cached_symbols = []
    
    # First pass: identify cached vs uncached symbols
    for symbol, snapshot in snapshots.items():
        if symbol in cached_ath_atl:
            cache = cached_ath_atl[symbol]
            if cache.get("ath") and cache.get("atl"):
                cached_symbols.append(symbol)
            else:
                need_history.append(symbol)
        else:
            need_history.append(symbol)
    
    # Fetch recent bars for cached symbols (for momentum calculation)
    log(f"   Fetching recent bars for {len(cached_symbols):,} cached symbols...")
    cached_bars = _fetch_alpaca_bars_batch(cached_symbols, days=45)
    
    # Process cached symbols with their bars
    for symbol in cached_symbols:
        cache = cached_ath_atl[symbol]
        snapshot = snapshots.get(symbol, {})
        
        try:
            current_price = snapshot.get("latestTrade", {}).get("p")
            daily_bar = snapshot.get("dailyBar", {})
            bars_list = cached_bars.get(symbol, [])
            
            if current_price:
                # Convert bars to our format
                bars = None
                if bars_list and len(bars_list) > 0:
                    bars = [
                        {"h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]}
                        for b in bars_list[-30:]
                    ]
                
                all_stocks.append({
                    "symbol": symbol,
                    "name": symbol,
                    "asset_class": "stock",
                    "current_price": current_price,
                    "ath": cache["ath"],
                    "ath_date": cache.get("ath_date"),
                    "atl": cache["atl"],
                    "atl_date": cache.get("atl_date"),
                    "volume_24h": daily_bar.get("v", 0) * current_price if daily_bar.get("v") else 0,
                    "price_change_24h": 0,
                    "bars": bars,
                })
        except (KeyError, TypeError):
            need_history.append(symbol)
    
    # Second pass: fetch historical bars for uncached symbols
    if need_history:
        log(f"   Fetching history for {len(need_history):,} uncached symbols...")
        for i, symbol in enumerate(need_history[:500]):  # Limit to first 500 for speed
            bars = _fetch_alpaca_bars(symbol)
            
            if bars and len(bars) > 20:
                closes = [b["c"] for b in bars]
                highs = [b["h"] for b in bars]
                lows = [b["l"] for b in bars]
                volumes = [b["v"] for b in bars]
                
                ath = max(highs)
                atl = min(lows)
                
                snapshot = snapshots.get(symbol, {})
                current_price = snapshot.get("latestTrade", {}).get("p")
                
                if current_price:
                    avg_volume = sum(volumes[-7:]) / min(7, len(volumes))
                    
                    all_stocks.append({
                        "symbol": symbol,
                        "name": symbol,
                        "asset_class": "stock",
                        "current_price": current_price,
                        "ath": ath,
                        "ath_date": None,
                        "atl": atl,
                        "atl_date": None,
                        "volume_24h": avg_volume * current_price,
                        "price_change_24h": 0,
                        "bars": bars[-30:] if bars else None,  # Keep last 30 bars for momentum
                    })
            
            if (i + 1) % 100 == 0:
                log(f"   Processed {i + 1}/{len(need_history[:500])} symbols")
            
            time.sleep(0.15)  # Rate limit
    
    log(f"✓ {len(all_stocks):,} stock assets loaded")
    return all_stocks


# ═══════════════════════════════════════════════════════════════
# YAHOO FINANCE (COMMODITIES / FOREX)
# ═══════════════════════════════════════════════════════════════

def fetch_yahoo(symbols, asset_class):
    """
    Fetch data from Yahoo Finance for a list of symbols.
    Returns list of dicts with price, ATH, ATL, volume data.
    """
    assets = []
    
    for symbol in symbols:
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="5y")
            
            if hist.empty or len(hist) < 20:
                continue
            
            current_price = hist["Close"].iloc[-1]
            ath = hist["High"].max()
            atl = hist["Low"].min()
            
            # Get 7-day average volume
            volumes = hist["Volume"].tail(7)
            avg_volume = volumes.mean() if len(volumes) > 0 else 0
            
            assets.append({
                "symbol": symbol.replace("=F", "").replace("=X", ""),
                "name": symbol,
                "asset_class": asset_class,
                "current_price": float(current_price),
                "ath": float(ath),
                "ath_date": None,
                "atl": float(atl),
                "atl_date": None,
                "volume_24h": float(avg_volume * current_price),
                "price_change_24h": 0,
                "bars": [
                    {"h": float(row["High"]), "l": float(row["Low"]), 
                     "c": float(row["Close"]), "v": float(row["Volume"])}
                    for _, row in hist.tail(30).iterrows()
                ],
            })
            
            time.sleep(0.2)  # Rate limit courtesy
            
        except Exception as e:
            log(f"   Warning: Failed to fetch {symbol}: {e}")
            continue
    
    return assets


def fetch_commodities():
    """Fetch commodities data from Yahoo Finance."""
    log("Fetching commodities data...")
    assets = fetch_yahoo(config.COMMODITIES, "commodity")
    log(f"✓ {len(assets):,} commodities loaded")
    return assets


def fetch_forex():
    """Fetch forex data from Yahoo Finance."""
    log("Fetching forex data...")
    assets = fetch_yahoo(config.FOREX, "forex")
    log(f"✓ {len(assets):,} forex pairs loaded")
    return assets

