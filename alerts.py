# alerts.py

import requests

import config
from utils import format_timestamp, format_price, format_usd, format_percent, log


# ═══════════════════════════════════════════════════════════════
# MESSAGE FORMATTING
# ═══════════════════════════════════════════════════════════════

def format_alert_header(assets_scanned, alerts_count):
    """Format the header section of the alert message."""
    return f"""📊 BREAKOUT BOT SCAN COMPLETE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🕐 {format_timestamp()}
📈 Assets Scanned: {assets_scanned:,}
🎯 Alerts Generated: {alerts_count}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""


def format_single_alert(alert):
    """Format a single asset alert."""
    symbol = alert["symbol"]
    emoji = alert["emoji"]
    label = alert["label"]
    
    price = format_price(alert["current_price"])
    
    # Determine which extreme to show
    if alert["direction"] == "bullish":
        extreme_label = "ATH"
        extreme_value = format_price(alert["ath"])
        distance = alert["ath_distance"]
        distance_str = f"{abs(distance):.1f}% {'above' if distance >= 0 else 'below'}"
    else:
        extreme_label = "ATL"
        extreme_value = format_price(alert["atl"])
        distance = alert["atl_distance"]
        distance_str = f"{abs(distance):.1f}% {'below' if distance <= 0 else 'above'}"
    
    liq_emoji = alert["liquidity_emoji"]
    liq_label = alert["liquidity_label"]
    adv7 = format_usd(alert["adv7"])
    
    momentum_lines = "\n   ".join(alert["momentum_details"])
    momentum_count = alert["momentum_count"]
    
    return f"""
{emoji} {label} — {symbol}
   Price: {price} | {extreme_label}: {extreme_value} | {distance_str}
   Liquidity: {liq_emoji} {liq_label} ({adv7} ADV7)
   {momentum_lines}
   Momentum: {momentum_count}/4"""


def format_footer():
    """Format the footer section."""
    return """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Scan completed successfully"""


def build_alert_message(alerts, assets_scanned):
    """
    Build the complete alert message.
    Returns list of message chunks (for Telegram's 4096 char limit).
    """
    if not alerts:
        return [f"""📊 BREAKOUT BOT SCAN COMPLETE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🕐 {format_timestamp()}
📈 Assets Scanned: {assets_scanned:,}
🎯 Alerts Generated: 0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
No assets near ATH/ATL thresholds.
✅ Scan completed successfully"""]
    
    header = format_alert_header(assets_scanned, len(alerts))
    footer = format_footer()
    
    # Build messages, respecting Telegram's 4096 char limit
    messages = []
    current_message = header
    
    for alert in alerts:
        alert_text = format_single_alert(alert)
        
        # Check if adding this alert would exceed limit
        if len(current_message) + len(alert_text) + len(footer) > 4000:
            # Finish current message and start new one
            current_message += footer
            messages.append(current_message)
            current_message = f"📊 BREAKOUT BOT (continued)\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        
        current_message += alert_text
    
    # Add footer to last message
    current_message += footer
    messages.append(current_message)
    
    return messages


# ═══════════════════════════════════════════════════════════════
# TELEGRAM SENDING
# ═══════════════════════════════════════════════════════════════

def send_telegram_message(text):
    """Send a single message via Telegram Bot API."""
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    
    response = requests.post(url, json=payload, timeout=30)
    
    if response.status_code != 200:
        raise Exception(f"Telegram API error: {response.status_code} - {response.text}")
    
    return response.json()


def send_alerts(alerts, assets_scanned):
    """
    Format and send all alerts to Telegram.
    Returns number of messages sent.
    """
    log("Generating alerts...")
    
    messages = build_alert_message(alerts, assets_scanned)
    
    log(f"✓ {len(alerts)} alerts generated")
    log("Sending to Telegram...")
    
    for i, message in enumerate(messages):
        send_telegram_message(message)
        log(f"✓ Message {i + 1}/{len(messages)} sent")
    
    return len(messages)


# ═══════════════════════════════════════════════════════════════
# CONSOLE OUTPUT
# ═══════════════════════════════════════════════════════════════

def print_alerts_to_console(alerts, assets_scanned):
    """Print alerts to console (for debugging/testing)."""
    messages = build_alert_message(alerts, assets_scanned)
    
    for message in messages:
        print(message)
        print()

