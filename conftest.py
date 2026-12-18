"""Felles testoppsett. Databasetester laster testdata på nytt før hver test og kjører bare mot *_test."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))


@pytest.fixture
def testbase():
    import last_testbase
    try:
        last_testbase.last()
    except last_testbase.IkkeTestbase as e:
        pytest.exit(str(e), returncode=2)
    except Exception as e:       # f.eks. ingen cfg eller ingen kontakt med databasen
        pytest.exit(f"Kunne ikke laste testbasen: {e}\nSjekk BRIKKESYS_CFG og at databasen finnes.", returncode=2)
