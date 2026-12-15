# Handoff — <task-id>

**Increment:** `<module>/<NNN>` · **Role:** `<role>` · **Status:** done | partial | blocked
**Agent:** `<cloud agent id>` · **Branch:** `feature/<module>-<NNN>-<slug>` · **HEAD:** `<short sha>` (pushed) · **Updated:** <ISO time>

## Done
- AC-1: `list_items` route, service and repo (tests/test_example.py::test_list_items)
- …

## Next step
- `<role>` task `T<n>`: <one concrete action>; first command: `…`

## Checks
- `uv run pytest tests/test_example.py -q` → 6 passed, 0 failed
- `bash scripts/check.sh` → exit 0

## Open risks
- none

## Files touched
- `app/modules/example/service.py`
- `tests/test_example.py`
