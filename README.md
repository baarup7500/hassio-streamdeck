# hassio-streamdeck

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Validate with hassfest](https://github.com/baarup7500/hassio-streamdeck/actions/workflows/hassfest_validation.yml/badge.svg)](https://github.com/baarup7500/hassio-streamdeck/actions/workflows/hassfest_validation.yml)
[![HACS Action](https://github.com/baarup7500/hassio-streamdeck/actions/workflows/HACS.yml/badge.svg)](https://github.com/baarup7500/hassio-streamdeck/actions/workflows/HACS.yml)

Stream Deck Integration for Home Assistant.

This is a maintained fork of [Patrick762/hassio-streamdeck](https://github.com/Patrick762/hassio-streamdeck) with fixes for current Home Assistant versions.

To use this integration, you need a Stream Deck and one of the following software:
- [Stream Deck API Server](https://github.com/Patrick762/streamdeckapi) [![PyPI version](https://badge.fury.io/py/streamdeckapi.svg)](https://badge.fury.io/py/streamdeckapi)
- [Plugin for the Stream Deck Software](https://github.com/baarup7500/streamdeckapi-plugin)

## Installation
To install this integration, you first need [HACS](https://hacs.xyz/) installed.
This fork is not in the HACS default store, so add it as a custom repository:
in HACS open the menu, choose **Custom repositories**, enter
`https://github.com/baarup7500/hassio-streamdeck` with type **Integration**, then install **Stream Deck**.

Or use this button to open the repository in HACS directly:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=baarup7500&repository=hassio-streamdeck&category=integration)

## Using the integration
The integration allows you to link a Home Assistant Entity to a Stream Deck Button.
You can select the Entity from a list of available Entities.

You can also select the `>>PLUS<<` or `>>MINUS<<` option to be able to control `light` brightness, temperature of `climate` platform entities or volume of `media_player` platform entities.
Press an entity button first to pick what `>>PLUS<<` and `>>MINUS<<` control.
How many degrees a thermostat changes per press (0.5 by default) is set under
**Configure** on the integration.

Scripts, scenes, buttons and input buttons can also be linked to a Stream Deck
button. Enable their platforms under **Configure**, then pick the entity: a
press runs the script or scene, or presses the button.

Locks can be linked too (enable the `lock` platform). A tap locks the lock. A
locked lock is only unlocked by holding the key (long press), so a stray tap
never opens the door; a tap on a locked lock shows a warning instead. A lock
key shows only a large door icon: a red closed door when locked, a green open
door when unlocked, and yellow while it is locking, unlocking or jammed.

### What the keys show
Each key draws the linked entity's icon in its state color: yellow when on,
playing or heating, blue when off and grey when unavailable (locks use their
own red and green, see above). With **Show Entity Name** on, the key also shows
the entity's name and its state, such as brightness in %, target temperature
or volume. The key is redrawn every time the entity changes, whether it was
changed from the Stream Deck or anywhere else.

After a press the key can flash Stream Deck's own feedback: a check mark when
a script, scene or button ran, or when a long press picked what `>>PLUS<<` and
`>>MINUS<<` control, and a warning triangle when the press did nothing (the
entity is unavailable, the call failed, or a locked lock was tapped). Turn it
off with **Show a check mark or warning after a press** under **Configure**.

### Picking the entity in the Stream Deck app
With plugin 2.2.0 or newer you can also link a key from the Stream Deck app.
Select the key: its settings show the button ID, whether Home Assistant is
connected, and a searchable list of the entities you enabled under
**Configure**, plus `>>PLUS<<` and `>>MINUS<<`. Picking one does the same as
changing the key's select entity in Home Assistant.

### Press timing
Under **Configure** you can set how long a key must be held to count as a long
press (700 ms by default) and how long to wait for a second tap (300 ms by
default). A single tap is only sent after that wait, so a shorter wait makes
keys react faster. Set it to 0 to turn double tap off; single taps are then
sent at once.

Key feedback and press timing need version 2.1.0 or newer of the Stream Deck
plugin. With an older plugin they are ignored and everything else works.

### Diagnostics
If something does not work, open the Stream Deck device in Home Assistant and
choose **Download diagnostics**. The file lists your keys, what they are
linked to, the plugin version and timing, and whether Home Assistant is
connected to the plugin. Your Stream Deck's address is removed from the file.
Attach it to an [issue](https://github.com/baarup7500/hassio-streamdeck/issues).

## Automations
Every button press can start an automation. Each button you place on the
Stream Deck (the Home Assistant action in the Stream Deck app) gets its own
entities, so a Stream Deck with one placed button shows one button in Home
Assistant.

There are two ways to pick a press in the automation editor:

- **Event entity (easiest):** click **Add trigger**, search for your Stream
  Deck device and pick **Event received** on the button's
  `<button id> (x|y) press` entity. Then choose the press: tapped once,
  tapped twice, held, pushed down or released.
- **Device trigger:** click **Add trigger**, open the **Triggers** tab, pick
  **Device** under *Generic*, choose your Stream Deck, and pick a trigger such as
  `Button "happy-cat-12" tapped twice`. The new trigger picker in Home Assistant
  2026 does not list device triggers when you search for the device itself.

The button id is shown in the button's settings in the Stream Deck app and in
the entity names, together with the button's column and row.

The integration also fires these events, with `event_data` set to the button id,
`host` set to the Stream Deck's address and `device_id` set to its device:
`streamdeck_singleTap`, `streamdeck_doubleTap`, `streamdeck_longPress`,
`streamdeck_keyDown`, `streamdeck_keyUp`, plus `streamdeck_appear` and
`streamdeck_status`.

Services: `streamdeck.sdinfo` fires a `streamdeck_status` event with the current
Stream Deck info, and `streamdeck.dump` fires `streamdeck_dump` with the saved
button configuration.

Requires Home Assistant 2025.2 or newer.

## Development
Run the tests with:

```sh
pip install -r requirements_test.txt
pytest
```
