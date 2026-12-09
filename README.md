<p align="center"><img src="https://raw.githubusercontent.com/andrejem/scene-studio/main/assets/logo/scene-studio.svg" width="120" alt="Scene Studio"></p>

<h1 align="center">Scene Studio</h1>

Light scenes for **every** light in Home Assistant – no bridge, no vendor lock-in, no account.
Pick one of 120+ color presets or make your own from colors or a photo, save scenes for your rooms, let the
colors drift slowly as dynamic scenes, let the lights follow the album cover of your music and put
each room on your dashboard with the room card.

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=andrejem&repository=scene-studio&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open Scene Studio in the Marketplace."></a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=scene_studio"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Open your Home Assistant instance and start setting up Scene Studio."></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=andrejem&repository=scene-studio&category=integration"><img src="https://img.shields.io/badge/Marketplace-Scene%20Studio-41BDF5.svg" alt="In the Home Assistant Marketplace"></a>
  <a href="https://github.com/andrejem/scene-studio/releases"><img src="https://img.shields.io/github/v/release/andrejem/scene-studio?label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.7%2B-41BDF5.svg" alt="Home Assistant 2026.7+">
  <a href="https://github.com/andrejem/scene-studio/blob/main/LICENSE"><img src="https://img.shields.io/github/license/andrejem/scene-studio" alt="License"></a>
</p>

<table>
  <tr>
    <td width="33%"><img src="https://raw.githubusercontent.com/andrejem/scene-studio/main/img/panel-scenes.png" alt="Scenes by room"></td>
    <td width="33%"><img src="https://raw.githubusercontent.com/andrejem/scene-studio/main/img/scene-editor.png" alt="Scene editor"></td>
    <td width="33%"><img src="https://raw.githubusercontent.com/andrejem/scene-studio/main/img/room-card.png" alt="Room card"></td>
  </tr>
  <tr>
    <td align="center">Scenes by room</td>
    <td align="center">Scene editor</td>
    <td align="center">Room card</td>
  </tr>
</table>

## Features

