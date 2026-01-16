# web.py

"""
Local web server to display scan results.
"""

import json
from pathlib import Path
import webbrowser

from utils import format_timestamp, format_price, format_usd


def generate_html(alerts, assets_scanned, duration):
    """Generate HTML page with scan results."""
    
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
        
        asset_class = alert["asset_class"]
        momentum_count = alert["momentum_count"]
        tier = alert["tier_number"]
        
        return f'''
        <div class="alert-card {card_class}" 
             data-asset-class="{asset_class}" 
             data-momentum="{momentum_count}"
             data-tier="{tier}"
             data-direction="{alert['direction']}">
            <div class="alert-header">
                <span class="emoji">{emoji}</span>
                <span class="label">{label}</span>
                <span class="symbol">{symbol}</span>
                <span class="asset-class-badge">{asset_class}</span>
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
                    <div class="momentum-score">Momentum: {momentum_count}/4</div>
                </div>
            </div>
        </div>
        '''
    
    # Render all alerts
    all_cards = "".join([render_alert(a) for a in alerts])
    
    # Count by asset class
    crypto_count = len([a for a in alerts if a["asset_class"] == "crypto"])
    stock_count = len([a for a in alerts if a["asset_class"] == "stock"])
    commodity_count = len([a for a in alerts if a["asset_class"] == "commodity"])
    forex_count = len([a for a in alerts if a["asset_class"] == "forex"])
    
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
            --purple: #a371f7;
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
            margin-bottom: 2rem;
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
        
        /* Controls */
        .controls {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 2rem;
            display: flex;
            flex-wrap: wrap;
            gap: 2rem;
            align-items: flex-start;
        }}
        
        .control-group {{
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }}
        
        .control-group h3 {{
            font-size: 0.85rem;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        
        .filter-options {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }}
        
        .filter-btn {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.5rem 1rem;
            background: var(--bg-dark);
            border: 1px solid var(--border);
            border-radius: 6px;
            color: var(--text-secondary);
            cursor: pointer;
            transition: all 0.2s;
            font-size: 0.9rem;
        }}
        
        .filter-btn:hover {{
            border-color: var(--text-secondary);
        }}
        
        .filter-btn.active {{
            background: var(--blue);
            border-color: var(--blue);
            color: white;
        }}
        
        .filter-btn .count {{
            background: rgba(255,255,255,0.2);
            padding: 0.1rem 0.4rem;
            border-radius: 4px;
            font-size: 0.8rem;
        }}
        
        .filter-btn.active .count {{
            background: rgba(255,255,255,0.3);
        }}
        
        .sort-options {{
            display: flex;
            gap: 0.5rem;
        }}
        
        .sort-btn {{
            padding: 0.5rem 1rem;
            background: var(--bg-dark);
            border: 1px solid var(--border);
            border-radius: 6px;
            color: var(--text-secondary);
            cursor: pointer;
            transition: all 0.2s;
            font-size: 0.9rem;
        }}
        
        .sort-btn:hover {{
            border-color: var(--text-secondary);
        }}
        
        .sort-btn.active {{
            background: var(--purple);
            border-color: var(--purple);
            color: white;
        }}
        
        .results-count {{
            margin-left: auto;
            align-self: center;
            color: var(--text-secondary);
            font-size: 0.9rem;
        }}
        
        .results-count span {{
            color: var(--blue);
            font-weight: bold;
        }}
        
        /* Grid */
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
            transition: transform 0.2s, border-color 0.2s, opacity 0.2s;
        }}
        
        .alert-card.hidden {{
            display: none;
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
        
        .alert-header .asset-class-badge {{
            font-size: 0.75rem;
            color: var(--text-secondary);
            background: var(--bg-dark);
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            text-transform: uppercase;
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
        
        <div class="controls">
            <div class="control-group">
                <h3>Filter by Asset</h3>
                <div class="filter-options">
                    <button class="filter-btn active" data-filter="crypto">
                        🪙 Crypto <span class="count">{crypto_count}</span>
                    </button>
                    <button class="filter-btn active" data-filter="stock">
                        📈 Stocks <span class="count">{stock_count}</span>
                    </button>
                    <button class="filter-btn active" data-filter="commodity">
                        🛢️ Commodities <span class="count">{commodity_count}</span>
                    </button>
                    <button class="filter-btn active" data-filter="forex">
                        💱 Forex <span class="count">{forex_count}</span>
                    </button>
                </div>
            </div>
            
            <div class="control-group">
                <h3>Sort by</h3>
                <div class="sort-options">
                    <button class="sort-btn active" data-sort="momentum">Momentum (4→0)</button>
                    <button class="sort-btn" data-sort="proximity">Proximity</button>
                </div>
            </div>
            
            <div class="results-count">
                Showing <span id="visible-count">{len(alerts)}</span> of {len(alerts)} alerts
            </div>
        </div>
        
        <div class="alerts-grid" id="alerts-grid">
            {all_cards if alerts else "<div class='empty-state'><div class='emoji'>📊</div><p>No assets near ATH/ATL thresholds.</p></div>"}
        </div>
        
        <footer>
            <p>Breakout Bot — Scan completed successfully ✅</p>
        </footer>
    </div>
    
    <script>
        // State
        const activeFilters = new Set(['crypto', 'stock', 'commodity', 'forex']);
        let currentSort = 'momentum';
        
        // Elements
        const grid = document.getElementById('alerts-grid');
        const cards = Array.from(document.querySelectorAll('.alert-card'));
        const filterBtns = document.querySelectorAll('.filter-btn');
        const sortBtns = document.querySelectorAll('.sort-btn');
        const visibleCount = document.getElementById('visible-count');
        
        // Filter logic
        function applyFilters() {{
            let visible = 0;
            cards.forEach(card => {{
                const assetClass = card.dataset.assetClass;
                if (activeFilters.has(assetClass)) {{
                    card.classList.remove('hidden');
                    visible++;
                }} else {{
                    card.classList.add('hidden');
                }}
            }});
            visibleCount.textContent = visible;
        }}
        
        // Sort logic
        function applySort() {{
            const sortedCards = [...cards].sort((a, b) => {{
                if (currentSort === 'momentum') {{
                    // Sort by momentum descending (4 -> 0)
                    const momentumDiff = parseInt(b.dataset.momentum) - parseInt(a.dataset.momentum);
                    if (momentumDiff !== 0) return momentumDiff;
                    // Then by tier (0 = breakout first)
                    return parseInt(a.dataset.tier) - parseInt(b.dataset.tier);
                }} else {{
                    // Sort by proximity (tier 0 first, then 1, 2, 3)
                    const tierDiff = parseInt(a.dataset.tier) - parseInt(b.dataset.tier);
                    if (tierDiff !== 0) return tierDiff;
                    // Then by momentum
                    return parseInt(b.dataset.momentum) - parseInt(a.dataset.momentum);
                }}
            }});
            
            sortedCards.forEach(card => grid.appendChild(card));
        }}
        
        // Event listeners
        filterBtns.forEach(btn => {{
            btn.addEventListener('click', () => {{
                const filter = btn.dataset.filter;
                
                if (activeFilters.has(filter)) {{
                    activeFilters.delete(filter);
                    btn.classList.remove('active');
                }} else {{
                    activeFilters.add(filter);
                    btn.classList.add('active');
                }}
                
                applyFilters();
            }});
        }});
        
        sortBtns.forEach(btn => {{
            btn.addEventListener('click', () => {{
                sortBtns.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                currentSort = btn.dataset.sort;
                applySort();
            }});
        }});
        
        // Initial sort
        applySort();
    </script>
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
