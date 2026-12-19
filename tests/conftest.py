"""Skip tests marked 'live' unless RUN_LIVE=1, so `pytest` stays free and fast."""
import os

import pytest


def pytest_collection_modifyitems(config, items):
    if os.getenv("RUN_LIVE") == "1":
        return
    skip = pytest.mark.skip(reason="live test: set RUN_LIVE=1 to call Bedrock")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip)
