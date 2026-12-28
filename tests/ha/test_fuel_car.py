"""Petrol/hybrid Vitara: real field values from a live G2.2 car."""
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.suzuki_connect.const import DOMAIN
from custom_components.suzuki_connect.pysuzukiconnect.models import _bool_int, _num
from fake_session import PASSWORD, load_fixture

CID = 999999


def test_sentinel():
    assert _num(-999) is None and _num("-999") is None and _bool_int(-999) is None
    assert _num("-998") == -998 and _num("72.9") == 72.9


def _petrol(be):
    v = load_fixture("vehicles.json")
    v["result"]["data"]["VEHICLE_DATA"]["SECONDARY_VEHICLE_LIST"][0].update(
        FUEL_TYPE="PETROL", BrandCode="VITARA")
    d = load_fixture("dashboard.json")
    d["result"]["data"]["DASHBOARD_DATA"]["user_data"].update(
        fuel="72.9", driving_range=394, driving_range_unit="km", mileage="233",
        charge_st=-999, currentChargeLevel=-999, remainingChargingTime=-999,
        prbrk_st="1", averageConsumption="6.2", averageConsumptionUnit="L/100km")
    for path, body in (("/api/profile/vehicleDetailsAuth", v), (None, d)):
        for (method, p), _ in list(be.session.routes.items()):
            if p == path or (path is None and "dashboard" in p.lower() and method == "POST"):
                be.session.route(method, p, lambda c, b=body: (200, b) if be.authorised(c) else (401, {}))


async def test_fuel_car_entities(hass, patch_session):
    _petrol(patch_session)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="owner@example.com", version=1, minor_version=2,
        data={"email": "owner@example.com", "password": PASSWORD, "device_id": "d",
              "device_name": "HA", "contract_ids": [CID]},
        options={"enable_extended": True})
    entry.add_to_hass(hass)
    reg = er.async_get(hass)
    # what the unpatched version left behind
    reg.async_get_or_create("sensor", DOMAIN, f"{CID}_state_of_charge", config_entry=entry)
    reg.async_get_or_create("sensor", DOMAIN, f"{CID}_average_consumption", config_entry=entry,
                            disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    reg.async_get_or_create("binary_sensor", DOMAIN, f"{CID}_headlights", config_entry=entry,
                            disabled_by=er.RegistryEntryDisabler.USER)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    ids = {e.unique_id.split("_", 1)[1]: e for e in er.async_entries_for_config_entry(reg, entry.entry_id)}
    state = lambda k: hass.states.get(ids[k].entity_id)
    assert state("fuel_level").state == "72.9"
    assert float(state("fuel_range").state) == 394
    assert state("average_consumption").attributes["unit_of_measurement"] == "L/100km"
    assert not {"state_of_charge", "range", "charging", "charger_connected", "battery_capacity",
                "charge_target", "last_charge", "charging_history"} & set(ids)
    assert ids["headlights"].disabled_by is er.RegistryEntryDisabler.USER


async def test_ev_unchanged(hass, patch_session):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="owner@example.com", version=1, minor_version=2,
        data={"email": "owner@example.com", "password": PASSWORD, "device_id": "d",
              "device_name": "HA", "contract_ids": [CID]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    keys = {e.unique_id.split("_", 1)[1] for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert {"state_of_charge", "range", "charging"} <= keys and not {"fuel_level", "fuel_range"} & keys


def test_month_fuel():
    from types import SimpleNamespace as T

    from custom_components.suzuki_connect.sensor import _month_fuel

    trip = lambda d, c, u="L/100km": T(distance=d, average_consumption=c, average_consumption_unit=u)
    assert _month_fuel([trip(100, 6.0), trip(50, 8.0), trip(None, 5.0)]) == 10.0
    assert _month_fuel([trip(100, 4.0, "miles/kWh")]) is None
    assert _month_fuel([]) is None
