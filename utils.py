# utils.py

from datetime import datetime, timezone


def now_utc():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


def format_timestamp(dt=None):
    """Format datetime as 'YYYY-MM-DD HH:MM UTC'."""
    if dt is None:
        dt = now_utc()
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def format_time_only(dt=None):
    """Format datetime as '[HH:MM:SS]' for console logs."""
    if dt is None:
        dt = now_utc()
    return dt.strftime("[%H:%M:%S]")


def format_usd(value):
    """Format number as USD with appropriate suffix (K, M, B)."""
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.1f}B"
    elif value >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    elif value >= 1_000:
        return f"${value / 1_000:.1f}K"
    else:
        return f"${value:.2f}"


def format_price(value):
    """Format price with appropriate decimal places."""
    if value >= 1000:
        return f"${value:,.0f}"
    elif value >= 1:
        return f"${value:,.2f}"
    elif value >= 0.01:
        return f"${value:.4f}"
    else:
        return f"${value:.8f}"


def format_percent(value, include_sign=True):
    """Format percentage with sign."""
    if include_sign:
        return f"{value:+.1f}%"
    return f"{value:.1f}%"


def format_duration(seconds):
    """Format duration in human-readable format."""
    if seconds >= 60:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    return f"{seconds:.1f}s"


def log(message):
    """Print timestamped log message to console."""
    print(f"{format_time_only()} {message}")


def print_header(title):
    """Print a formatted header."""
    print("━" * 30)
    print(f"🚀 {title}")
    print("━" * 30)


def print_footer(success=True, duration=None, assets=None, alerts=None):
    """Print a formatted footer."""
    print("━" * 30)
    if success:
        print("✅ SCAN COMPLETE")
        if duration:
            print(f"   Duration: {format_duration(duration)}")
        if assets:
            print(f"   Assets scanned: {assets:,}")
        if alerts is not None:
            print(f"   Alerts sent: {alerts}")
    else:
        print("❌ SCAN FAILED")
    print("━" * 30)


def print_error(error_type, details):
    """Print formatted error message."""
    print()
    print("❌ SCAN FAILED")
    print("━" * 30)
    print(f"Error: {error_type}")
    print(f"Details: {details}")
    print(f"Time: {format_timestamp()}")
    print("━" * 30)
    print("Please wait and try again.")


def today_date_str():
    """Return today's date as 'YYYY-MM-DD'."""
    return now_utc().strftime("%Y-%m-%d")

