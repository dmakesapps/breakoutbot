#!/usr/bin/env python3
# main.py

"""
Breakout Bot — Entry Point

A lean trading alert system that identifies assets approaching or breaking
through all-time highs and all-time lows.

Usage:
    python main.py
"""

import time

import config
from utils import print_header, print_footer, print_error, log
from fetch import fetch_crypto, fetch_stocks, fetch_commodities, fetch_forex
from cache import get_cached_ath_atl, update_cache_from_assets, save_scan_log
from analysis import analyze_all
from alerts import send_alerts
from web import save_and_open_results

# Set to False to send to Telegram instead of opening in browser
USE_WEB_DISPLAY = True


def main():
    """Run the full breakout scan."""
    print_header("BREAKOUT BOT STARTING")
    
    start_time = time.time()
    all_assets = []
    
    try:
        # ─────────────────────────────────────────────────────────
        # FETCH DATA
        # ─────────────────────────────────────────────────────────
        
        cached_ath_atl = get_cached_ath_atl()
        
        # Crypto (Binance)
        if not config.SKIP_CRYPTO:
            crypto_assets = fetch_crypto(cached_ath_atl)
            all_assets.extend(crypto_assets)
        else:
            log("Skipping crypto (SKIP_CRYPTO=True)")
        
        # Stocks (Alpaca)
        if not config.SKIP_STOCKS:
            stock_assets = fetch_stocks(cached_ath_atl)
            all_assets.extend(stock_assets)
        else:
            log("Skipping stocks (SKIP_STOCKS=True)")
        
        # Commodities & Forex (Yahoo Finance)
        if not config.SKIP_COMMODITIES:
            commodity_assets = fetch_commodities()
            all_assets.extend(commodity_assets)
            
            forex_assets = fetch_forex()
            all_assets.extend(forex_assets)
        else:
            log("Skipping commodities/forex (SKIP_COMMODITIES=True)")
        
        # ─────────────────────────────────────────────────────────
        # UPDATE CACHE
        # ─────────────────────────────────────────────────────────
        
        log("Updating cache...")
        update_cache_from_assets(all_assets)
        
        # ─────────────────────────────────────────────────────────
        # ANALYZE
        # ─────────────────────────────────────────────────────────
        
        log("Running analysis...")
        alerts = analyze_all(all_assets)
        log(f"✓ Analysis complete — {len(alerts)} alerts")
        
        # ─────────────────────────────────────────────────────────
        # DISPLAY RESULTS
        # ─────────────────────────────────────────────────────────
        
        duration = time.time() - start_time
        
        if USE_WEB_DISPLAY:
            log("Opening results in browser...")
            save_and_open_results(alerts, len(all_assets), duration)
            log("✓ Results opened in browser")
        else:
            send_alerts(alerts, len(all_assets))
        
        # ─────────────────────────────────────────────────────────
        # SAVE LOG
        # ─────────────────────────────────────────────────────────
        
        log_file = save_scan_log(alerts, len(alerts), duration)
        log(f"✓ Log saved to {log_file}")
        
        # ─────────────────────────────────────────────────────────
        # DONE
        # ─────────────────────────────────────────────────────────
        
        print_footer(
            success=True,
            duration=duration,
            assets=len(all_assets),
            alerts=len(alerts)
        )
        
    except Exception as e:
        print_error(type(e).__name__, str(e))
        raise


if __name__ == "__main__":
    main()

