from homeassistant.helpers.entity import EntityCategory
from homeassistant.components.sensor import SensorEntity, SensorStateClass, SensorDeviceClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

SENSORS=[('kh','KH','dKH'),('ph','pH',None),('kh_upper','KH upper threshold','dKH'),('kh_lower','KH lower threshold','dKH'),('ph_upper','pH upper threshold',None),('ph_lower','pH lower threshold',None),('test_capacity','Test reagent capacity','mL'),('test_remaining','Test reagent remaining','mL'),('test_percent','Test reagent remaining percentage','%'),('rise_capacity','KH rise reagent capacity','mL'),('rise_remaining','KH rise reagent remaining','mL'),('rise_percent','KH rise reagent remaining percentage','%'),('tank_volume','Tank volume','L'),('seawater_used','Seawater consumed','L'),('last_test','Last test start',None),('next_test','Next test',None),('mode','Operating mode',None),('progress','Test progress','%'),('status','Data status',None),('last_validated','Last validated',None)]

SENSORS += [('waste_capacity','Wastewater container capacity','mL'),('waste_used','Wastewater accumulated volume','mL'),('waste_percent','Wastewater container full','%')]

DIAGNOSTICS=[('bluetooth_adapter','Bluetooth selected adapter',None),('bluetooth_rssi','Bluetooth advertisement RSSI','dBm'),('bluetooth_connect_time','Bluetooth connection time','ms'),('bluetooth_last_connection','Last successful connection',None),('bluetooth_last_attempt','Last connection attempt',None),('bluetooth_failures','Consecutive connection failures',None),('poll_interval','Current polling interval','min'),('next_retrieval','Next scheduled data retrieval',None)]

SENSORS += [
    ("test_last_usage", "Last test reagent consumption", "mL"),
    ("test_mean_usage", "Average reagent consumption per test", "mL"),
    ("test_count_left", "Estimated tests remaining", "tests"),
    ("test_days_left", "Estimated reagent remaining duration", "d"),
    ("test_exhaustion", "Estimated reagent exhaustion", None),
]

SENSORS.append(("test_type", "Test type", None))
DIAGNOSTICS.append(("alarm_mask", "Raw alarm bitmask", None))

PACKETS = (
    ("raw_full_packet", "Raw full packet", None),
    ("raw_live_packet", "Raw live packet", None),
)
PACKET_KEYS = {spec[0] for spec in PACKETS}


def device_info(entry):
    return DeviceInfo(identifiers={(DOMAIN,entry.data['address'])},name=entry.title,manufacturer='Kamoer',model='KH Manager')

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([KamoerSensor(entry,*spec) for spec in SENSORS+DIAGNOSTICS+list(PACKETS)])

class KamoerSensor(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    def __init__(self,entry,key,name,unit):
        super().__init__(entry.runtime_data)
        self.key=key
        self._attr_name=name
        self._attr_native_unit_of_measurement=unit
        self._attr_unique_id=f"{entry.data['address']}_{key}"
        self._attr_device_info=device_info(entry)
        if key in PACKET_KEYS:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False
        elif key == 'alarm_mask' or key.startswith('bluetooth_') or key in ('poll_interval','next_retrieval'):
            self._attr_entity_category=EntityCategory.DIAGNOSTIC
        if key in ('test_exhaustion','last_validated','bluetooth_last_connection','bluetooth_last_attempt','next_retrieval'):
            self._attr_device_class=SensorDeviceClass.TIMESTAMP
        elif key in ("test_last_usage", "test_mean_usage", "test_days_left", "test_count_left"):
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_suggested_display_precision = 0 if key == "test_count_left" else 2
            if key == "test_days_left":
                self._attr_device_class = SensorDeviceClass.DURATION
        elif key=='bluetooth_rssi':
            self._attr_device_class=SensorDeviceClass.SIGNAL_STRENGTH
            self._attr_state_class=SensorStateClass.MEASUREMENT
        elif key=='bluetooth_connect_time':
            self._attr_device_class=SensorDeviceClass.DURATION
        elif key in ('kh','ph','test_remaining','rise_remaining','test_percent','rise_percent','waste_used','waste_percent'):
            self._attr_state_class=SensorStateClass.MEASUREMENT
            self._attr_suggested_display_precision=2
    @property
    def native_value(self):
        value=self.coordinator.data.get(self.key)
        if self.key in ('last_test','next_test') and value is not None:
            return value.strftime('%d %b %Y, %H:%M')
        return value

    @property
    def available(self):
        if self.key in PACKET_KEYS or self.key in ("test_type", "alarm_mask"):
            return super().available and self.native_value is not None
        if self.key in ('waste_used','waste_percent'):
            return super().available and self.coordinator.data.get('waste_monitoring') is True
        return super().available

    @property
    def extra_state_attributes(self):
        if self.key in ("test_type", "alarm_mask"):
            data = self.coordinator.data
            if self.key not in data:
                return None
            attrs = {"captured_at": data["raw_live_packet_at"].isoformat()}
            if self.key == "test_type":
                attrs["stage"] = data["stage"]
            else:
                attrs["unmapped_bits"] = data["unmapped_alarm_bits"]
            return attrs
        if self.key in ("test_mean_usage", "test_count_left", "test_days_left", "test_exhaustion"):
            data = self.coordinator.data
            attrs = {"sample_count": data.get("test_samples", 0)}
            if self.key in ("test_days_left", "test_exhaustion"):
                attrs["assumed_interval_hours"] = data.get("test_interval_hours")
            return attrs
        if self.key in PACKET_KEYS:
            data = self.coordinator.data
            if self.key not in data:
                return None
            value = data[self.key]
            attrs = {
                "captured_at": data[self.key + "_at"].isoformat(),
                "length_bytes": len(value) // 2,
                "data_status": data["status"],
            }
            if self.key == "raw_full_packet":
                # Offset 37 remains unidentified.
                attrs["byte_37_hex"] = value[74:76]
                attrs["byte_87_hex"] = value[-2:]
                attrs["byte_87_binary"] = format(int(value[-2:], 16), "08b")
            return attrs
        if self.key in ('last_test','next_test'):
            value=self.coordinator.data.get(self.key)
            return {'timestamp':value.isoformat()} if value is not None else None
        return None
