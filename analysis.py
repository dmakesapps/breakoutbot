# analysis.py

import config


# ═══════════════════════════════════════════════════════════════
# PROXIMITY CALCULATIONS
# ═══════════════════════════════════════════════════════════════

def calculate_proximity(current_price, ath, atl):
    """
    Calculate distance from ATH and ATL as percentages.
    
    Returns:
        ath_distance: negative = below ATH, positive = above ATH
        atl_distance: positive = above ATL, negative = below ATL
    """
    ath_distance = ((current_price - ath) / ath) * 100
    atl_distance = ((current_price - atl) / atl) * 100
    return ath_distance, atl_distance


def classify_proximity(ath_distance, atl_distance):
    """
    Classify asset into proximity tier and direction.
    
    Returns:
        (tier_number, direction, label, emoji)
        tier_number: 0 for breakout/breakdown, 1-3 for approaching
        direction: "bullish" or "bearish"
        label: human-readable label
        emoji: display emoji
    """
    t1 = config.TIER_1_THRESHOLD
    t2 = config.TIER_2_THRESHOLD
    t3 = config.TIER_3_THRESHOLD
    
    # Check bullish (near/above ATH)
    if ath_distance >= 0:
        # Breaking out above ATH
        if ath_distance < t1:
            return (0, "bullish", "BREAKOUT +5%", "🚀")
        elif ath_distance < t2:
            return (0, "bullish", "BREAKOUT +10%", "🚀")
        elif ath_distance < t3:
            return (0, "bullish", "BREAKOUT +15%", "🚀")
    elif ath_distance >= -t1:
        return (1, "bullish", "TIER 1 BULLISH", "🔥")
    elif ath_distance >= -t2:
        return (2, "bullish", "TIER 2 BULLISH", "⚡")
    elif ath_distance >= -t3:
        return (3, "bullish", "TIER 3 BULLISH", "📍")
    
    # Check bearish (near/below ATL)
    if atl_distance <= 0:
        # Breaking down below ATL
        if atl_distance > -t1:
            return (0, "bearish", "BREAKDOWN -5%", "🚀")
        elif atl_distance > -t2:
            return (0, "bearish", "BREAKDOWN -10%", "🚀")
        elif atl_distance > -t3:
            return (0, "bearish", "BREAKDOWN -15%", "🚀")
    elif atl_distance <= t1:
        return (1, "bearish", "TIER 1 BEARISH", "⚠️")
    elif atl_distance <= t2:
        return (2, "bearish", "TIER 2 BEARISH", "⚠️")
    elif atl_distance <= t3:
        return (3, "bearish", "TIER 3 BEARISH", "⚠️")
    
    # Not near ATH or ATL
    return None


# ═══════════════════════════════════════════════════════════════
# MOMENTUM INDICATORS
# ═══════════════════════════════════════════════════════════════

def check_higher_highs(bars, lookback=None):
    """Check if last N candles show higher highs."""
    lookback = lookback or config.HIGHER_HIGHS_LOOKBACK
    
    if not bars or len(bars) < lookback:
        return False, 0
    
    highs = [b["h"] for b in bars[-lookback:]]
    consecutive = 0
    
    for i in range(1, len(highs)):
        if highs[i] > highs[i - 1]:
            consecutive += 1
        else:
            break
    
    # Return True if all are higher, plus count
    all_higher = all(highs[i] > highs[i - 1] for i in range(1, len(highs)))
    return all_higher, consecutive


def check_lower_lows(bars, lookback=None):
    """Check if last N candles show lower lows."""
    lookback = lookback or config.HIGHER_HIGHS_LOOKBACK
    
    if not bars or len(bars) < lookback:
        return False, 0
    
    lows = [b["l"] for b in bars[-lookback:]]
    consecutive = 0
    
    for i in range(1, len(lows)):
        if lows[i] < lows[i - 1]:
            consecutive += 1
        else:
            break
    
    all_lower = all(lows[i] < lows[i - 1] for i in range(1, len(lows)))
    return all_lower, consecutive


