# web.py

"""
Local web server to display scan results.
"""

import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import webbrowser

from utils import format_timestamp, format_price, format_usd


def generate_html(alerts, assets_scanned, duration):
    """Generate HTML page with scan results."""
    
    # Group alerts by type
    breakouts = [a for a in alerts if a["tier_number"] == 0 and a["direction"] == "bullish"]
    breakdowns = [a for a in alerts if a["tier_number"] == 0 and a["direction"] == "bearish"]
    bullish = [a for a in alerts if a["tier_number"] > 0 and a["direction"] == "bullish"]
    bearish = [a for a in alerts if a["tier_number"] > 0 and a["direction"] == "bearish"]
    
    def render_alert(alert):
        symbol = alert["symbol"]
        emoji = alert["emoji"]
        label = alert["label"]
        price = format_price(alert["current_price"])
        
        if alert["direction"] == "bullish":
            extreme_label = "ATH"
            extreme_value = format_price(alert["ath"])
            distance = alert["ath_distance"]
            distance_str = f"{abs(distance):.1f}% {'above' if distance >= 0 else 'below'}"
            card_class = "bullish"
        else:
            extreme_label = "ATL"
            extreme_value = format_price(alert["atl"])
            distance = alert["atl_distance"]
            distance_str = f"{abs(distance):.1f}% {'below' if distance <= 0 else 'above'}"
            card_class = "bearish"
        
        liq_emoji = alert["liquidity_emoji"]
        liq_label = alert["liquidity_label"]
        adv7 = format_usd(alert["adv7"])
        
        momentum_html = "".join([
            f'<div class="momentum-item {"checked" if "✓" in m else "unchecked"}">{m}</div>'
            for m in alert["momentum_details"]
        ])
        
        return f'''
        <div class="alert-card {card_class}">
            <div class="alert-header">
                <span class="emoji">{emoji}</span>
                <span class="label">{label}</span>
                <span class="symbol">{symbol}</span>
                <span class="asset-class">{alert["asset_class"]}</span>
            </div>
            <div class="alert-body">
                <div class="price-info">
                    <div class="current-price">{price}</div>
                    <div class="extreme">{extreme_label}: {extreme_value}</div>
                    <div class="distance">{distance_str}</div>
                </div>
                <div class="liquidity">
                    <span class="liq-emoji">{liq_emoji}</span>
                    <span class="liq-label">{liq_label}</span>
                    <span class="adv7">{adv7} ADV7</span>
                </div>
                <div class="momentum">
                    {momentum_html}
                    <div class="momentum-score">Momentum: {alert["momentum_count"]}/4</div>
                </div>
            </div>
        </div>
        '''
    
    def render_section(title, emoji, alerts_list, section_id):
        if not alerts_list:
            return ""
        cards = "".join([render_alert(a) for a in alerts_list])
        return f'''
        <section id="{section_id}">
            <h2>{emoji} {title} <span class="count">({len(alerts_list)})</span></h2>
            <div class="alerts-grid">
                {cards}
            </div>
        </section>
        '''
    
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Breakout Bot — Scan Results</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        :root {{
            --bg-dark: #0d1117;
            --bg-card: #161b22;
            --bg-card-hover: #1c2128;
            --border: #30363d;
            --text-primary: #e6edf3;
            --text-secondary: #8b949e;
            --green: #3fb950;
            --green-dim: #238636;
            --red: #f85149;
            --red-dim: #da3633;
            --yellow: #d29922;
            --blue: #58a6ff;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: var(--bg-dark);
            color: var(--text-primary);
            line-height: 1.5;
            min-height: 100vh;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }}
        
        header {{
            text-align: center;
            margin-bottom: 3rem;
            padding-bottom: 2rem;
            border-bottom: 1px solid var(--border);
        }}
        
        h1 {{
            font-size: 2.5rem;
            margin-bottom: 1rem;
            background: linear-gradient(135deg, var(--green) 0%, var(--blue) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}
        
        .stats {{
            display: flex;
            justify-content: center;
            gap: 3rem;
            flex-wrap: wrap;
        }}
        
        .stat {{
            text-align: center;
        }}
        
        .stat-value {{
            font-size: 2rem;
            font-weight: bold;
            color: var(--blue);
        }}
        
        .stat-label {{
            color: var(--text-secondary);
            font-size: 0.9rem;
        }}
        
        section {{
            margin-bottom: 3rem;
        }}
        
        h2 {{
            font-size: 1.5rem;
            margin-bottom: 1.5rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid var(--border);
        }}
        
        h2 .count {{
            color: var(--text-secondary);
            font-weight: normal;
            font-size: 1rem;
        }}
        
        .alerts-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 1rem;
        }}
        
        .alert-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            overflow: hidden;
            transition: transform 0.2s, border-color 0.2s;
        }}
        
        .alert-card:hover {{
            transform: translateY(-2px);
            border-color: var(--text-secondary);
        }}
        
        .alert-card.bullish .alert-header {{
            background: linear-gradient(90deg, var(--green-dim) 0%, transparent 100%);
        }}
        
        .alert-card.bearish .alert-header {{
            background: linear-gradient(90deg, var(--red-dim) 0%, transparent 100%);
        }}
        
        .alert-header {{
            padding: 0.75rem 1rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            border-bottom: 1px solid var(--border);
        }}
        
        .alert-header .emoji {{
            font-size: 1.2rem;
        }}
        
        .alert-header .label {{
            font-weight: 600;
            font-size: 0.85rem;
        }}
        
        .alert-header .symbol {{
            font-weight: bold;
            font-size: 1.1rem;
            margin-left: auto;
        }}
        
        .alert-header .asset-class {{
            font-size: 0.75rem;
            color: var(--text-secondary);
            background: var(--bg-dark);
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
        }}
        
        .alert-body {{
            padding: 1rem;
        }}
        
        .price-info {{
            display: flex;
            gap: 1rem;
            align-items: baseline;
            margin-bottom: 0.75rem;
            flex-wrap: wrap;
        }}
        
        .current-price {{
            font-size: 1.5rem;
            font-weight: bold;
        }}
        
        .extreme, .distance {{
            color: var(--text-secondary);
            font-size: 0.9rem;
        }}
        
        .liquidity {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.75rem;
            font-size: 0.9rem;
        }}
        
        .liq-label {{
            color: var(--text-secondary);
        }}
        
        .momentum {{
            font-size: 0.85rem;
        }}
        
        .momentum-item {{
            padding: 0.25rem 0;
        }}
        
        .momentum-item.checked {{
            color: var(--green);
        }}
        
        .momentum-item.unchecked {{
            color: var(--text-secondary);
        }}
        
        .momentum-score {{
            margin-top: 0.5rem;
            font-weight: 600;
            color: var(--blue);
        }}
        
        .empty-state {{
            text-align: center;
            padding: 4rem 2rem;
            color: var(--text-secondary);
        }}
        
        .empty-state .emoji {{
            font-size: 4rem;
            margin-bottom: 1rem;
        }}
        
        footer {{
            text-align: center;
            padding: 2rem;
            color: var(--text-secondary);
            border-top: 1px solid var(--border);
            margin-top: 2rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🚀 Breakout Bot</h1>
            <p style="color: var(--text-secondary); margin-bottom: 1.5rem;">{format_timestamp()}</p>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{assets_scanned:,}</div>
                    <div class="stat-label">Assets Scanned</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{len(alerts)}</div>
                    <div class="stat-label">Alerts Generated</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{duration:.1f}s</div>
                    <div class="stat-label">Scan Duration</div>
                </div>
            </div>
        </header>
        
        {render_section("Breakouts — Above ATH", "🚀", breakouts, "breakouts")}
        {render_section("Breakdowns — Below ATL", "💥", breakdowns, "breakdowns")}
        {render_section("Approaching ATH", "🔥", bullish, "bullish")}
        {render_section("Approaching ATL", "⚠️", bearish, "bearish")}
        
        {"<div class='empty-state'><div class='emoji'>📊</div><p>No assets near ATH/ATL thresholds.</p></div>" if not alerts else ""}
        
        <footer>
            <p>Breakout Bot — Scan completed successfully ✅</p>
        </footer>
    </div>
</body>
</html>'''
    
    return html


def save_and_open_results(alerts, assets_scanned, duration):
    """Save results to HTML and open in browser."""
    html = generate_html(alerts, assets_scanned, duration)
    
    output_path = Path("results.html")
    with open(output_path, "w") as f:
        f.write(html)
    
    # Open in default browser
    webbrowser.open(f"file://{output_path.absolute()}")
    
    return output_path

