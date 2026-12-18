"""Best-effort connection diagnostics; never influence measurement reads."""
import logging
from homeassistant.components import bluetooth
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)

class ConnectionDiagnostics:
    def __init__(self, hass, address):
        self.hass = hass
        self.address = address
        self.values = {'bluetooth_failures': 0}
        self._connected = False

    def attempt(self):
        self._connected = False
        self.values['bluetooth_last_attempt'] = dt_util.utcnow()

    def connected(self, device, elapsed):
        self._connected = True
        self.values.update(bluetooth_last_connection=dt_util.utcnow(),
                           bluetooth_connect_time=round(elapsed*1000),
                           bluetooth_failures=0, bluetooth_adapter=None,
                           bluetooth_rssi=None)
        try:
            # Match the selected BLEDevice, not the globally strongest advertisement.
            candidates = bluetooth.async_scanner_devices_by_address(
                self.hass, self.address, connectable=True)
            matches = [c for c in candidates if c.ble_device is device]
            if not matches:
                details = device.details
                if details is not None:
                    matches = [c for c in candidates if c.ble_device.details == details]
            if len(matches) == 1:
                match = matches[0]
                self.values['bluetooth_adapter'] = (getattr(match.scanner, 'name', None)
                                                     or match.scanner.source)
                self.values['bluetooth_rssi'] = match.advertisement.rssi
        except Exception:
            _LOGGER.debug('Bluetooth diagnostic lookup failed', exc_info=True)

    def failed_if_not_connected(self):
        if not self._connected:
            self.values['bluetooth_failures'] += 1
