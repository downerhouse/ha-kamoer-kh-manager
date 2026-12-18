"""Test reagent estimates from validated KH Manager readings."""
from datetime import datetime, timedelta
from math import isclose, isfinite

WINDOW = 10
# Observed on the office unit. Ignore ambiguous changes rather than divide
# a total by an assumed number of scheduled tests.
SINGLE_TEST_L = 0.100


def update(previous, full, now):
    """Return JSON-safe history and sensor values. Times follow the device wall clock."""
    last = full["last_test"].replace(tzinfo=None)
    upcoming = full["next_test"].replace(tzinfo=None)
    level = full["test_remaining"]
    capacity = full["test_capacity"]
    water = full["seawater_used"]
    automatic = full["mode"] == "automatic"
    if not (0 <= level <= capacity and capacity > 0 and water >= 0):
        return previous, {}

    samples = list(previous.get("samples", []))
    usage = previous.get("usage")
    period = previous.get("period")
    if previous:
        old = datetime.fromisoformat(previous["last"])
        expected = datetime.fromisoformat(previous["next"])
        if last < old:
            return previous, {}
        if last > old:
            usage = None
            delta = previous["level"] - level
            single = isclose(water - previous["water"], SINGLE_TEST_L, abs_tol=0.001)
            if single and capacity == previous["capacity"] and delta > 0 and level > 0:
                usage = delta
                samples = (samples + [delta])[-WINDOW:]
            # Only learn the spacing from an expected automatic test. A manual
            # test between scheduled runs may leave the next start unchanged.
            if automatic and previous["automatic"] and abs(last - expected) <= timedelta(minutes=2):
                gap = (upcoming - expected).total_seconds()
                period = gap if gap > 0 else None
            elif upcoming != expected:
                period = None
        elif upcoming != expected:
            period = None
    if not automatic or upcoming <= last:
        period = None

    state = dict(last=last.isoformat(), next=upcoming.isoformat(), water=water,
                 capacity=capacity, level=level, automatic=automatic, samples=samples,
                 usage=usage, period=period)
    values = dict(test_last_usage=usage, test_samples=len(samples))
    if not samples:
        return state, values
    mean = sum(samples) / len(samples)
    count = int(level / mean)
    values.update(test_mean_usage=mean, test_count_left=count)
    if period and full["next_test"] > now:
        # The next test consumes one dose. After count complete doses the
        # following scheduled test is the first one at risk of running short.
        try:
            shortage = full["next_test"] + timedelta(seconds=count * period)
        except OverflowError:
            return state, values
        values.update(test_exhaustion=shortage,
                      test_days_left=(shortage.timestamp() - now.timestamp()) / 86400,
                      test_interval_hours=period / 3600)
    return state, values


def valid_history(state):
    """Discard malformed persisted data without affecting KH or pH."""
    try:
        for key in ("last", "next"):
            if datetime.fromisoformat(state[key]).tzinfo is not None:
                return False
        samples = state["samples"]
        return (isinstance(samples, list) and len(samples) <= WINDOW
                and all(isfinite(v) and v > 0 for v in samples)
                and all(isfinite(state[k]) and state[k] >= 0 for k in ("level","capacity","water"))
                and isinstance(state["automatic"], bool)
                and all(state[k] is None or (isfinite(state[k]) and state[k] > 0)
                        for k in ("usage","period")))
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
