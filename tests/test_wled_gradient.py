"""WLED segments are gradient lamps: the preset colors go to the JSON API of the device."""

import asyncio

import aiohttp
import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .test_custom_presets import setup, userdata, runtime  # noqa: F401  (fixture and helpers)

PRESET = "940fd864-51e1-4761-95d3-75d4d68835ea"  # Arctic aurora, several colors
BRIGHT = "84ebc26c-9d61-4d25-830c-41ea66f1c325"  # Bright, one color
URL = "http://192.0.2.10/json/state"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def wled_not_loaded_at_the_end(hass):
    """The WLED entries are only marked loaded: unloading them at the end would import the real integration."""
    yield
    for entry in hass.config_entries.async_entries("wled"):
        entry.mock_state(hass, ConfigEntryState.NOT_LOADED)


def test_colors_spread_over_the_gradient():
    from custom_components.scene_studio.wled import gradient_colors

    # the three that differ most, the most different one in the middle
    colors = [(0.1, 0.1), (0.11, 0.11), (0.3, 0.3), (0.5, 0.4)]
    assert gradient_colors(colors) == [(0.3, 0.3), (0.1, 0.1), (0.5, 0.4)]
    arctic = [(0.2133, 0.2632), (0.1876, 0.1952), (0.2582, 0.3596), (0.2133, 0.2632)]
    assert gradient_colors(arctic) == [(0.2133, 0.2632), (0.2582, 0.3596), (0.1876, 0.1952)]
    assert gradient_colors(colors[:2]) == colors[:2]
    # the first color again at the end counts once
    assert sorted(gradient_colors([(0.1, 0.1), (0.2, 0.2), (0.3, 0.3), (0.1, 0.1)])) == [(0.1, 0.1), (0.2, 0.2), (0.3, 0.3)]


def test_a_placed_strip_keeps_its_order():
    from custom_components.scene_studio.wled import gradient_colors

    strip = [(0.1, 0.1), (0.2, 0.2), (0.3, 0.3), (0.4, 0.4), (0.5, 0.4)]
    assert gradient_colors(strip, ordered=True) == [(0.1, 0.1), (0.3, 0.3), (0.5, 0.4)]
    assert gradient_colors(strip[:2], ordered=True) == strip[:2]
    assert gradient_colors([(0.1, 0.1), (0.1, 0.1), (0.3, 0.3)], ordered=True) == [(0.1, 0.1), (0.3, 0.3)]


def test_color_slots_fill_all_three_in_strip_order():
    from custom_components.scene_studio.wled import color_slots

    # the palette puts the third slot at the start of the strip: the colors go in reversed
    assert color_slots([(255, 0, 0), (0, 255, 0), (0, 0, 255)]) == [[0, 0, 255], [0, 255, 0], [255, 0, 0]]
    # two colors: their blend fills the middle slot, so no slot keeps the color of an earlier scene
    assert color_slots([(255, 0, 0), (0, 0, 255)]) == [[0, 0, 255], [128, 0, 128], [255, 0, 0]]


async def _setup(hass, monkeypatch, segments=(0,), loaded=True, effect="Palette"):
    """A WLED device at 192.0.2.10 with these segment lights, plus an ordinary bulb.

    The main light (unique id <mac>, brightness only) exists from two segments on, like in the WLED
    integration. Returns the light.turn_on calls."""
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    calls = []

    async def turn_on(call):
        calls.append(dict(call.data))

    hass.services.async_register("light", "turn_on", turn_on)
    hass.states.async_set("light.bulb", "off", {"supported_color_modes": ["xy", "color_temp"], "color_mode": "xy"})
    await setup(hass, monkeypatch)
    entry = MockConfigEntry(domain="wled", data={"host": "192.0.2.10"},
                            state=ConfigEntryState.LOADED if loaded else ConfigEntryState.SETUP_RETRY)
    entry.add_to_hass(hass)
    ent_reg = er.async_get(hass)
    for segment in segments:
        ent_reg.async_get_or_create("light", "wled", f"aabbccddeeff_{segment}", config_entry=entry,
                                    suggested_object_id=f"strip_{segment}")
        hass.states.async_set(f"light.strip_{segment}", "on", {
            "supported_color_modes": ["rgb"], "color_mode": "rgb", "effect": effect,
            "hs_color": [200, 80], "brightness": 100,
        })
    if len(segments) > 1:
        ent_reg.async_get_or_create("light", "wled", "aabbccddeeff", config_entry=entry,
                                    suggested_object_id="strip_main")
        hass.states.async_set("light.strip_main", "on", {"supported_color_modes": ["brightness"]})
    # other entities of the device are no segments
    ent_reg.async_get_or_create("select", "wled", "aabbccddeeff_palette_0", config_entry=entry)
    return calls


