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

## Development
Run the tests with:

```sh
pip install -r requirements_test.txt
pytest
```
