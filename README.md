# MySchoolMenus for Home Assistant (unofficial)

Creates per menu:
- `sensor.<name>_today`, `sensor.<name>_tomorrow`, `sensor.<name>_next_school_day`
  (state = main entrees; attributes = all categories, items, no_school, note)
- `calendar.<name>` - one all-day event per menu day (also shows days off)

Polls every 6 hours, current month + next month. Uses the unofficial endpoint
`/api/organizations/{org}/menus/{menu}/year/{y}/month/{m}/date_overwrites`,
which may change without notice.

## Install
1. Copy `custom_components/myschoolmenus` into `<config>/custom_components/`.
2. Restart Home Assistant.
3. Settings > Devices & Services > Add Integration > "MySchoolMenus".
4. Enter a name, the organization ID and the menu ID. Repeat for each menu.
