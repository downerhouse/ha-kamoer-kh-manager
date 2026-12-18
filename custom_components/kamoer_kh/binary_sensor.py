from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from .alerts import CALIBRATION, ALARMS
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .sensor import device_info

# The full and live replies can arrive independently.
SUMMARIES = {
    "calibration_required": ("Calibration required", CALIBRATION, "calibration_mask"),
    "device_error": ("Device error", ALARMS, "alarm_mask"),
}


async def async_setup_entry(hass,entry,async_add_entities):
    entities = [KamoerBinary(entry,'testing','Testing'),KamoerBinary(entry,'data_valid','Data valid'),KamoerBinary(entry,'keep_kh','Keep KH enabled'),KamoerBinary(entry,'waste_monitoring','Wastewater monitoring enabled')]
    for key, name in (*CALIBRATION.values(), *ALARMS.values()):
        entities.append(KamoerBinary(entry, key, name, problem=True))
    for key, (name, _, _) in SUMMARIES.items():
        entities.append(KamoerBinary(entry, key, name, problem=True))
    async_add_entities(entities)

class KamoerBinary(CoordinatorEntity,BinarySensorEntity):
    _attr_has_entity_name=True
    def __init__(self,entry,key,name,problem=False):
        super().__init__(entry.runtime_data)
        self.key=key
        if problem:
            self._attr_device_class = BinarySensorDeviceClass.PROBLEM
        self._attr_name=name
        self._attr_unique_id=f"{entry.data['address']}_{key}"
        self._attr_device_info=device_info(entry)
    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        if self.key in SUMMARIES:
            _, group, mask = SUMMARIES[self.key]
            if mask not in data:
                return None
            active = [name for key, name in group.values() if data.get(key)]
            if self.key == "device_error":
                unknown = int(data["unmapped_alarm_bits"], 16)
                while unknown:
                    bit = unknown & -unknown
                    active.append(f"Unidentified alarm 0x{bit:08X}")
                    unknown ^= bit
            return {"active_issues": active, "active_count": len(active), mask: data[mask]}
        for group, packet, mask in (
            (CALIBRATION, "raw_full_packet", "calibration_mask"),
            (ALARMS, "raw_live_packet", "alarm_mask"),
        ):
            if mask in data and any(self.key == key for key, _ in group.values()):
                return {mask: data[mask], "captured_at": data[packet + "_at"].isoformat()}
        return None

    @property
    def is_on(self):
        data = self.coordinator.data
        if self.key in SUMMARIES:
            _, group, mask = SUMMARIES[self.key]
            if mask not in data:
                return None
            # Report any live alarm, even one without a label. Only the
            # three known calibration bits have an established purpose.
            if self.key == "device_error":
                return int(data[mask], 16) != 0
            return any(data[key] for key, _ in group.values())
        return data.get(self.key)
    @property
    def available(self):
        return super().available and self.is_on is not None
