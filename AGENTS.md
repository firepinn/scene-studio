# AGENTS.md

Guidance for contributors and coding agents working on this repository.

## About this repository

Scene Studio is a Home Assistant custom integration (domain `scene_studio`) that applies color
presets to any `light` entity, saves scenes as scene entities and brings a panel and a room card.
It is based on [Scene Presets](https://github.com/Hypfer/hass-scene_presets) by Sören Beye and can
be installed next to it; `migrate.py` imports data from Scene Presets (domain `scene_presets`).

## Layout

- `custom_components/scene_studio/` - the integration (Python, no external requirements)
  - `__init__.py` - service registration and schemas
  - `dynamic_scenes.py` - dynamic scene engine (endless loops applying shuffled presets)
    (4.2) a dynamic scene started from a saved scene has `saved_scene_id` in its parameters (set in
    `async_activate_scene` through a context variable); the panel uses it for the running strip and the active tile,
    and falls back to preset and room only without it.
  - `saved_scenes.py` - persistent saved scenes (HA storage) and mapping to service calls
  - `custom_presets.py` - presets created in the panel and overrides of built-in presets, stored in
    `userdata/custom/presets.json` and `userdata/custom/assets/user/`
  - `migrate.py` - import from Scene Presets (saved scenes, own presets, scene entities)
  - `scene.py` - scene platform, one entity per saved scene
  - `optional_lights.py` - optional lights that join an active scene when turned on
  - `gradient.py` - gradient lamps (Hue Signe, Play gradient … in Zigbee2MQTT): found via
    `+/bridge/devices`, mapped to light entities by the IEEE address in the device identifiers;
    `apply_preset` sends them all preset colors as `gradient` over MQTT (option `gradient`, default true)
    WLED segment lights are gradient lamps too (`wled.py`, see there); a gradient that could not be sent
    falls back to the normal one-color `light.turn_on`
    Zigbee2MQTT reads gradient hex colors as **linear Wide RGB D65 without gamma** (and reports them
    in reverse order): `_hex()` converts xy the same way, never via `color_xy_to_RGB` (pale colors)
  - `music_scenes.py` - music scenes: saved scenes with the preset Music (`MUSIC_PRESET_ID`) take the
    colors of the album cover of a speaker. Colors live in `RUNTIME_PRESETS` (`file_utils.py`,
    `music_<scene id>`), which `apply_preset` checks first. Sessions per scene: snapshot of the lights,
    auto start (`never`/`follow`/`always`, `when_on`), cover/track changes, return to the snapshot
    30 s after the music stops. Other scenes on the same lights end a session (`release_lights`): scenes
    of Scene Studio, scenes of Home Assistant (`call_service` event of `scene.turn_on` / `scene.apply`)
    and the stop services. Lights off ends it too (option `resume`: pause for 30 min instead). A scene
    ended by hand is `_dismissed`: no auto start until its speaker was silent for `STOP_DELAY`.
    Colors (3.6): `extract_cover_palette(data, focus)` returns `colors` (all), `main` and `accent`;
    `focus` 100 = vivid (must stay identical to 3.5), 0 = largest areas. `music.roles` (light → `main` /
    `accent`) go into the runtime preset as `roles` + `pools`; `presets.apply_preset` uses them only then.
    A cover without colors gives `WHITE` (`neutral`: `white` / `dark`); a dark one adds `dim` to the
    runtime preset, which `apply_preset` multiplies into the brightness until the next cover.
  - `spatial.py` - room canvas (4.0): room plans (`RoomPlans`, store `scene_studio.room_plans`: places of the
    lights, x/y 0..1, optional x2/y2 for strips; `aspect` width/height of the plan, default 1.6; `image` own floor plan as JPEG data URL) and `assign()`, which gives every placed
    light the preset color that belongs to the picture at its place. `apply_preset(spatial=...)` uses it;
    dynamic scenes add `since` and `period` so the picture moves (`shift_of`). Music scenes put the cover
    into the runtime preset as `field`. Without `spatial` or without places nothing changes.
  - groups (`util.py`, `member_entity_ids`): Home Assistant group helpers list their members as `entity_id`,
    Zigbee2MQTT groups as `group_entities` (4.2). Both are resolved to their members; `keep_groups` controls a
    group as one light. The scene editor offers both kinds under *Light groups*.
  - `wled.py` - WLED presets per light (4.0, `light_presets`): the preset select of a WLED device is found over
    the device of the light (entity registry, never by name); a preset replaces color and brightness like an effect.
    Gradients on WLED segments (`WledGradients`, called by `gradient.py`): segment lights have the unique id
    `<mac>_<segment>`, the host comes from the WLED config entry (only when it is loaded). The HA WLED light sets
    only the first color slot, so the colors go to `http://<host>/json/state`: effect 65 Palette, palette 4
    "* Color Gradient" (built from all 3 slots, slot 3 at the start of the strip: `color_slots` reverses them,
    2 colors get their blend in the middle slot), sliders sx/ix/c1/o1/o2 set every time. Room canvas strips
    keep their order (`ordered`). One-color presets set effect `Solid` through `light.turn_on`
    (presets.py), so deep colors apply; such a change of effect is not soft-faded.
  - music option `keep_on` (4.1, `music_scenes.py`): when the music stops the session stays and waits (`waiting`),
    the color loop is stopped, the lights are not restored; the next cover starts the lights again.
  - `cover_rules.py` - effects / WLED presets by cover color (4.0, music scenes, `music.color_rules`): ten color
    groups with hysteresis, the cover color each light stands for (main, accent, the colors in turn), matching
    rules. `music_scenes.py` applies them (`_rule_actions`): lights with a matching rule leave the scene meanwhile.
  - `daytime.py` - time of day (3.7): the phases day, dusk, night from sun elevation and clock times
    (`limits_of`, `phase_at`, `next_changes`; settings in their own store, one for the integration) and
    time of day scenes: saved scenes with the preset `DAYTIME_PRESET_ID` and `daytime` (a saved scene
    per phase, `follow`). `Daytime.async_activate` starts the scene of the phase through
    `async_activate_scene` (`__init__.py`); with `follow` it stays active until `release_lights`
    (called next to the one of the music scenes), stop or lights off. `sensor.py` shows the phase.
    3.11: extra time windows (`config["windows"]`, ids as keys next to day/dusk/night; `moments_of`,
    `day_order`, `fallback_phases` follow the order of the day). Every activation is tracked in `_following`
    (`Follow.follow` decides whether it changes with the phase); `step` / option `cycle` / service
    `step_time_of_day_scene` go to the next or previous phase with a scene (`steps`, `Follow.shown`)
  - `room_cycle.py` - stepping through the scenes of a room (3.13, service `step_room_scene`): room of a scene
    like the panel (area of the scene entity, else of its targets), order of `get_all()`, `skip_cycle` /
    time of day / music scenes left out. Current scene: `LampModes` in `entry.runtime_data` remembers the
    scene started last per room (`remember_room`) and per lamp list (`targets`); after a restart the
    activation time of the scene entities (the 2 s guard of `mark_activated` makes it unreliable for quick presses).
    3.13.1: lamps without a remembered scene step from the scene of the room, `from_scene` overrides,
    the service returns `scene_id` and `name` (used by Tap Dial)
  - `soft_fade.py` - soft fade (3.8, 3.10): lights the user marked (store `scene_studio.soft_fade`: steps
    per second per light 1-20, `smoothness` coarse/normal/fine for all; the levels of 3.8 are read as
    1/2/4, `rate_of`) get the color of `apply_preset` in steps around the color wheel (`steps_between`,
    eased in and out, no step larger than the normal step × smoothness). `SoftFade.fade(params)` returns
    False when the light is not faded (not marked, off, transition < 0.8 s, no color); then the command
    is sent as before. Steps carry their own `Context`; any other `light` service call for the light ends
    the fade (`_on_call`)
  - `presets.py` - applies a preset to a list of light entities
  - `util.py` - target resolution, exclude / keep_groups, brightness per light (0 % = off at start).
    `lights_of_targets()` is the one way to get the lights of a target (services, saved scenes, music
    scenes, panel); it also leaves out the `exclude` block inside a target (Home Assistant 2026.11)
  - `color_management.py`, `color_temperature.py` - color selection and CT fallback; `deep_color()` (3.9):
    options `brighten_deep` / `lighten_deep` per scene, applied per light in `apply_preset`
  - `view.py`, `websocket_api.py` - panel registration, static assets, websocket commands
  - `data.py` - runtime data of the config entry (`entry.runtime_data`): saved scenes, dynamic
    scenes, optional lights, music scenes, gradient lamps. Created in `async_setup_entry`, stopped on
    unload. Services are registered in `async_setup` and get the data with `get_data(hass)`
  - `images.py` - preset pictures: built-in ones are public static files, the user's own pictures
    (uploads, hand-written custom presets) need a login and are linked with signed URLs (panel data,
    `entity_picture` of the scene entities, renewed every 12 hours)
    (`id` is the message id of the websocket protocol, use `preset_id`).
    Panel and room card URLs carry a hash of the file (`?<hash>`); the hash is computed when
    Home Assistant starts, so a new build needs a restart to reach the browsers.
  - `presets.json`, `assets/` - built-in presets and their images. Every picture needs a free
    license and an entry in `assets/CREDITS.md` (photos with a known author and source; no logos,
    brands or recognizable people). Presets are never removed: `"hidden": true` takes them out of the panel
    lists, `replacedBy` names the preset whose picture they show; their ID keeps working.
  - `brand/` - icon shown by Home Assistant (2026.3+), made from `assets/logo/scene-studio.svg`
  - `frontend/scene_studio_panel.js` - **built** panel bundle, committed to the repo
  - `frontend/scene-studio-room-card.js` - room card (plain JS, no build step), served and
    auto-loaded via `view.py`; borrows Lit from Home Assistant's own elements
  - `services.yaml` - service fields and selectors (names and descriptions as fallback)
  - `translations/en.json` - texts Home Assistant shows at runtime: config flow (abort reasons) and
    service names, descriptions and field labels. Custom integrations do not read `strings.json`;
    `en.json` is the fallback for every language without its own file
- `js/` - panel source (React + TypeScript), built with webpack into `frontend/`:
  `App.tsx` tabs and data, `pages/ScenesPage.tsx` saved scenes by room, `pages/PresetApplyPage.tsx`
  presets tab, `components/SceneEditor.tsx` scene editor, `components/Controls.tsx` form controls,
  `components/RunningStrip.tsx` running dynamic scenes, `components/PhotoPresetDialog.tsx` presets
  from photos, `components/ImportBanner.tsx` import from Scene Presets, `components/SoftFadeDialog.tsx` the list of lights with soft fade (icon in the header), `components/LampDetails.tsx` light details of the scene editor (4.0: one row per light, own mask per light), `components/CoverRules.tsx` rules by cover color of a light (music scenes), `components/RoomCanvas.tsx` room canvas: `RoomPlanDialog` sets up the plan of a room (opened from the
  room headings of the scenes tab and from the scene editor, saves by itself), `RoomCanvas` with `preview` shows
  it read-only in the scene editor, `components/DaytimeEditor.tsx`
  editor of time of day scenes and the settings of the phases (opened instead of the scene editor for
  the preset Time of day), `tunables.ts` settings ↔
  service calls, `styles.ts` CSS with Home Assistant theme variables, `i18n.ts` texts EN/DE,
  `palette.ts` color picking; `components/ColorEditor.tsx` color/white tabs (Kelvin ↔ xy); `PhotoPresetDialog.tsx` makes
  presets from colors (picture = gradient, `generated`) or photos and changes built-in presets (overrides
  img, lights, bri)
- `tests/` - pytest tests
- `docs/` - user documentation (one page per feature, `Services.md` reference); `img/` screenshots
  for README and docs, made with the English UI

## Rules

- Language in the repository (commits, branches, issues, PRs, code comments) is English.
- License is Apache-2.0. Keep `LICENSE`, `NOTICE` and the copyright notices of the original author.
  Every file of Scene Presets you modify gets a short header comment
  `# Modified by <name> (<year>): <what changed>` (or the `//` equivalent in TypeScript).
- Never break an existing feature unless the maintainer decided so explicitly. This includes
  services, saved scenes, custom presets, card options and the behavior of the panel and the room
  card. New options are optional and default to the current behavior; a deliberate break is noted
  in the release notes.
- New service parameters are optional and keep the current behavior by default.
- Security (from the HACS review): no view with `requires_auth = False` that returns user data;
  pictures of the user only through `images.py`. Filesystem calls never on the event loop, use
  `hass.async_add_executor_job`. Commands and services that read or change other integrations or the
  user's files are for admins (`@websocket_api.require_admin`, `async_register_admin_service`).
- No file access at import time and no state in `hass.data[DOMAIN]` or module globals for things
  that run: they belong to `entry.runtime_data`. `PRESET_DATA` is loaded in `async_setup_entry`.
- The config entry must survive a reload: static paths and views are registered once per run
  (`view.py`), the panel is removed in `async_unload_entry` and registered again on setup.
- Shared data (`PRESET_DATA`) is changed only on the event loop; files are read in the executor
  (`async_reload_preset_data`). Downloads have a size limit, certificate checks are skipped only for
  Home Assistant's own internal URL.
- A new or changed service, service field or config flow text goes into `services.yaml` **and**
  `translations/en.json` (name and description for every service and field).
  No curly braces in these texts: hassfest reads `{...}` as a placeholder and fails.
- Do not use names of Scene Presets (domain, services, panel, card, storage keys, browser storage
  keys): both integrations must work side by side.
- Update `README.md` and `docs/` together with every functional change: every new feature belongs in the
  features table of the README and on its docs page (Panel, Saved scenes, Room card, Services, …); search
  all pages for renamed terms. A release is made only after the pull request is merged into `main` and
  the version in `manifest.json` matches the tag.
  After a release, `.github/workflows/release-cleanup.yml` keeps the 7 newest releases (tags stay). `README.md` is also shown
  in HACS, so it uses absolute URLs for images and links.
- Code changes go through a feature branch and a pull request.

## Frontend notes

- Custom elements receive props as JS properties (React 19), not as HTML attributes. Selectors such as
  `ha-icon[icon=...]` do not match; query the `icon` property instead.
- `mwc-button` is no longer rendered by Home Assistant 2026.x. Use plain styled `<button>` elements.

## Building the panel

Only needed when `js/` changes:

```
npm ci
npm run build
```

Commit the resulting `custom_components/scene_studio/frontend/scene_studio_panel.js`.

## Testing

Automated tests (websocket commands, presets created in the panel, import from Scene Presets) run
with `pytest-homeassistant-custom-component` (Python 3.13):

```
pip install pytest-homeassistant-custom-component==0.13.316
pytest
```

Everything else is tested in Home Assistant:

1. Copy `custom_components/scene_studio` to `/config/custom_components/` (or install it via HACS).
2. Restart Home Assistant.
3. Use Developer Tools > Actions to call the services and watch the lights / the HA log.