async def _apply(hass, preset, entity_ids, **extra):
    await hass.services.async_call("scene_studio", "apply_preset", {
        "preset_id": preset, "targets": {"entity_id": entity_ids}, **extra}, blocking=True)
    await hass.async_block_till_done()


async def test_segment_gets_a_palette_gradient(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch)
    aioclient_mock.post(URL, json={"success": True})
    gradient = runtime(hass).gradient
    assert gradient.is_gradient("light.strip_0") and not gradient.is_gradient("light.bulb")

    await _apply(hass, PRESET, ["light.strip_0", "light.bulb"], transition=2)
    assert aioclient_mock.call_count == 1
    payload = aioclient_mock.mock_calls[0][2]
    seg = payload["seg"][0]
    assert seg["id"] == 0 and seg["fx"] == 65 and seg["pal"] == 4 and seg["sx"] == 0
    # palette once without the wrap back to its start, along the strip, standing still
    assert seg["ix"] == 120 and seg["c1"] == 0 and seg["o1"] is False and seg["o2"] is False
    assert len(seg["col"]) == 3 and all(len(c) == 3 for c in seg["col"])
    # only segment: the brightness goes to the whole device
    assert "bri" in payload and "bri" not in seg and payload["tt"] == 20 and payload["on"] is True
    assert [c["entity_id"] for c in calls] == ["light.bulb"]


