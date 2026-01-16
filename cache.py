# cache.py

import json
import os
from pathlib import Path

import config
from utils import today_date_str, log


def _get_cache_path():
    """Return full path to cache file."""
    return Path(config.CACHE_FILE)


def load_cache():
    """
    Load ATH/ATL cache from disk.
    Returns dict: {symbol: {ath, atl, ath_date, atl_date, updated}}
    """
    cache_path = _get_cache_path()
    
    if not cache_path.exists():
        return {"_meta": {"date": None}, "assets": {}}
    
    try:
        with open(cache_path, "r") as f:
            data = json.load(f)
        return data
    except (json.JSONDecodeError, IOError):
        return {"_meta": {"date": None}, "assets": {}}


def save_cache(cache_data):
    """Save ATH/ATL cache to disk."""
    cache_path = _get_cache_path()
    
    cache_data["_meta"]["date"] = today_date_str()
    
    with open(cache_path, "w") as f:
        json.dump(cache_data, f, indent=2)


def is_cache_fresh():
    """Check if cache is from today."""
    cache = load_cache()
    return cache.get("_meta", {}).get("date") == today_date_str()


def get_cached_ath_atl():
    """
    Get cached ATH/ATL values.
    Returns dict: {symbol: {ath, atl, ath_date, atl_date}}
    """
    cache = load_cache()
    return cache.get("assets", {})


def update_cache_from_assets(assets):
    """
    Update cache with ATH/ATL from fetched assets.
    Only updates if new ATH is higher or new ATL is lower.
    """
    cache = load_cache()
    
    if "assets" not in cache:
        cache["assets"] = {}
    
    for asset in assets:
        symbol = asset["symbol"]
        current_ath = asset.get("ath")
        current_atl = asset.get("atl")
        
        if not current_ath or not current_atl:
            continue
        
        existing = cache["assets"].get(symbol, {})
        
        # Update ATH if new one is higher
        new_ath = current_ath
        ath_date = asset.get("ath_date") or existing.get("ath_date")
        if existing.get("ath") and existing["ath"] > current_ath:
            new_ath = existing["ath"]
            ath_date = existing.get("ath_date")
        
        # Update ATL if new one is lower
        new_atl = current_atl
        atl_date = asset.get("atl_date") or existing.get("atl_date")
        if existing.get("atl") and existing["atl"] < current_atl:
            new_atl = existing["atl"]
            atl_date = existing.get("atl_date")
        
        cache["assets"][symbol] = {
            "ath": new_ath,
            "atl": new_atl,
            "ath_date": ath_date,
            "atl_date": atl_date,
            "asset_class": asset.get("asset_class"),
        }
    
    save_cache(cache)
    log(f"✓ Cache updated with {len(assets):,} assets")


def save_scan_log(results, alerts_count, duration):
    """Save scan results to log file."""
    log_dir = Path(config.LOG_DIRECTORY)
    log_dir.mkdir(exist_ok=True)
    
    timestamp = today_date_str().replace("-", "") + "_" + \
                __import__("datetime").datetime.now().strftime("%H%M")
    
    log_file = log_dir / f"scan_{timestamp}.json"
    
    log_data = {
        "timestamp": __import__("datetime").datetime.now().isoformat(),
        "assets_scanned": len(results),
        "alerts_generated": alerts_count,
        "duration_seconds": duration,
        "results": results[:100],  # Save top 100 for brevity
    }
    
    with open(log_file, "w") as f:
        json.dump(log_data, f, indent=2)
    
    return log_file