| | |
|---|---|
| **Presets for any light** | 120+ built-in color presets, applied to lights, groups, areas, floors or labels. Lights that can only do white get the matching color temperature. |
| **Saved scenes** | Preset + lights + settings stored in Home Assistant, each one a `scene.*` entity for dashboards, automations and voice. [Saved scenes](https://github.com/andrejem/scene-studio/blob/main/docs/Saved%20scenes.md) |
| **Panel** | Scenes grouped by room, presets with search and favorites, a scene editor that shows the essentials and keeps the rest in sections, running dynamic scenes at a glance. **Arrange** scenes by drag and drop – the same order in every room if you like, room cards follow it. Phone and desktop, light and dark theme, English and German. [Panel](https://github.com/andrejem/scene-studio/blob/main/docs/Panel.md) |
| **Dynamic scenes** | The colors drift slowly between the lights. With **per-light timing** every light changes on its own schedule. [Per-light timing](https://github.com/andrejem/scene-studio/blob/main/docs/Per-light%20timing.md) |
| **Lights of a scene** | Brightness per light, lights that only join when they are on, lights the scene does not control, light groups as one light. Gradient lamps (e.g. Hue Signe in Zigbee2MQTT) and WLED strips show all colors of the preset. Lamps with effects (Nanoleaf, Govee, WLED) can show one of their own effects instead, WLED lights also a preset saved on the device. Every light has its own small mask in the editor. [Lights of a scene](https://github.com/andrejem/scene-studio/blob/main/docs/Lights%20of%20a%20scene.md) |
| **Lamp modes** | Give one lamp another scene of the room while the rest keeps going. [Lamp modes](https://github.com/andrejem/scene-studio/blob/main/docs/Lamp%20modes.md) |
| **Soft fade** | For lights that jump to a new color instead of fading: Scene Studio fades them itself, in small steps around the color wheel. Set once per light, used by every scene. [Soft fade](https://github.com/andrejem/scene-studio/blob/main/docs/Soft%20fade.md) |
| **Step through the scenes of a room** | One action for buttons: next or previous scene of a room in the order of the panel, for the whole room or one lamp only; scenes only for motion light can be skipped. [Services](https://github.com/andrejem/scene-studio/blob/main/docs/Services.md#step_room_scene) |
| **Time of day scenes** | One scene that starts another scene depending on the time of day – day, dusk, night or your own time windows, set by the sun, by the clock or both, so one setting works in summer and winter. It can change by itself while the lights are on, and step to the next scene when started again quickly (like a Hue switch) or by an action. [Time of day scenes](https://github.com/andrejem/scene-studio/blob/main/docs/Time%20of%20day.md) |
| **Room canvas** | Place the lights of a room on a plan once. Scenes then spread the colors like in the picture of the preset – by the place of each light instead of by chance – and dynamic scenes move the picture through the room. Works with every light, your own photos and music scenes. [Room canvas](https://github.com/andrejem/scene-studio/blob/main/docs/Room%20canvas.md) |
| **Music scenes** | The lights take the colors of the album cover that is playing and change with every new cover. They can start by themselves when music starts or follows you into another room, and return to their state before when the music stops. A scene can also take the music of any room. You choose whether the largest areas or the most vivid colors of the cover count, and which lights show the main color and which the accents. Lights with effects or WLED presets can react to the color of the cover – fire for red covers, an ocean for blue ones. [Music scenes](https://github.com/andrejem/scene-studio/blob/main/docs/Music%20scenes.md) |
| **Own presets** | Pick colors (color or white tones, like the Hue app) or let a photo give them – no JSON, no restart. Built-in presets can get other colors or another default brightness, or be hidden. **Color intensity** per scene makes any preset more vivid or paler; **Deep colors** keeps the room bright when a scene turns deep red or blue. [Own presets](https://github.com/andrejem/scene-studio/blob/main/docs/Scene%20from%20photo.md) |
| **Room card** | One card per room: brightness slider, scene tiles with pictures (in the order set in the panel, the active scene outlined), light rows. Built from the area automatically, visual editor. [Room card](https://github.com/andrejem/scene-studio/blob/main/docs/Room%20card.md) |

## Installation

### Marketplace

Scene Studio is in the Home Assistant **Marketplace** (Home Assistant 2026.11 and newer; before, it
was called HACS – the steps are the same there).

1. **Settings → Marketplace**, search for **Scene Studio** and download it, or use this button:

   [![Open your Home Assistant instance and open Scene Studio in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=andrejem&repository=scene-studio&category=integration)

2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Scene Studio**, or use this button:

   [![Open your Home Assistant instance and start setting up Scene Studio.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=scene_studio)

If Scene Studio does not show up in the search, add it from its link: **Settings → Marketplace →
Add from link** → `andrejem/scene-studio` (the Marketplace asks you to connect GitHub for this). In
HACS: menu (⋮) → **Custom repositories** → `https://github.com/andrejem/scene-studio`, type
**Integration**.

### Manual

Copy `custom_components/scene_studio` into the `custom_components` folder of your Home Assistant
configuration, restart Home Assistant and add the integration as above.

Requires Home Assistant 2026.7 or newer.

### Coming from Scene Presets?

Scene Studio is a separate integration and can be installed next to Scene Presets. It brings your
saved scenes, own presets and scene entities (with the same entity IDs and areas) over in one step:
[Coming from Scene Presets](https://github.com/andrejem/scene-studio/blob/main/docs/Coming%20from%20Scene%20Presets.md).

## Quick start

1. Open **Scene Studio** in the sidebar and switch to the **Presets** tab.
2. Under **Apply to**, choose a room (area) or a few lights.
3. Tap presets to try them on your lights. **Once** applies the colors, **Dynamic** keeps them moving.
4. Click **Save as scene**, give it a name and a room, **Save**.
5. Your scene is now in the **Scenes** tab and a `scene.*` entity: use it on a dashboard (or add the
   [room card](https://github.com/andrejem/scene-studio/blob/main/docs/Room%20card.md)), in automations or with voice assistants.

![Panel on a wide screen](https://raw.githubusercontent.com/andrejem/scene-studio/main/img/panel-desktop-light.png)

## Automations

Every saved scene is a scene entity, so an automation only needs `scene.turn_on`. The scene editor
shows the entity ID with a **Copy** button under *Use in automations*.

```yaml
action: scene.turn_on
target:
  entity_id: scene.living_room_relax
```

All services (`apply_preset`, `start_dynamic_scene`, `save_scene`, `activate_saved_scene`, …) are
described in the [service reference](https://github.com/andrejem/scene-studio/blob/main/docs/Services.md). Preset IDs are listed in the
[preset overview](https://github.com/andrejem/scene-studio/blob/main/custom_components/scene_studio/assets/Readme.md).

## Good to know about dynamic scenes

- A dynamic scene stops by itself once all of its lights are turned off.
- Starting a dynamic scene on a light that is already part of another one stops the other one.
- Lights of a dynamic scene that you turn off are not turned on again by it.
- Many lights with very short intervals can put a lot of load on a Zigbee network.
- Lights react with different delays; a longer transition hides that.
- Dynamic scenes do not survive a restart of Home Assistant (saved scenes do – start them again).
- The first step of a dynamic scene always uses a 0.5 s transition and no smart shuffle, so the
  result is instant and all colors of the preset get into the rotation.

## Documentation

| Page | Content |
|---|---|
| [Panel](https://github.com/andrejem/scene-studio/blob/main/docs/Panel.md) | Scenes tab (arrange scenes), presets tab (new presets, hidden presets), scene editor |
| [Saved scenes](https://github.com/andrejem/scene-studio/blob/main/docs/Saved%20scenes.md) | Scene entities, saving and editing, services |
| [Lights of a scene](https://github.com/andrejem/scene-studio/blob/main/docs/Lights%20of%20a%20scene.md) | Brightness per light, effects, WLED presets, only if on, leave out, groups as one light, areas |
| [Lamp modes](https://github.com/andrejem/scene-studio/blob/main/docs/Lamp%20modes.md) | Another scene for single lamps of a room |
| [Soft fade](https://github.com/andrejem/scene-studio/blob/main/docs/Soft%20fade.md) | Fades in steps for lights that jump to a new color |
| [Music scenes](https://github.com/andrejem/scene-studio/blob/main/docs/Music%20scenes.md) | Colors from the album cover, effects by cover color, starting by itself, examples |
| [Time of day scenes](https://github.com/andrejem/scene-studio/blob/main/docs/Time%20of%20day.md) | Day, dusk, night and own time windows by sun and clock, scenes that follow them |
| [Room canvas](https://github.com/andrejem/scene-studio/blob/main/docs/Room%20canvas.md) | Colors by the place of the lights in the room, moving pictures |
| [Per-light timing](https://github.com/andrejem/scene-studio/blob/main/docs/Per-light%20timing.md) | Dynamic scenes where every light has its own rhythm |
| [Smart shuffle](https://github.com/andrejem/scene-studio/blob/main/docs/Smart%20Shuffle.md) | How colors are spread over the lights |
| [Own presets](https://github.com/andrejem/scene-studio/blob/main/docs/Scene%20from%20photo.md) | Presets from colors or photos, changing built-in presets |
| [Custom presets](https://github.com/andrejem/scene-studio/blob/main/docs/Custom%20Presets.md) | Presets as JSON files (for developers) |
| [Room card](https://github.com/andrejem/scene-studio/blob/main/docs/Room%20card.md) | Dashboard card, all options |
| [Services](https://github.com/andrejem/scene-studio/blob/main/docs/Services.md) | All services and their fields |
| [Coming from Scene Presets](https://github.com/andrejem/scene-studio/blob/main/docs/Coming%20from%20Scene%20Presets.md) | Import of scenes, presets and scene entities |

## Credits and license

Scene Studio is based on [Scene Presets](https://github.com/Hypfer/hass-scene_presets) by
[Sören Beye (Hypfer)](https://github.com/Hypfer). The built-in presets, the color logic and the
dynamic scene engine are his work. The pictures of the presets are photos from Unsplash and Wikimedia
Commons, and the colors of each preset are taken from its photo; photographers and licenses are listed
in the [image credits](https://github.com/andrejem/scene-studio/blob/main/custom_components/scene_studio/assets/CREDITS.md).

Licensed under the [Apache License 2.0](https://github.com/andrejem/scene-studio/blob/main/LICENSE); see [NOTICE](https://github.com/andrejem/scene-studio/blob/main/NOTICE) for the attribution and the
list of changes.
