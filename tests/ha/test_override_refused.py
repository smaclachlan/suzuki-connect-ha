"""Server that refuses override=1 and allows one session (upstream #24)."""
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType

from custom_components.suzuki_connect.const import DOMAIN
from fake_session import PASSWORD, error_envelope

USER_INPUT = {"email": "owner@example.com", "password": PASSWORD, "device_name": "HomeAssistant"}
LOGIN = "/api/sconnectapp/login/token"


def _strict(be):
    orig = be._login

    def login(call):
        form = call["data"]
        if form["grant_type"] != "refresh_token":
            if form["override"] == "1":
                be.logins.append("1")
                return 400, error_envelope(400002, "Invalid Input Data - Override value")
            if be.valid_access or be.valid_refresh:
                be.logins.append("0")
                return 505, error_envelope(400008, "", "Another device is logged in")
        return orig(call)

    be.session.route("POST", LOGIN, login)


async def _configure(hass):
    r = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER})
    return await hass.config_entries.flow.async_configure(r["flow_id"], USER_INPUT)


async def test_setup_works_with_one_session(hass, patch_session):
    _strict(patch_session)
    r = await _configure(hass)
    await hass.async_block_till_done()
    assert r["type"] is FlowResultType.CREATE_ENTRY
    entry = r["result"]
    assert entry.state is ConfigEntryState.LOADED
    assert patch_session.logins == ["1", "0"]  # one session, no second login
    # a restart must reuse the saved session
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.state is ConfigEntryState.LOADED
    assert patch_session.logins == ["1", "0"]


async def test_phone_logged_in_is_reported_as_such(hass, patch_session):
    _strict(patch_session)
    patch_session.valid_access.add("phone")
    r = await _configure(hass)
    assert r["errors"] == {"base": "another_active_login"}
