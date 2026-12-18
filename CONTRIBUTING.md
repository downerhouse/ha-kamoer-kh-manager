# Contributing

For a bug report include the integration, firmware and Home Assistant versions, adapter type, expected behaviour and observed data status. Remove personal details, device identifiers and credentials. Never upload full network traces or phone bug reports. Observations from naturally occurring faults are welcome.

Run the offline tests from the repository root with Python 3.12 or newer.

```sh
python -m unittest discover -s tests -v
```

Use synthetic packets for new cases. State which behaviour was verified on hardware. Keep changes read-only and avoid extra Bluetooth polling. Test on a separate Home Assistant instance before relying on a change for alerts.
