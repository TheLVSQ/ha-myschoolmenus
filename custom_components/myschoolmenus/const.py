"""Constants for MySchoolMenus."""
from datetime import timedelta

DOMAIN = "myschoolmenus"

CONF_ORG_ID = "organization_id"
CONF_MENU_ID = "menu_id"
CONF_NAME = "name"
CONF_STATE_MODE = "state_mode"
MODE_ENTREE = "entree"
MODE_ENTREE_SIDES = "entree_sides"
DEFAULT_STATE_MODE = MODE_ENTREE

# myschoolmenus.com now 301-redirects here
API_BASE = "https://menus.healthepro.com/api"
UPDATE_INTERVAL = timedelta(hours=6)

# Filler text the menu editors insert between items (never food)
IGNORED_TEXT = {"or", "and", "&", "or choose"}
# "Choice of" before any food introduces alternative entrees (ignored);
# after an entree it introduces the sides, e.g. "Drumstick, Choice of: Corn..."
CHOICE_TEXT = {"choice of", "choose", "choose one", "your choice of"}
# Labels that separate the entree from its sides, e.g. "Served With"
SIDES_MARKERS = {"served with", "with", "sides", "side dishes", "served with:", "with:"}

# An item served on at least this share of school days is an "everyday" item
# (milk, the standing sandwich, fruit cup...), not part of the day's special.
EVERYDAY_SHARE = 0.6
EVERYDAY_MIN_DAYS = 5  # need this many school days before judging
MAX_STATE_LEN = 255
