"""WLED presets per light (4.0).

A WLED device has its presets on a select entity of its own (not in the effect list of the light).
The select is found over the device of the light, not by name. A preset replaces color and
brightness of the scene for this light, like an effect does.

Modified by firepinn (2026): gradients on WLED segments (WledGradients, used by gradient.py).
"""

import asyncio
import logging
from itertools import combinations

import aiohttp

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.color import color_xy_to_RGB

_LOGGER = logging.getLogger(__name__)

WLED_PLATFORM = "wled"
PRESET_KEY = "preset"
UNUSABLE = ("unavailable", "unknown")


def is_wled(hass: HomeAssistant, light_entity_id: str) -> bool:
    entry = er.async_get(hass).async_get(light_entity_id)
    return entry is not None and entry.platform == WLED_PLATFORM


def preset_select(hass: HomeAssistant, light_entity_id: str) -> str | None:
    """The preset select of the WLED device this light belongs to."""
    registry = er.async_get(hass)
    entry = registry.async_get(light_entity_id)
    if entry is None or entry.platform != WLED_PLATFORM or not entry.device_id:
        return None
    for other in er.async_entries_for_device(registry, entry.device_id):
        if other.domain != "select" or other.platform != WLED_PLATFORM:
            continue
        if other.translation_key == PRESET_KEY or str(other.unique_id).endswith("_" + PRESET_KEY):
            return other.entity_id
    return None


def preset_list(hass: HomeAssistant, light_entity_id: str) -> list[str]:
    """The presets saved on the WLED device of this light (empty: no WLED light or no presets)."""
    select = preset_select(hass, light_entity_id)
    state = hass.states.get(select) if select else None
    if state is None or state.state == "unavailable":
        return []
    return [option for option in (state.attributes.get("options") or []) if option]


async def apply_light_presets(hass: HomeAssistant, light_presets, light_entity_ids) -> list[str]:
    """Lights with a WLED preset show it instead of the colors and brightness of the scene.

    Returns the lights without a preset; those go on as before. A preset the device does not
    have (any more) is ignored: the light then gets the scene.
    """
    if not light_presets:
        return list(light_entity_ids)
    done = []
    for entity_id in light_entity_ids:
        preset = light_presets.get(entity_id)
        if not preset or preset not in preset_list(hass, entity_id):
            continue
        state = hass.states.get(entity_id)
        if state is None or state.state != "on":
            await hass.services.async_call("light", "turn_on", {"entity_id": entity_id}, blocking=False)
        await hass.services.async_call(
            "select", "select_option",
            {"entity_id": preset_select(hass, entity_id), "option": preset},
            blocking=False,
        )
        done.append(entity_id)
    return [entity_id for entity_id in light_entity_ids if entity_id not in done]


# Gradients on WLED segments (gradient lamps, added by firepinn). A segment has three color slots;
# effect 65 "Palette" with palette 4 "* Color Gradient" blends them along the segment. The light
# entity of the WLED integration sets only the first slot, so the gradient goes to the JSON API of
# the device whose host the WLED config entry holds.
MAX_COLORS = 3
FX_SOLID = "Solid"  # effect name of WLED effect 0, set through the light entity
FX_PALETTE = 65
PAL_COLOR_GRADIENT = 4
# Palette effect sliders of current WLED (0.15, 16.x): ix 128 would show the palette exactly once, but
# the effect wraps it (index 240-255 blends from the last color back to the first, so the strip would
# end in its first color again); 120 maps the strip to index 0-239. c1 is the rotation: 128 turns the
# palette by 90 degrees, which shows one color on a 1D strip, 0 keeps it along the strip.
PALETTE_SIZE = 120
TIMEOUT = 5


def segment_of(hass: HomeAssistant, light_entity_id: str) -> tuple[str, int, bool] | None:
    """(host, segment id, only segment) of a WLED segment light; None for other lights.

    The WLED integration gives segment lights the unique id <mac>_<segment>; the main light of a
    device (brightness only, there from two segments on) has the unique id <mac>. None as well when
    the WLED config entry is not loaded: its host may be stale then.
    """
    registry = er.async_get(hass)
    entry = registry.async_get(light_entity_id)
    if entry is None or entry.platform != WLED_PLATFORM or entry.domain != "light" or not entry.config_entry_id:
        return None
    mac, _, segment = str(entry.unique_id).rpartition("_")
    if not mac or not segment.isdigit():
        return None
    config_entry = hass.config_entries.async_get_entry(entry.config_entry_id)
    if config_entry is None or config_entry.state is not ConfigEntryState.LOADED:
        return None
    host = config_entry.data.get("host")
    if not host:
        return None
    # segments the device no longer has keep their (unavailable) entities: they do not count
    segments = [
        other for other in er.async_entries_for_config_entry(registry, entry.config_entry_id)
        if other.domain == "light" and str(other.unique_id).startswith(mac + "_")
        and str(other.unique_id).rpartition("_")[2].isdigit()
        and (state := hass.states.get(other.entity_id)) is not None and state.state != "unavailable"
    ]
    return host, int(segment), len(segments) <= 1


