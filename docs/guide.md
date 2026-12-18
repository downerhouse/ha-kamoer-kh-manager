# Monitoring a KH Manager

## Which time should I check?

| Entity | Meaning |
| --- | --- |
| Last test start | The device clock time when the last accepted test began. Use its ISO timestamp attribute in templates. |
| Next test | Device schedule, which may still be displayed in manual mode. |
| Last validated | Home Assistant most recently accepted a matching pair of readings. Several polls can validate the same test. |
| Last successful connection | Bluetooth connected. A subsequent read can still fail. |
| Next scheduled data retrieval | Approximate time Home Assistant expects to poll again. |

The device clock is interpreted in Home Assistant's local timezone. A clock mismatch can make results appear stale.

## Reading the device page

- **KH and pH** retain the last accepted results in memory. Upper and lower thresholds come from the device. Check **Data valid** before using a reading. A new result must pass both packet and time checks.
- **Operating mode** is manual or automatic. **Testing**, **Test type** and **Test progress** describe the latest live reply. Idle with 100% progress is normal after a test. Hourly polling may skip a whole test.
- **Calibration required** combines pH, seawater pump and KH Rise pump reminders. **Device error** covers all live alarm bits, including unidentified ones. Each summary exposes `active_issues` and `active_count`. When a reply is missing its sensors become unavailable. A second issue appearing while the summary is already on will not produce another off-to-on transition.
- **Keep KH enabled**, tank volume and seawater consumed describe the device. Both reagent containers report capacity, remaining volume and percentage. Wastewater used and percentage full are unavailable while monitoring is disabled.
- **Last test reagent consumption** uses the decrease in test reagent across one completed test. The integration assumes a 100 mL rise in the seawater counter, with 1 mL tolerance. It skips ambiguous gaps, resets, capacity changes and refills. It retains up to ten qualifying samples per device across restarts. Removing the config entry deletes that history.
- **Estimated tests remaining** rounds the current test reagent volume divided by mean usage down to whole tests. The mean exposes a sample count. **Estimated reagent exhaustion** is the first scheduled test predicted to have insufficient reagent. **Estimated reagent remaining duration** shows the days until that test at the last accepted poll. Both assume regular intervals. Manual mode or a schedule change can leave them unknown until a scheduled test establishes the interval again.

## Polling

Use the integration options for each device. Values are in minutes.

| Setting | Default | Allowed range |
| --- | ---: | ---: |
| Normal interval | 60 | 10–360 |
| Delay after scheduled start | 50 | 40–120 |
| Retry interval | 10 | 5–60 |

After a valid read, the earlier of the normal interval and next scheduled start plus delay determines the next poll, with a one-minute floor. For example, a valid read at 11:55 with a 12:00 test targets 12:50 by default. Other outcomes use the retry interval. **Refresh readings** respects a one-minute minimum between attempts. Frequent requests can cause timeouts.

## Troubleshooting

| Data status | What to check |
| --- | --- |
| valid | Both packets agree. Check the last test time separately. |
| testing | Wait for the test to complete. |
| awaiting_sync | The device may update its replies at different times. Wait for the retry. |
| stale | Check clocks, the last test and the schedule. A past next-test time in manual mode can also trigger this status. |
| unreachable | Check range, active connection support and mobile app connections. A read may have timed out after connecting. |
| invalid | A reading or timestamp could not be decoded. Check the alarm sensors. |

Bluetooth diagnostics show the selected adapter when identifiable, advertisement RSSI, connection time, attempts and consecutive connection failures. A zero failure count does not guarantee successful data retrieval. Home Assistant selects the connection path. For debugging, enable **Raw full packet** and **Raw live packet** in the device's disabled entities. Check their capture times before comparing packets.
