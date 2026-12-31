"""Sensors for Urban Company lock discovery cards."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import UrbanCompanyCoordinator
from urban_company_web.lock_parser import LockCard


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create name and battery entities for each lock."""
    coordinator: UrbanCompanyCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = []
    for lock in coordinator.data.values():
        entities.append(UrbanCompanyNameSensor(coordinator, lock))
        entities.append(UrbanCompanyBatterySensor(coordinator, lock))
    async_add_entities(entities)


class UrbanCompanyLockSensor(CoordinatorEntity[UrbanCompanyCoordinator], SensorEntity):
    """Base sensor for a discovered Urban Company lock."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: UrbanCompanyCoordinator, lock: LockCard) -> None:
        super().__init__(coordinator, context=lock.appliance_id)
        self._appliance_id = lock.appliance_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, lock.appliance_id)},
            name=lock.name,
            manufacturer="Urban Company",
            model="Native smart lock",
        )

    @property
    def lock(self) -> LockCard | None:
        """Return the latest matching lock card."""
        return self.coordinator.data.get(self._appliance_id)

    @property
    def available(self) -> bool:
        """Only report values while the lock is present in fresh API data."""
        return super().available and self.lock is not None


class UrbanCompanyNameSensor(UrbanCompanyLockSensor):
    """Expose the lock title as a diagnostic text sensor."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:door"

    def __init__(self, coordinator: UrbanCompanyCoordinator, lock: LockCard) -> None:
        super().__init__(coordinator, lock)
        self._attr_name = "Lock name"
        self._attr_unique_id = f"{lock.appliance_id}_name"

    @property
    def native_value(self) -> str | None:
        """Return the current website card title."""
        lock = self.lock
        return lock.name if lock else None


class UrbanCompanyBatterySensor(UrbanCompanyLockSensor):
    """Expose the battery percentage included in the lock card description."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:battery"

    def __init__(self, coordinator: UrbanCompanyCoordinator, lock: LockCard) -> None:
        super().__init__(coordinator, lock)
        self._attr_name = "Battery"
        self._attr_unique_id = f"{lock.appliance_id}_battery"

    @property
    def native_value(self) -> float | None:
        """Return the latest battery percentage, if provided by the website."""
        lock = self.lock
        return lock.battery_percent if lock else None
