"""Constants for the Suzuki Connect (EU) API.

Values reverse-engineered from the official EU app (suzuki.app.a025.SzkCnnctEur).
The client_id / client_secret are app-level identifiers shared by every install,
not per-user secrets — the same model the Toyota/Kia/Hyundai HA integrations use.
See ../docs/API.md for the full map.
"""
from __future__ import annotations

# EU production. Pre-prod uses *.sc.pre-eur.connect.suzuki; dev *.suzukiconnect.info.
BASE_URL = "https://en01cs.sc.eur.connect.suzuki"

CLIENT_ID = "ADFEF11CFE9F4E17A224CCF3AD652"
CLIENT_SECRET = "Mofra6j4HkQNf1sZEgCg5eKGPHjRiZJ1"

# The server rejects logins below a minimum appVer (error 400007, "A new
# version of the app is available"). Raised to 1.0.54 for Android in Nov 2026.
APP_VERSION = "1.0.54"
USER_AGENT = "okhttp/4.12.0"
DEFAULT_DEVICE_NAME = "HomeAssistant"
DEFAULT_LANGUAGE = "EN"

# Endpoints
EP_LOGIN = "/api/sconnectapp/login/token"
EP_VEHICLE_DETAILS = "/api/profile/vehicleDetailsAuth"
EP_DASHBOARD = "/api/dashboard/dashboardOauth"
EP_VEHICLE_HEALTH = "/api/dashboard/vehicleHealthStatus/{contract_id}"
EP_LOGOUT = "/api/logout"
# Extended data (request formats from the decompiled app; see docs/API.md)
EP_DRIVING_HISTORY = "/api/trip/drivingHistory/{month}"   # month: yyyy-MM
EP_CHARGING_HISTORY = "/api/v2/remoteCharge/charging_history"
EP_CHARGE_SCHEDULES = "/api/v2/remoteCharge/getAllSchedules"
EP_CLIMATE_SCHEDULES = "/api/v2/climate_control_schedule/getAll/{contract_id}"
EP_SUBSCRIPTION = "/api/subscription/getStatus/{contract_id}"

# grant types / login
GRANT_PASSWORD = "password"
GRANT_REFRESH = "refresh_token"
OVERRIDE_OFF = "0"
OVERRIDE_FORCE = "1"  # evicts the currently-logged-in device
# Minimum seconds between forced (override) logins. If the phone app reclaims
# the session again within this window we fail the poll instead of evicting it
# again, so the two devices can't ping-pong. Independent of the poll interval:
# with fast polling, polls simply fail (data goes stale, no reauth) until the
# cooldown ends, so the phone is evicted at most once per cooldown.
FORCED_LOGIN_COOLDOWN = 300.0
# Per-request timeout (seconds). Home Assistant's shared session has none, so
# without this aiohttp's 5-minute default could stall a whole poll cycle.
REQUEST_TIMEOUT = 30.0

# Known application error codes
ERR_ANOTHER_ACTIVE_LOGIN = 400008
ERR_APP_VERSION_OUTDATED = 400007

# Charging status values seen in charge_st (to be expanded as observed)
CHARGE_ST_NOT_CHARGING = 0
