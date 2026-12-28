"""Base entity for Suzuki Connect."""
from __future__ import annotations

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SuzukiConnectCoordinator, VehicleData

# Entities that make no sense on the other kind of car. Without a
# known fuel type nothing is hidden.
EV_ONLY = frozenset({
    "state_of_charge", "range", "remaining_charge_time", "energy_remaining",
    "energy_to_target", "last_charge", "charging", "charger_connected",
    "battery_preconditioning", "charge_schedule", "charging_history",
    "battery_capacity", "charge_target",
})
FUEL_ONLY = frozenset({"fuel_level", "fuel_range"})
# Off by default upstream, but reported by petrol cars.
FUEL_ENABLED = frozenset({"average_consumption", "headlights", "hazard", "handbrake"})


def is_fuel_car(vehicle) -> bool:
    return bool(vehicle.fuel_type) and not vehicle.is_ev


def only_supported(coordinator, async_add_entities):
    """Wrap async_add_entities, dropping what the car can't report."""
    unwanted = {
        f"{cid}_{key}"
        for cid, vehicle in coordinator.vehicles.items()
        for key in (EV_ONLY if is_fuel_car(vehicle) else FUEL_ONLY)
    }

    def add(entities, *args, **kwargs):
        async_add_entities(
            [e for e in entities if e.unique_id not in unwanted], *args, **kwargs
        )

    return add


def tidy_registry(hass, entry, coordinator) -> None:
    """Fuel cars: forget EV entities, enable the useful hidden ones."""
    registry = er.async_get(hass)
    fuel = [cid for cid, v in coordinator.vehicles.items() if is_fuel_car(v)]
    unwanted = {f"{cid}_{key}" for cid in fuel for key in EV_ONLY}
    enable = {f"{cid}_{key}" for cid in fuel for key in FUEL_ENABLED}
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.unique_id in unwanted:
            registry.async_remove(item.entity_id)
        elif (
            item.unique_id in enable
            and item.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        ):
            registry.async_update_entity(item.entity_id, disabled_by=None)


class SuzukiConnectEntity(CoordinatorEntity[SuzukiConnectCoordinator]):
    """Common device info / availability for one vehicle's entities."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SuzukiConnectCoordinator, contract_id: int, key: str
    ) -> None:
        super().__init__(coordinator)
        vehicle = coordinator.vehicles[contract_id]
        self._contract_id = contract_id
        self._attr_unique_id = f"{contract_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(contract_id))},
            manufacturer="Suzuki",
            name=vehicle.brand or "Suzuki",
            model=vehicle.brand,
            serial_number=vehicle.vin,  # None unless a real VIN is present
            hw_version=vehicle.generation,
        )

    @property
    def contract_id(self) -> int:
        return self._contract_id

    @property
    def available(self) -> bool:
        return super().available and self._vehicle_data is not None

    @property
    def _vehicle_data(self) -> VehicleData | None:
        return self.coordinator.data.vehicles.get(self._contract_id)

    @property
    def _status(self):
        """The latest status; None until this car has reported once."""
        vdata = self._vehicle_data
        return vdata.status if vdata else None
