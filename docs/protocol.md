# Bluetooth protocol notes

These observations apply to the KH Manager on firmware 1.1.1. Byte offsets are zero-based from the start of each notification. Floats are big-endian IEEE 754 binary32. Timestamps contain six binary integers for year since 2000, month, day, hour, minute and second.

The integration subscribes to FF02 and writes two read requests to FF01 with response. Both use the standard Bluetooth base UUID. It waits two seconds after subscribing and three seconds between the full reply and the live request.

| Reply | Request in hex | Reply length |
| --- | --- | ---: |
| Full | `4d00000913000001000a000100` | 88 |
| Live | `4d00010814000000000a0039` | 30 |

## Full reply

| Bytes | Interpretation |
| --- | --- |
| 0–13 | Framing and reply status. See the checks in [alerts.py](../custom_components/kamoer_kh/alerts.py). |
| 14 | Manual 0 or automatic 1 |
| 15–18, 19–22 | KH, pH |
| 23–26, 27–30 | KH upper and lower limits |
| 31–36 | Last test start |
| 37 | 0x40 observed with a pH fault. Relationship to other alarms unconfirmed. |
| 38–41, 42–45 | Test reagent capacity and remaining mL |
| 46–49, 50–53 | KH Rise capacity and remaining mL |
| 54, 55 | Testing flag and Keep KH setting |
| 56–59, 60–63 | Tank volume and cumulative seawater use in mL, displayed in litres |
| 64 | Waste monitoring enabled |
| 65–68, 69–72 | Waste capacity and used volume in mL |
| 73–76, 77–80 | pH lower and upper limits |
| 81–86 | Next scheduled test |
| 87 | Calibration reminders |

Calibration masks are 0x01 for seawater, 0x02 for KH Rise and 0x04 for pH. After calibrating pH, seawater and KH Rise in that order, the observed values were 0x03, 0x02 and 0x00. All four Home Assistant calibration indicators cleared.

## Live reply

| Bytes | Interpretation |
| --- | --- |
| 0–13 | Framing and reply status |
| 14–17, 18–21 | KH, pH |
| 22 | Unconfirmed. Observed as 0 during a fault in manual mode. |
| 23–26 | Unsigned big-endian alarm mask |
| 27 | 0 idle, 1 manual, 2 automatic, 3 abnormal KH test, 4 abnormal KH retest |
| 28 | Progress percentage |
| 29 | Unknown |

| Mask | Meaning | Evidence |
| --- | --- | --- |
| 0x0010 | Test reagent exhausted | App logic |
| 0x0020 | KH Rise reagent exhausted | App logic |
| 0x0040 | pH sensor fault | App logic, real fault and Home Assistant |
| 0x0100 | Drip sensor fault | App logic |
| 0x0400 | Wastewater overflow | App logic |

Mappings originated from observations and analysis of Kamoer Remote 2.10.10. The abnormal test labels are provisional. Unknown alarm bits still set Device error. The integration reads alarms from the live reply and avoids interpreting byte 37 as a complete alarm mask.

During a test the full reply can lag behind the live reply. The integration holds the last accepted readings until the flags indicate completion, the values match and the timestamps pass validation. An equipment alarm can coexist with an older valid result.
