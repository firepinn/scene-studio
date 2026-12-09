# Modified by andrejem (2026): optional brightness per light (light_brightness), runtime presets,
# gradient lamps get the preset colors as gradient (gradient.py), main and accent lights of music
# scenes take their colors from their own part of the preset (roles, pools), soft fade (3.8) for
# lights that jump to a new color instead of fading (soft_fade.py), options for deep colors (3.9, deep_color).
# Modified by firepinn (2026): WLED segments are gradient lamps (wled.py) and get the effect Solid for
# one color; a gradient that could not be sent falls back to the normal one-color call.

import voluptuous as vol
import asyncio
import logging
from .file_utils import PRESET_DATA, RUNTIME_PRESETS
from .color_management import *
from .color_temperature import find_closest_ct_match
from .util import light_brightness_for, resolve_entity_ids
from .const import DOMAIN
from .gradient import gradient_colors
from . import wled
from .data import find_data

_LOGGER = logging.getLogger(__name__)


def _role_for(hass, entity_id, roles):
    """Role of a light in a music scene (main / accent): its own or the one of a group it is part of."""
    role = roles.get(entity_id)
    if role is None:
        for key, value in roles.items():
            if key != entity_id and entity_id in resolve_entity_ids(hass, key):
                return value
    return role


async def apply_preset(
    hass,
    preset_id,
    light_entity_ids,
    transition,
    shuffle,
    smart_shuffle,
    brightness_override=None,
    light_brightness=None,
    gradient=True,
    saturation=None,
    brighten_deep=None,
    lighten_deep=None,
    spatial=None,
):
    preset_data = RUNTIME_PRESETS.get(preset_id)
    for preset in [] if preset_data else PRESET_DATA.get("presets", []):
        if preset.get("id") == preset_id:
            preset_data = preset
            break

    if not preset_data:
        raise vol.Invalid(f"Preset '{preset_id}' not found.")

    brightness = brightness_override if brightness_override else preset_data.get("bri", 255)
    # music scenes (3.6): a dark cover without colors gives white light at a part of the brightness;
    # the next cover is applied without it, so the lights get brighter again
    dim = preset_data.get("dim")

    preset_colors = [(light["x"], light["y"]) for light in preset_data["lights"]]
    # color intensity of the scene (Scene Studio 3.5): applied on top of the preset, also for music colors
    preset_colors = adjust_saturation(preset_colors, saturation)

    randomized_colors = None
    if shuffle:
        randomized_colors = get_randomized_colors(preset_colors, len(light_entity_ids))
        random.shuffle(light_entity_ids) # While this _should_ be redundant, the result somehow feels better with it in place

    # Music scenes (3.6): lights with a role use only the main or the accent colors of the cover.
    # Presets without roles (everything else) are not affected.
    roles = preset_data.get("roles") or {}
    pools = {
        role: adjust_saturation([tuple(c) for c in colors], saturation)
        for role, colors in (preset_data.get("pools") or {}).items() if role in ("main", "accent") and colors
    } if roles else {}
    role_index = {}

    # Room canvas (4.0): lights with a place on a room plan get the color the picture has there.
    # Without "spatial" or without places nothing changes.
    placed = {}
    runtime = find_data(hass)
    if spatial and len(preset_colors) > 1 and runtime is not None:
        own = {}
        for entity_id in light_entity_ids if pools else ():
            pool = pools.get(_role_for(hass, entity_id, roles))
            if pool:
                own[entity_id] = pool
        placed = await runtime.room_plans.async_assign(preset_data, light_entity_ids, preset_colors, spatial, own)

    tasks = []

    for index, entity_id in enumerate(light_entity_ids):
        light_params = {
            "brightness": light_brightness_for(hass, entity_id, light_brightness, brightness),
            "transition": transition,
            "entity_id": entity_id,
        }
        if dim and light_params["brightness"]:
            light_params["brightness"] = max(1, round(light_params["brightness"] * dim))
        hass_state = hass.states.get(entity_id)
        if not hass_state:
            continue

        role = _role_for(hass, entity_id, roles) if pools else None
        pool = pools.get(role)
        if entity_id in placed:
            next_color = placed[entity_id]["color"]
        elif pool:
            current_color = hass_state.attributes.get("xy_color", None)
            if shuffle and smart_shuffle and current_color is not None:
                next_color = get_next_smart_random_color(current_color, pool)
            elif shuffle:
                next_color = get_random_color(pool)
            else:
                next_color = get_next_color(role_index.get(role, 0), pool)
            role_index[role] = role_index.get(role, 0) + 1
        elif shuffle:
            current_color = hass_state.attributes.get("xy_color", None)

            if current_color is not None and smart_shuffle:
                next_color = get_next_smart_random_color(current_color, preset_colors)
            elif randomized_colors is not None and index < len(randomized_colors):
                next_color = randomized_colors[index]
            else:
                next_color = get_random_color(preset_colors)
        else:
            next_color = get_next_color(index, preset_colors)

        supported_color_modes = hass_state.attributes.get("supported_color_modes", "")
        # rgbww (e.g. WiZ): without it such lights only got a white tone instead of the color
        color_support = any(mode in supported_color_modes for mode in ["xy", "hs", "rgb", "rgbw", "rgbww"])
        temp_support = "color_temp" in supported_color_modes
        brightness_support = "brightness" in supported_color_modes

        gradients = runtime.gradient if gradient and runtime is not None else None
        # an unavailable lamp gets the normal call: a gradient would only wait for the timeout
        available = hass_state.state != "unavailable"
        if (color_support and available and gradients is not None and len(preset_colors) > 1
                and gradients.is_gradient(entity_id)):
            # A gradient lamp shows all colors of the preset, starting with the one it would get
            strip = placed.get(entity_id, {}).get("strip")
            tasks.append(_gradient_or_one_color(
                hass, gradients, strip or gradient_colors(preset_colors, next_color), bool(strip),
                light_params, next_color, brighten_deep, lighten_deep,
            ))
            continue

        solid = False
        if color_support:
            # deep colors (3.9): more brightness and/or some white for colors that give little light
            light_params["xy_color"], light_params["brightness"] = deep_color(
                next_color, light_params["brightness"], brighten_deep, lighten_deep,
            )
            # a WLED segment showing a gradient or another effect switches to Solid for one color
            solid = (available and gradients is not None and hass_state.attributes.get("effect") != wled.FX_SOLID
                     and gradients.needs_solid(entity_id))
            if solid:
                light_params["effect"] = wled.FX_SOLID
        elif temp_support:
            light_params["color_temp_kelvin"] = find_closest_ct_match(next_color[0], next_color[1])
        elif brightness_support:
            pass # Nothing to add to the payload. Brightness is already part of it
        else:
            continue # Not turning on the light since it neither supports color nor color temperature and not even dimming

        soft = find_data(hass)
        # a change of effect is not faded: the steps would run on the gradient of the last scene
        if not solid and soft is not None and soft.soft_fade.fade(light_params):
            continue  # Scene Studio fades this light itself, in steps (runs in the background)

        task = hass.services.async_call(
            "light",
            "turn_on",
            light_params,
            blocking=False,
        )
        tasks.append(task)

    await asyncio.gather(*tasks)


async def _gradient_or_one_color(hass, gradients, colors, ordered, light_params, next_color, brighten_deep, lighten_deep):
    """Send the gradient; if it could not be sent, the lamp gets its one color like any other lamp."""
    entity_id = light_params["entity_id"]
    if await gradients.async_apply(entity_id, colors, light_params["brightness"], light_params["transition"], ordered):
        return
    params = dict(light_params)
    params["xy_color"], params["brightness"] = deep_color(next_color, params["brightness"], brighten_deep, lighten_deep)
    await hass.services.async_call("light", "turn_on", params, blocking=False)


async def apply_light_effects(hass, light_effects, light_entity_ids, transition):
    """Lights with an effect show it instead of the colors and brightness of the preset.

    Returns the lights without an effect; those get the preset as before.
    """
    if not light_effects:
        return list(light_entity_ids)
    effect_ids = [entity_id for entity_id in light_entity_ids if light_effects.get(entity_id)]
    for entity_id in effect_ids:
        await hass.services.async_call(
            "light", "turn_on",
            {"entity_id": entity_id, "effect": light_effects[entity_id], "transition": transition},
            blocking=False,
        )
    return [entity_id for entity_id in light_entity_ids if entity_id not in effect_ids]
