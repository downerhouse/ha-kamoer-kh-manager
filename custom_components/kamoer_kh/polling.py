"""Polling defaults and hard limits, in minutes."""
LIMITS = {'normal_interval': (60, 10, 360), 'post_test_delay': (50, 40, 120), 'retry_interval': (10, 5, 60)}
MIN_ATTEMPT_SECONDS = 60

def polling_options(options):
    result = {}
    for key, (default, low, high) in LIMITS.items():
        try:
            value = int(options.get(key, default))
        except (TypeError, ValueError, OverflowError):
            value = default
        result[key] = max(low, min(high, value))
    return result
