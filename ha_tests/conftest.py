"""HA-backed diagnostics tests, deliberately separate from Python 3.13 offline CI.

Only synthetic configuration entries and in-memory HTTP clients are used.
The Home Assistant fixture plugin exercises the real HA diagnostics component.
"""

pytest_plugins = "pytest_homeassistant_custom_component"
