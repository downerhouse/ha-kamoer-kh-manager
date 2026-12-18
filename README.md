<img src="custom_components/kamoer_kh/brand/icon.png" width="88" align="right" alt="KH water drop">

# Kamoer KH Manager for Home Assistant

Read alkalinity, pH and equipment warnings directly over Bluetooth. Set up your own alerts even when the Kamoer cloud is unavailable.

**Local polling · Read-only · Multiple aquariums · No cloud credentials**

I built this after missing important notifications during cloud outages. The integration reads the latest values from an already configured KH Manager. It leaves testing, dosing, calibration and settings under your control on the device or in the Kamoer app.

## What you can monitor

| Question | Start with these entities |
| --- | --- |
| Did the latest test run? | Last test start, Next test, Testing, Test type |
| Can I use this reading? | KH, pH, Data valid, Last validated, Device error |
| What needs attention? | Calibration required and Device error each list active issues |
| When will I need more reagent? | Estimated tests remaining, average consumption and estimated exhaustion |
| Is the connection reliable? | Selected adapter, signal strength and consecutive failures |

**Compatibility** — Developed with two KH Managers running firmware 1.1.1 and ESPHome Bluetooth proxies. Both reported the same firmware. Hardware revisions are unconfirmed. Other models and firmware versions need testing.

## Install

You need a working [Home Assistant Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/) and a connectable Bluetooth adapter or [active ESPHome proxy](https://esphome.io/components/bluetooth_proxy/) within range. One proxy can serve several nearby devices. For separate rooms, place a proxy near each aquarium if needed.

### HACS custom repository

1. Open HACS and select **Custom repositories** from the menu.
2. Enter `https://github.com/downerhouse/ha-kamoer-kh-manager` and choose **Integration**.
3. Add the repository, find **Kamoer KH Manager** in HACS and download it.
4. Restart Home Assistant.

[HACS custom repository guide](https://www.hacs.xyz/docs/faq/custom_repositories/)

### Manual installation

Download and extract the repository. Copy the folder [custom_components/kamoer_kh](custom_components/kamoer_kh) into the Home Assistant configuration directory under `custom_components`. Check that `custom_components/kamoer_kh/manifest.json` exists alongside the other integration files. Restart Home Assistant.

### Connect your aquarium

1. Disconnect the mobile app from local Bluetooth if it has an active session.
2. In **Settings → Devices & services**, select the discovered device or use **Add integration → Kamoer KH Manager**.
3. Select the device and confirm. Repeat for each aquarium. Give each device a distinct name.
4. Check **Data status** and **Last test start** against the display. Forecasts need observations of completed tests before they can appear.

Upgrading from a manual development build? Back up your configuration, replace the integration folder and restart. Keep your existing config entries to preserve device identity and reagent history.

## Before creating an alert

A successful Bluetooth read can return an older test. A probe fault can occur after that test. Check the test time and the device alarms separately. Polling can miss short-lived events. Avoid relying on these readings alone for dosing decisions.

- [Sensors, polling and troubleshooting](docs/guide.md)
- [Example alert](examples/alert.yaml) and [dashboard card](examples/card.yaml) — replace the sample entity IDs with your own.
- [Bluetooth protocol and verification notes](docs/protocol.md)
- [Contributing and running tests](CONTRIBUTING.md) · [Change history](CHANGELOG.md) · [MIT licence](LICENSE)

Independent community project. Kamoer has not endorsed this integration.
