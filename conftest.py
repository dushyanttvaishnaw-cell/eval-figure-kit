# Lets `pytest` find the figkit package and the style guide from any folder.
import os
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _run_from_repo_root():
    old = os.getcwd()
    os.chdir(Path(__file__).parent)
    yield
    os.chdir(old)