def calculate_ema(prices, period=None):
    """Calculate Exponential Moving Average."""
    period = period or config.EMA_PERIOD
    
    if not prices or len(prices) < period:
        return None
    
    multiplier = 2 / (period + 1)
    ema = prices[0]
    
    for price in prices[1:]:
        ema = (price - ema) * multiplier + ema
    
    return ema


def check_price_vs_ema(current_price, bars):
    """Check if current price is above/below EMA."""
    if not bars or len(bars) < config.EMA_PERIOD:
        return None, None
    
    closes = [b["c"] for b in bars]
    ema = calculate_ema(closes)
    
    if ema is None:
        return None, None
    
    return current_price > ema, ema


def calculate_rsi(prices, period=None):
    """Calculate Relative Strength Index."""
    period = period or config.RSI_PERIOD
    
    if not prices or len(prices) < period + 1:
        return None
    
    deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    recent_deltas = deltas[-period:]
    
    gains = [d if d > 0 else 0 for d in recent_deltas]
    losses = [-d if d < 0 else 0 for d in recent_deltas]
    
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    
    if avg_loss == 0:
        return 100
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi


def check_rsi(bars, direction):
    """Check if RSI is in bullish or bearish range."""
    if not bars or len(bars) < config.RSI_PERIOD + 1:
        return None, None
    
    closes = [b["c"] for b in bars]
    rsi = calculate_rsi(closes)
    
    if rsi is None:
        return None, None
    
    if direction == "bullish":
        in_range = config.RSI_BULLISH_MIN <= rsi <= config.RSI_BULLISH_MAX
    else:
        in_range = config.RSI_BEARISH_MIN <= rsi <= config.RSI_BEARISH_MAX
    
    return in_range, rsi


def check_volume_above_average(current_volume, bars):
    """Check if current volume is above 7-day average."""
    if not bars or len(bars) < config.VOLUME_AVERAGE_DAYS:
        return None, None
    
    volumes = [b["v"] for b in bars[-config.VOLUME_AVERAGE_DAYS:]]
    avg_volume = sum(volumes) / len(volumes)
    
    if avg_volume == 0:
        return None, None
    
    above_avg = current_volume > avg_volume
    pct_diff = ((current_volume / avg_volume) - 1) * 100
    
    return above_avg, pct_diff


# ═══════════════════════════════════════════════════════════════
# LIQUIDITY CALCULATIONS
# ═══════════════════════════════════════════════════════════════

def calculate_liquidity_tier(adv7, asset_class=None):
    """
    Determine liquidity tier based on 7-day average daily volume.
    
    Returns:
        (emoji, label, adv7) or None if below threshold
    """
    # Use lower threshold for crypto (Binance.US has lower volume)
    min_threshold = config.LIQUIDITY_LOW_THRESHOLD
    if asset_class == "crypto":
        min_threshold = getattr(config, 'CRYPTO_LIQUIDITY_LOW_THRESHOLD', config.LIQUIDITY_LOW_THRESHOLD)
    
    if adv7 >= config.LIQUIDITY_HIGH_THRESHOLD:
        return ("🟢", "High", adv7)
    elif adv7 >= config.LIQUIDITY_MEDIUM_THRESHOLD:
        return ("🟡", "Medium", adv7)
    elif adv7 >= min_threshold:
        return ("🟠", "Low", adv7)
    else:
        return None  # Filter out


# ═══════════════════════════════════════════════════════════════
# FULL ANALYSIS
# ═══════════════════════════════════════════════════════════════

