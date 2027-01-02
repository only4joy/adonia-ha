from __future__ import annotations

import base64
import io

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector, EntitySelector, EntitySelectorConfig, FileSelector, FileSelectorConfig,
    NumberSelector, NumberSelectorConfig, NumberSelectorMode, SelectOptionDict, SelectSelector,
    SelectSelectorConfig, SelectSelectorMode, TextSelector, TextSelectorConfig, TextSelectorType,
    TimeSelector,
)

from .api import AdoniaAuthError, AdoniaClient, AdoniaError
from .const import CHILD, COLORS, DEFAULTS, DOMAIN, SYMBOLS
from .rules import ages_of, groups_of

SCHEMA = vol.Schema({
    vol.Required(CONF_USERNAME): str,
    vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
})


class AdoniaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return AdoniaOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry):
        return {CHILD: ChildFlow}

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
            self._abort_if_unique_id_configured()
            client = AdoniaClient(async_get_clientsession(self.hass),
                                  user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
            try:
                await client.login()
            except AdoniaAuthError:
                errors["base"] = "invalid_auth"
            except AdoniaError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title="Adonia", data=user_input)
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)


def _number(low, high, unit="%", mode=NumberSelectorMode.SLIDER):
    return NumberSelector(NumberSelectorConfig(
        min=low, max=high, step=1, unit_of_measurement=unit, mode=mode))


def _select(options, multiple=False, key=None):
    return SelectSelector(SelectSelectorConfig(
        options=[SelectOptionDict(value=v, label=label) for v, label in options],
        multiple=multiple, mode=SelectSelectorMode.DROPDOWN,
        **({"translation_key": key} if key else {})))


def _action():
    return SelectSelector(SelectSelectorConfig(
        options=["block", "volume"], translation_key="quiet_action",
        mode=SelectSelectorMode.LIST))


def _quiet_fields(values):
    return {
        vol.Required("quiet_start", default=values["quiet_start"]): TimeSelector(),
        vol.Required("quiet_end", default=values["quiet_end"]): TimeSelector(),
        vol.Required("quiet_action", default=values["quiet_action"]): _action(),
        vol.Required("quiet_volume", default=values["quiet_volume"]): _number(1, 60),
    }


class AdoniaOptionsFlow(config_entries.OptionsFlow):
    """Settings for everybody: quiet time and sleep timer."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            for key in ("quiet_volume", "sleep_1", "sleep_2", "sleep_3"):
                user_input[key] = int(user_input[key])
            return self.async_create_entry(data=user_input)
        values = {**DEFAULTS, **self.config_entry.options}
        minutes = _number(1, 180, "min", NumberSelectorMode.BOX)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Required("quiet_enabled", default=values["quiet_enabled"]): BooleanSelector(),
            **_quiet_fields(values),
            **{vol.Required(k, default=values[k]): minutes for k in ("sleep_1", "sleep_2", "sleep_3")},
        }))


def _shrink(hass, upload_id: str) -> str:
    """Small square JPEG as data URL, without the photo's metadata."""
    from PIL import Image, ImageOps

    with process_uploaded_file(hass, upload_id) as path, Image.open(path) as image:
        small = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"), (160, 160))
        out = io.BytesIO()
        small.save(out, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


class ChildFlow(config_entries.ConfigSubentryFlow):
    """Add or change one child."""

    def __init__(self) -> None:
        self._data: dict = {}

    async def async_step_user(self, user_input=None):
        return await self._profile("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        if not self._data:
            self._data = dict(self._get_reconfigure_subentry().data)
        return await self._profile("reconfigure", user_input)

    async def _profile(self, step, user_input):
        errors = {}
        if user_input is not None:
            upload = user_input.pop("upload", None)
            remove = user_input.pop("remove_picture", False)
            picture = None if remove else self._data.get("picture")
            if upload:
                try:
                    picture = await self.hass.async_add_executor_job(_shrink, self.hass, upload)
                except (OSError, ValueError):
                    errors["upload"] = "bad_image"
            # A cleared list is left out by the form.
            empty = {"categories": [], "ages": [], "hidden": []}
            self._data = {**self._data, **empty, **user_input, "picture": picture}
            for key in ("start_volume", "max_volume"):
                self._data[key] = int(self._data[key])
            if self._data["start_volume"] > self._data["max_volume"]:
                errors["start_volume"] = "above_max"
            if not errors:
                return await self.async_step_quiet()
        values = {"name": "", "symbol": "🦊", "color": "#6d28d9", "start_volume": 20,
                  "max_volume": 40, "enforce_max": True, "categories": [], "ages": [],
                  "hidden": [], **self._data}
        albums = await self._albums()
        names = {a["number"]: a["title"] for a in albums}

        def choices(key, read):
            # Keep what is already chosen, even if the catalog cannot be loaded.
            found = sorted({v for a in albums for v in read(a)} | set(values[key]))
            return [(v, v) for v in found]

        hidden = sorted(set(names) | set(values["hidden"]), key=lambda n: names.get(n, n))
        schema = {
            vol.Required("name", default=values["name"]): TextSelector(),
            vol.Required("symbol", default=values["symbol"]): _select(
                (s, f"{s} {label}") for s, label in SYMBOLS.items()),
            vol.Optional("upload"): FileSelector(FileSelectorConfig(accept="image/*")),
        }
        if values.get("picture"):
            schema[vol.Optional("remove_picture", default=False)] = BooleanSelector()
        schema.update({
            vol.Required("color", default=values["color"]): _select(COLORS.items()),
            vol.Required("speaker", default=values.get("speaker", vol.UNDEFINED)):
                EntitySelector(EntitySelectorConfig(domain="media_player")),
            vol.Required("start_volume", default=values["start_volume"]): _number(1, 100),
            vol.Required("max_volume", default=values["max_volume"]): _number(1, 100),
            vol.Required("enforce_max", default=values["enforce_max"]): BooleanSelector(),
            vol.Optional("categories", description={"suggested_value": values["categories"]}):
                _select(choices("categories", groups_of), True),
            vol.Optional("ages", description={"suggested_value": values["ages"]}): _select(choices("ages", ages_of), True),
            vol.Optional("hidden", description={"suggested_value": values["hidden"]}):
                _select([(n, names.get(n, n)) for n in hidden], True),
        })
        return self.async_show_form(step_id=step, data_schema=vol.Schema(schema), errors=errors)

    async def _albums(self):
        client = self.hass.data.get(DOMAIN)
        try:
            albums = await client.albums() if client else []
        except AdoniaError:
            return []
        return [a for a in albums if not a.get("isAgeRestricted")]

    async def async_step_quiet(self, user_input=None):
        if user_input is not None:
            user_input["quiet_volume"] = int(user_input["quiet_volume"])
            data = {**self._data, **user_input}
            if self.source == "reconfigure":
                return self.async_update_and_abort(
                    self._get_entry(), self._get_reconfigure_subentry(),
                    data=data, title=data["name"])
            return self.async_create_entry(title=data["name"], data=data)
        values = {**DEFAULTS, "quiet_mode": "global", **self._data}
        return self.async_show_form(step_id="quiet", data_schema=vol.Schema({
            vol.Required("quiet_mode", default=values["quiet_mode"]): SelectSelector(
                SelectSelectorConfig(options=["global", "own", "off"], translation_key="quiet_mode",
                                     mode=SelectSelectorMode.LIST)),
            **_quiet_fields(values),
        }))
