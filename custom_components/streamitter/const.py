"""Constants for the Streamitter integration."""

DOMAIN = "streamitter"
VERSION = "1.0.0"

BASE_URL = "https://streamitter.com"
API_PATH = "/ajax/home-assistant.php"
REQUEST_TIMEOUT = 15

CONF_LIST = "list"

# Folder names in the media browser, in the language Home Assistant is set to.
LABELS: dict[str, dict[str, str]] = {
    "en": {
        "popular": "Popular near you",
        "genres": "By genre",
        "countries": "By country",
        "list": "My list",
    },
    "nl": {
        "popular": "Populair bij jou",
        "genres": "Op genre",
        "countries": "Op land",
        "list": "Mijn lijst",
    },
    "de": {
        "popular": "Beliebt in deiner Nähe",
        "genres": "Nach Genre",
        "countries": "Nach Land",
        "list": "Meine Liste",
    },
    "fr": {
        "popular": "Populaires près de chez vous",
        "genres": "Par genre",
        "countries": "Par pays",
        "list": "Ma liste",
    },
    "es": {
        "popular": "Populares cerca de ti",
        "genres": "Por género",
        "countries": "Por país",
        "list": "Mi lista",
    },
}
