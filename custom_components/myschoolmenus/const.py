"""Constants for MySchoolMenus."""
from datetime import timedelta

DOMAIN = "myschoolmenus"

CONF_ORG_ID = "organization_id"
CONF_MENU_ID = "menu_id"
CONF_NAME = "name"

API_BASE = "https://www.myschoolmenus.com/api"
UPDATE_INTERVAL = timedelta(hours=6)

# Filler text the menu editors insert between items
IGNORED_TEXT = {"choice of", "or", "and", "&"}