async def test_segments_get_their_own_brightness(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    await _setup(hass, monkeypatch, segments=(0, 1))
    aioclient_mock.post(URL, json={"success": True})
    assert not runtime(hass).gradient.is_gradient("light.strip_main")  # brightness only, no segment

    await _apply(hass, PRESET, ["light.strip_0", "light.strip_1"])
    segs = sorted((call[2]["seg"][0] for call in aioclient_mock.mock_calls), key=lambda s: s["id"])
    assert [s["id"] for s in segs] == [0, 1]
    assert all("bri" in s for s in segs)
    assert all("bri" not in call[2] for call in aioclient_mock.mock_calls)


async def test_a_stale_main_light_does_not_make_two_segments_one(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    # the main light still has a state, but the device has only one segment light left
    await _setup(hass, monkeypatch)
    hass.states.async_set("light.strip_main", "on", {"supported_color_modes": ["brightness"]})
    aioclient_mock.post(URL, json={"success": True})
    await _apply(hass, PRESET, ["light.strip_0"])
    assert "bri" in aioclient_mock.mock_calls[0][2]


async def test_gradient_can_be_switched_off(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch)
    await _apply(hass, PRESET, ["light.strip_0"], gradient=False)
    assert aioclient_mock.call_count == 0 and [c["entity_id"] for c in calls] == ["light.strip_0"]


async def test_one_color_switches_the_segment_to_solid(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch)
    await _apply(hass, BRIGHT, ["light.strip_0"])
    # through the light entity of the WLED integration, not the JSON API
    assert aioclient_mock.call_count == 0
    assert len(calls) == 1 and calls[0]["effect"] == "Solid" and "xy_color" in calls[0]


async def test_a_solid_segment_keeps_deep_colors_and_soft_fade(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch, effect="Solid")
    await runtime(hass).soft_fade.async_set("light.strip_0", 20)
    await _apply(hass, BRIGHT, ["light.strip_0"], transition=1)
    await asyncio.sleep(1.3)
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 0
    assert len(calls) > 1 and all("effect" not in c for c in calls)  # faded in steps, effect left alone


async def test_a_change_to_solid_is_not_faded(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch)  # the segment shows Palette
    await runtime(hass).soft_fade.async_set("light.strip_0", 20)
    await _apply(hass, BRIGHT, ["light.strip_0"], transition=1)
    await asyncio.sleep(1.3)
    await hass.async_block_till_done()
    assert len(calls) == 1 and calls[0]["effect"] == "Solid" and calls[0]["transition"] == 1


async def test_deep_colors_reach_a_solid_segment(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    from custom_components.scene_studio.color_management import deep_color

    calls = await _setup(hass, monkeypatch)
    await _apply(hass, BRIGHT, ["light.strip_0"], brighten_deep=True, lighten_deep=60)
    plain = await _setup_plain_call(hass, monkeypatch)
    xy, _ = deep_color(tuple(plain["xy_color"]), plain["brightness"], True, 60)
    assert tuple(calls[0]["xy_color"]) == tuple(xy)


async def _setup_plain_call(hass, monkeypatch):
    """The call the Bright preset gives without deep colors (light.bulb)."""
    calls = []

    async def turn_on(call):
        calls.append(dict(call.data))

    hass.services.async_register("light", "turn_on", turn_on)
    await _apply(hass, BRIGHT, ["light.bulb"])
    return calls[0]


async def test_falls_back_to_one_color(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock, caplog):
    calls = await _setup(hass, monkeypatch)
    aioclient_mock.post(URL, exc=aiohttp.ClientError())
    await _apply(hass, PRESET, ["light.strip_0"])
    await _apply(hass, PRESET, ["light.strip_0"])
    assert aioclient_mock.call_count == 2
    assert [c["entity_id"] for c in calls] == ["light.strip_0", "light.strip_0"] and "xy_color" in calls[0]
    # an unreachable device is logged once, not on every scene or dynamic cycle
    assert sum("could not be sent to WLED" in r.message for r in caplog.records if r.levelname == "WARNING") == 1


async def test_falls_back_on_a_timeout(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch)
    aioclient_mock.post(URL, exc=TimeoutError())
    await _apply(hass, PRESET, ["light.strip_0"])
    assert [c["entity_id"] for c in calls] == ["light.strip_0"]


async def test_unavailable_segment_gets_the_normal_call(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch)
    hass.states.async_set("light.strip_0", "unavailable", {"supported_color_modes": ["rgb"]})
    await _apply(hass, PRESET, ["light.strip_0"])
    assert aioclient_mock.call_count == 0 and [c["entity_id"] for c in calls] == ["light.strip_0"]


async def test_wled_not_loaded_is_no_gradient_lamp(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    calls = await _setup(hass, monkeypatch, loaded=False)
    assert not runtime(hass).gradient.is_gradient("light.strip_0")
    await _apply(hass, PRESET, ["light.strip_0"])
    assert aioclient_mock.call_count == 0 and [c["entity_id"] for c in calls] == ["light.strip_0"]


async def test_brightness_zero_is_not_sent_as_a_gradient(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    await _setup(hass, monkeypatch)
    aioclient_mock.post(URL, json={"success": True})
    ok = await runtime(hass).gradient.async_apply("light.strip_0", [(0.1, 0.1), (0.5, 0.4)], 0, None)
    assert ok is False and aioclient_mock.call_count == 0


async def test_a_placed_strip_sends_its_colors_in_order(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    await _setup(hass, monkeypatch)
    aioclient_mock.post(URL, json={"success": True})
    strip = [(0.6, 0.3), (0.3, 0.3), (0.15, 0.06)]  # red, white, blue from start to end

    async def assign(preset, entity_ids, colors, spatial, own=None):
        return {"light.strip_0": {"color": strip[0], "strip": strip}}

    monkeypatch.setattr(runtime(hass).room_plans, "async_assign", assign)
    await _apply(hass, PRESET, ["light.strip_0"], spatial={})
    col = aioclient_mock.mock_calls[0][2]["seg"][0]["col"]
    # slot 3 is the start of the strip: red there, blue in slot 1
    assert col[2][0] > col[2][2] and col[0][2] > col[0][0]


async def test_segments_the_device_no_longer_has_do_not_count(hass: HomeAssistant, monkeypatch, userdata, aioclient_mock):
    # segment 1 was removed on the device: its entity stays, unavailable
    await _setup(hass, monkeypatch, segments=(0, 1))
    hass.states.async_set("light.strip_1", "unavailable", {"supported_color_modes": ["rgb"]})
    aioclient_mock.post(URL, json={"success": True})
    await _apply(hass, PRESET, ["light.strip_0"])
    payload = aioclient_mock.mock_calls[0][2]
    assert "bri" in payload and "bri" not in payload["seg"][0]