def analyze_asset(asset):
    """
    Run full analysis on a single asset.
    
    Returns:
        Analysis dict or None if asset should be filtered out.
    """
    current_price = asset.get("current_price")
    ath = asset.get("ath")
    atl = asset.get("atl")
    volume_24h = asset.get("volume_24h", 0)
    bars = asset.get("bars")
    
    if not current_price or not ath or not atl:
        return None
    
    # Check liquidity first (filter early)
    asset_class = asset.get("asset_class")
    liquidity = calculate_liquidity_tier(volume_24h, asset_class)
    if liquidity is None:
        return None  # Below minimum threshold
    
    # Calculate proximity
    ath_distance, atl_distance = calculate_proximity(current_price, ath, atl)
    
    # Classify into tier
    classification = classify_proximity(ath_distance, atl_distance)
    if classification is None:
        return None  # Not near ATH or ATL
    
    tier_number, direction, label, emoji = classification
    
    # Calculate momentum indicators
    momentum = {"count": 0, "details": []}
    
    # 1. Higher highs / Lower lows
    if direction == "bullish":
        hh_check, hh_count = check_higher_highs(bars)
        if hh_check:
            momentum["count"] += 1
            momentum["details"].append(f"✓ Higher highs ({hh_count} consecutive)")
        else:
            momentum["details"].append(f"✗ No higher highs pattern")
    else:
        ll_check, ll_count = check_lower_lows(bars)
        if ll_check:
            momentum["count"] += 1
            momentum["details"].append(f"✓ Lower lows ({ll_count} consecutive)")
        else:
            momentum["details"].append(f"✗ No lower lows pattern")
    
    # 2. Price vs EMA
    above_ema, ema_value = check_price_vs_ema(current_price, bars)
    if above_ema is not None:
        if (direction == "bullish" and above_ema) or (direction == "bearish" and not above_ema):
            momentum["count"] += 1
            position = "Above" if above_ema else "Below"
            momentum["details"].append(f"✓ {position} 20 EMA")
        else:
            position = "Above" if above_ema else "Below"
            momentum["details"].append(f"✗ {position} 20 EMA")
    else:
        momentum["details"].append("✗ EMA: insufficient data")
    
    # 3. RSI
    rsi_check, rsi_value = check_rsi(bars, direction)
    if rsi_value is not None:
        if rsi_check:
            momentum["count"] += 1
            momentum["details"].append(f"✓ RSI: {rsi_value:.0f} ({direction})")
        else:
            state = "overbought" if rsi_value > 70 else "oversold" if rsi_value < 30 else "neutral"
            momentum["details"].append(f"✗ RSI: {rsi_value:.0f} ({state})")
    else:
        momentum["details"].append("✗ RSI: insufficient data")
    
    # 4. Volume
    current_vol = bars[-1]["v"] if bars else volume_24h
    vol_check, vol_pct = check_volume_above_average(current_vol, bars)
    if vol_check is not None:
        if vol_check:
            momentum["count"] += 1
            momentum["details"].append(f"✓ Volume: {vol_pct:+.0f}% above avg")
        else:
            momentum["details"].append(f"✗ Volume: {vol_pct:+.0f}% vs avg")
    else:
        momentum["details"].append("✗ Volume: insufficient data")
    
    # Build result
    return {
        "symbol": asset["symbol"],
        "name": asset.get("name", asset["symbol"]),
        "asset_class": asset.get("asset_class"),
        "current_price": current_price,
        "ath": ath,
        "atl": atl,
        "ath_distance": ath_distance,
        "atl_distance": atl_distance,
        "tier_number": tier_number,
        "direction": direction,
        "label": label,
        "emoji": emoji,
        "momentum_count": momentum["count"],
        "momentum_details": momentum["details"],
        "liquidity_emoji": liquidity[0],
        "liquidity_label": liquidity[1],
        "adv7": liquidity[2],
    }


def calculate_sort_key(asset):
    """
    Calculate sort key for ranking alerts.
    Lower tuple = higher priority.
    """
    return (
        asset["tier_number"],      # 0 (breakout) > 1 > 2 > 3
        -asset["momentum_count"],  # More momentum = higher priority
        -asset["adv7"],            # Higher liquidity = higher priority
    )


def analyze_all(assets):
    """
    Analyze all assets and return sorted list of alerts.
    """
    results = []
    
    for asset in assets:
        analysis = analyze_asset(asset)
        if analysis:
            results.append(analysis)
    
    # Sort by priority
    results.sort(key=calculate_sort_key)
    
    return results