def gradient_colors(colors, ordered: bool = False) -> list:
    """Up to three colors for a WLED segment.

    ordered (a strip placed on the room canvas): the colors along the strip, first, middle and last,
    in their order. Otherwise the three colors of the preset that differ most, the most different one
    in the middle: two similar colors next to each other look like one long piece of the strip.
    Repeated colors count once (presets often end with their first color again).
    """
    colors = list(dict.fromkeys(tuple(c) for c in colors))
    if len(colors) <= 1:
        return colors
    if ordered:
        if len(colors) > MAX_COLORS:
            colors = [colors[0], colors[(len(colors) - 1) // 2], colors[-1]]
        return colors

    def distance(a, b):
        return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5

    if len(colors) > MAX_COLORS:
        best = max(
            combinations(range(len(colors)), MAX_COLORS),
            key=lambda idx: min(distance(colors[i], colors[j]) for i, j in combinations(idx, 2)),
        )
        colors = [colors[i] for i in best]
    if len(colors) == MAX_COLORS:
        middle = max(range(3), key=lambda i: sum(distance(colors[i], colors[j]) for j in range(3) if j != i))
        ends = [c for i, c in enumerate(colors) if i != middle]
        colors = [ends[0], colors[middle], ends[1]]
    return colors


def color_slots(rgb_colors) -> list:
    """The three color slots of a segment for these colors, the first color at the start of the strip.

    Palette "* Color Gradient" is built from all three slots, the third at the start of the strip and
    the first at the end, so the colors go in reversed. Two colors get their blend in the middle slot:
    with only two slots sent, the third would keep the color of an earlier scene.
    """
    rgb_colors = [list(c) for c in rgb_colors]
    if len(rgb_colors) == 2:
        first, last = rgb_colors
        rgb_colors = [first, [round((a + b) / 2) for a, b in zip(first, last)], last]
    return rgb_colors[::-1]


class WledGradients:
    """Sends gradients to WLED segments over the JSON API of the device."""

    def __init__(self, hass: HomeAssistant):
        self.hass = hass
        self._failing: set[str] = set()  # hosts whose last request failed: logged once, not every cycle

    async def async_apply(self, entity_id: str, segment, colors, brightness, transition, ordered=False) -> bool:
        """Show the colors as a gradient on the segment. False if WLED could not be reached."""
        host, segment_id, only = segment
        colors = gradient_colors(colors, ordered)
        if len(colors) < 2 or brightness == 0:
            return False  # one color or brightness 0: the light entity does it
        seg = {
            "id": segment_id, "on": True,
            "col": color_slots(color_xy_to_RGB(float(x), float(y)) for x, y in colors),
            # set every time: a segment keeps the slider values of earlier effects
            "fx": FX_PALETTE, "pal": PAL_COLOR_GRADIENT, "sx": 0, "ix": PALETTE_SIZE, "c1": 0, "o1": False, "o2": False,
        }
        payload = {"on": True, "seg": [seg]}
        if brightness is not None:
            # only segment: the brightness of the light entity is the brightness of the whole device
            if only:
                payload["bri"] = int(brightness)
            else:
                seg["bri"] = int(brightness)
        if transition is not None:
            payload["tt"] = round(float(transition) * 10)  # tenths of a second, only for this change
        try:
            session = async_get_clientsession(self.hass)
            async with asyncio.timeout(TIMEOUT):
                async with session.post(f"http://{host}/json/state", json=payload) as response:
                    response.raise_for_status()
        except (aiohttp.ClientError, TimeoutError) as err:
            log = _LOGGER.debug if host in self._failing else _LOGGER.warning
            log("Gradient for %s could not be sent to WLED at %s, it gets one color: %s", entity_id, host, err)
            self._failing.add(host)
            return False
        if host in self._failing:
            self._failing.discard(host)
            _LOGGER.info("WLED at %s takes gradients again", host)
        return True
