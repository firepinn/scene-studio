# Lights of a scene

A scene (or a single `apply_preset` / `start_dynamic_scene` call) does not have to treat all lights
the same. In the scene editor, the section **Light details** lists every light of the scene with
one short line: what this light does differently from the scene. Closed, the section sums it up
(*2 with effect · 1 off*). The list can be searched.

<img src="../img/scene-lights.png" width="320" alt="Light details: one row per light">

Tap a light to open its own mask:

<img src="../img/scene-light-detail.png" width="320" alt="The mask of one light">

| In the mask of a light | Field | Effect |
|---|---|---|
| **Scene color** / **Effect** / **WLED preset** / **Off** | `light_effects`, `light_presets`, `light_brightness: 0` | What the light shows: the colors of the scene, one of its [own effects](#effects-of-a-light), a [preset of its WLED device](#wled-presets), or nothing (off when the scene starts). *Effect* and *WLED preset* only appear for lights that have them |
| **Own brightness** | `light_brightness` | Own brightness for this light, e.g. 5 % for a long LED strip. *as the scene* = scene brightness |
| **Optional** | `optional` | Takes part only if the light is on when the scene starts, joins later when it is turned on |
| **Don't control** | `exclude` | The scene does not touch this light: it is neither turned on nor off nor changed. The light stays in the list as *not controlled* |
| **As one light** | `keep_groups` | All lights of a light group get the same color. Turn the switch off to control them light by light again |
| **Role with music** | `music.roles` | Only in music scenes: **Main** shows only the main color, **Accent** only the accent colors of the album cover. See [Music scenes](Music%20scenes.md#main-and-accent-lights) |

## Brightness per light, 0 % = off

`light_brightness` maps lights to a brightness in percent (0–100) and overrides the scene
brightness for them – for static and dynamic scenes and for [lamp modes](Lamp%20modes.md).

A light with **0 %** is turned off when the scene starts, so a room looks the same no matter which
scene ran before. This only happens at the start: the light can be turned on again afterwards. An
optional light with 0 % that is turned on joins the scene with the scene brightness. A lamp mode
ignores 0 % and turns the lamp on with the scene brightness. Excluded lights are never touched.

## Areas and exclude

A scene can target a whole area (or device, floor, label) and leave single lights out with
`exclude`. Excluding a light group also excludes its members. New lights in the area are part of
the scene automatically.

Since Home Assistant 2026.11 the target picker can exclude targets itself (**Exclude target**, or
the details of an area). Scene Studio follows these exclusions too – for lights, devices, areas,
floors and labels – in the services, in saved scenes and in the list of lights. They are stored in
the target as an `exclude` block:

```yaml
targets:
  area_id: [office, hallway]
  exclude:
    entity_id: [light.office_ceiling, light.hallway_ceiling]
```

Both kinds of exclusion can be used together. **Don't control** in the list of lights is Scene
Studio's own and also works with older versions of Home Assistant.

When lights come from an area, device, floor or label, Zigbee2MQTT/Govee segment lights
(`*_segment_<n>`) are skipped, otherwise they would fight with their main light. Light groups of the
area are resolved to their members. Lights and groups listed in `entity_id` are used as they are.

## Light groups as one light

With `keep_groups`, a light group is controlled as **one light** instead of light by light: all
members get the same color, and in a dynamic scene the group changes as a whole. Use it for
fixtures that consist of several lights, e.g. two strips left and right of a TV. In the editor,
groups whose lights are all part of the scene are offered under **Light groups**.

HA Group helpers publish their members as `entity_id`; Zigbee2MQTT groups publish
`group_entities`. Scene Studio resolves both to their member lights by default, so a preset on a
Zigbee2MQTT group spreads across its members. To control it as one light – one command to the
group, one color – turn on **As one light** for the group under **Light groups** in the editor, or
add it to `keep_groups` in a service call.

## Gradient lamps

Lamps that show several colors at once – Philips Hue gradient lamps like **Signe**, **Play
gradient** or the **gradient light strip** connected to Zigbee2MQTT – get **all colors of the preset
as a gradient** instead of one color. The gradient starts with the color the lamp would get and runs
smoothly through the others (up to 5). In a dynamic scene the gradient changes with every step, in a
[music scene](Music%20scenes.md) the lamp shows the colors of the cover.

Scene Studio finds these lamps by itself in the device list of Zigbee2MQTT; there is nothing to set
up. Home Assistant's light entity knows only one color, so the gradient is sent to Zigbee2MQTT over
MQTT. In the scene editor, gradient lamps are marked *gradient* under **Light details**, and
**All colors on gradient lamps** (section **Colors**) switches it off for the scene (`gradient: false`):
the lamps then get one color like any other lamp. Without Zigbee2MQTT (e.g. Hue Bridge) the lamps get one color as before.

The colors of the gradient are exactly the colors of the preset, as saturated as on the other lamps.
(Up to 3.3, gradients came out pale: Zigbee2MQTT reads gradient colors without the usual sRGB gamma.)

### WLED strips

Segments of [WLED](https://kno.wled.ge/) strips (the light entities of the WLED integration) are
gradient lamps too. The light entity of WLED sets only the first of the three color slots of a
segment, so Scene Studio sends the colors to the WLED JSON API of the device, at the host of its WLED
integration (only while that integration is loaded). The segment gets the effect **Palette** with the
palette **\* Color Gradient**, which blends its three color slots along the strip:

- **Colors:** the three colors of the preset that differ most (a color the preset repeats counts
  once), the most different one in the middle, so two similar colors never merge into one long piece
  of the strip. They run along the strip in the order of the preset. A preset with two colors fills
  the middle slot with their blend. A strip placed on the [room canvas](Room%20canvas.md) keeps the
  colors of its place, from start to end.
- **Sliders:** the palette stands still, along the strip (rotation 0), shown once without blending back
  to its first color at the end (size 120 of 255: the effect would otherwise wrap the last part of
  the palette back to the start). They are set every time, because a segment keeps the sliders of
  earlier effects.
- **Brightness and transition:** a strip with several segments gets a gradient and a brightness per
  segment; a strip with one segment takes the brightness for the whole device. The transition of the
  scene is used for this change only.
- **One color:** presets with one color switch a segment to the effect **Solid** through the WLED
  integration, so the gradient of the last scene does not stay around the new color. Deep colors
  apply as on other lights; [soft fade](Soft%20fade.md) applies once the segment shows Solid (the
  switch from a gradient to Solid itself is not faded).
- **Fallback:** if WLED cannot be reached, the segment gets its one color through the WLED integration
  instead (logged once per device). An unavailable segment is not sent a gradient.

A WLED preset or an effect chosen for the light ([WLED presets](#wled-presets),
[Effects of a light](#effects-of-a-light)) still wins over the gradient. The main light of a strip
with several segments (brightness only) is not a gradient lamp. `gradient: false` gives WLED
segments one color as before.

Tested with WLED 16.0.1 on 1D strips; the slider meanings are those of WLED 0.15 and later.

## Effects of a light

A lamp can show its own **effect** instead of the colors of the preset, e.g. a Nanoleaf, Govee or
WLED effect. In the mask of the light choose **Effect** and pick one from the list (it can be
searched). The choice only appears for lights that report effects.

A light with an effect gets the effect instead of its color and brightness. **Don't control** and
**Off** still win: such a light does not get the effect. Optional lights get the preset as before.

In a dynamic scene the effect is set once when the scene starts; the light then leaves the dynamic
scene and keeps its effect. In the service call `scene_studio.apply_preset` and `start_dynamic_scene`
and in saved scenes, the effects are given as `light_effects`, a map from light to effect name:

```yaml
light_effects:
  light.office_ceiling: Moonlight
```

To switch a lamp off with a scene use **Off**, not **Don't control**.

## WLED presets

WLED keeps its presets (what you saved in the WLED app, playlists included if saved as a preset) on
a `select` entity of its own, not among the effects of the light. Scene Studio finds that entity
over the WLED device of the light – there is nothing to set up and no naming rule. For lights of
the WLED integration the mask of the light then offers **WLED preset** with the presets of the device.

A preset replaces color and brightness of the scene for this light, like an effect: the light is
turned on if needed and the preset is selected. If light and preset are both set, the preset wins.
A preset the device no longer has is ignored; the light then gets the scene. In a dynamic scene the
preset is selected once at the start and the light leaves the color loop.

```yaml
light_presets:
  light.wled_strip: Fireplace
```

In [music scenes](Music%20scenes.md#effects-by-cover-color) effects and presets can also depend on
the color of the album cover.

## Optional lights

Lights in `optional` take part **only if they are on** when the scene starts. A light that is off
stays off. If it is turned on later (e.g. with a button) while the scene is still active, it joins:

- **Static scene:** it gets a color of the same preset (random, different from its current color).
- **Dynamic scene:** it gets a color of the preset and then changes along with the scene
  (with per-light timing on its own schedule).

The scene counts as active as long as at least one other light of the scene is on and no other
scene was started on the same lights; a dynamic scene must still be running. If the light is
turned on alone in a dark room, it is left as it is. The active scene is kept in memory only, a
restart of Home Assistant forgets it.

Typical use: a decorative panel that is usually off, but should match the room when switched on.

## Example

```yaml
action: scene_studio.save_scene
data:
  name: Living room everyday
  preset_id: e71b2ef3-1b15-4c4b-b036-4b3d6efe58f8
  targets:
    area_id: living_room
  exclude:
    - light.tv_ambilight
  keep_groups:
    - light.tv_wall
  optional:
    - light.deco_panel
  light_brightness:
    light.living_room_strip: 5
    light.reading_lamp: 0
```

`exclude`, `keep_groups`, `optional`, `light_brightness`, `light_effects` and `light_presets` also
work for `apply_preset` and `start_dynamic_scene`.
