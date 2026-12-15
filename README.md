# MySchoolMenus for Home Assistant (unofficial)

School lunch menus from MySchoolMenus / Health-e Pro (`menus.healthepro.com`)
as Home Assistant sensors and a calendar.

## What you get (per menu)
- `sensor.<name>_today`, `sensor.<name>_tomorrow`, `sensor.<name>_next_school_day`
- `calendar.<name>`: one all-day event per menu day, including days off

State, e.g. `Holiday Ham` (or `Holiday Ham with Seasoned Green Beans, Dinner Roll`
with the "Entrée + sides" option). Attributes: `entrees`, `sides`, `full_menu`,
`categories` (everything, as the district lists it), `everyday`, `no_school`, `note`.

## Install (HACS custom repository)
1. HACS → ⋮ → Custom repositories → `https://github.com/TheLVSQ/ha-myschoolmenus`, type Integration.
2. Download **MySchoolMenus**, restart Home Assistant.
3. Settings → Devices & Services → Add Integration → **MySchoolMenus**.
4. Open your menu on the MySchoolMenus site. The URL looks like
   `.../organizations/2407/sites/14795/menus/126641` - enter the organization ID
   (`2407`) and menu ID (`126641`). Add one entry per menu.
5. Optional: **Configure** → "State shows" → Entrée only / Entrée + sides.

## How the menu is read
Menus list the day's special first, then alternates (cold entree), vegetables,
fruit and milk. The state uses only the special: its entrée(s), and its sides
when the district labels them ("With", "Served With", "Choice of"). Days with no
label are worked out from other days in the same data (last, this and next month):
items that appear as a labeled side elsewhere are sides; items that appear in other
categories are alternates. If the district leaves the entrée out, the state says
"Main entrée not listed" rather than guessing.

Uses an unofficial API that can change without notice. Polls every 6 hours.

## Development
    pip install -r requirements_test.txt
    pytest tests
Tests run the parser over real menus (two schools, three months) in `tests/fixtures/`.
