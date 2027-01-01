# Streamitter for Home Assistant

Live radio from [Streamitter](https://streamitter.com) in the media browser of Home Assistant. Pick a
station and play it on any speaker or screen Home Assistant knows: Sonos, Google Cast, HomePod,
a browser, a Music Assistant player and so on.

## What you get

- **Popular near you**: the most played stations of the country Home Assistant is set to.
- **By genre** and **By country**: the Streamitter directory as folders.
- **Your own list** (optional): paste the link of a shared list from Streamitter, for example a list
  made from your favorites, and it becomes the first folder. Change the list on Streamitter and the
  folder follows.
- **Search** by station name in the media browser.
- Works in automations and scripts: `media_player.play_media` with
  `media-source://streamitter/station/<id>` as the content id (the media browser shows the id when
  you pick a station in the automation editor).
- Folder names in English, Dutch, German, French and Spanish, following the language of Home Assistant.

No account and no key are needed. Only stations that play in every country are listed.

## Install

### With HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=drax-enterprise&repository=streamitter-home-assistant&category=integration)

1. Click the button above, or in HACS open the menu (three dots) > **Custom repositories**, paste
   `https://github.com/drax-enterprise/streamitter-home-assistant` and choose the type **Integration**.
2. Find **Streamitter** in HACS, choose **Download**, then restart Home Assistant.
3. Go to Settings > Devices & services > Add integration and choose **Streamitter**.
4. Optional: paste the link of a shared list, such as `https://streamitter.com/list/my-favorites`.
5. Open **Media** in the sidebar and choose Streamitter.

### By hand

1. Download the latest release, or this repository as a zip, and copy the folder
   `custom_components/streamitter` into the `custom_components` folder of your Home Assistant
   configuration (create that folder when it does not exist).
2. Restart Home Assistant, then follow steps 3 to 5 above.

To change the list later: Settings > Devices & services > Streamitter > Configure.

## For the maintainers

- The integration reads `https://streamitter.com/ajax/home-assistant.php` (see that file for the actions).
- Tests: `pip install pytest-homeassistant-custom-component`, then run `pytest tests` in this folder
  with `asyncio_mode = auto`.
- The source of truth is `integrations/home-assistant/` in the Streamitter site repository; this
  repository is its public copy for HACS. Every push is checked by HACS and hassfest (see
  `.github/workflows/validate.yml`).
- To release: raise the version, push, and create a GitHub release with the tag `v<version>`.
- When you change the code, raise `version` in `manifest.json` and `VERSION` in `const.py`.
