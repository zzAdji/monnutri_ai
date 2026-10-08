from datetime import date

import pytest

from monnutri.config import load_config
from monnutri.data_io import load_dishes
from monnutri.models import Condition, UserProfile


@pytest.fixture(scope="session")
def cfg():
    return load_config()


@pytest.fixture(scope="session")
def dishes():
    return load_dishes()


@pytest.fixture
def profile():
    return UserProfile(user_id="u1", age=45, sex="female", weight_kg=75, height_cm=165,
                       condition=Condition.BOTH, goal="maintain")


TODAY = date(2026, 10, 1)


@pytest.fixture(scope="session")
def foods():
    from monnutri.data_io import load_foods
    return load_foods()


@pytest.fixture(scope="session")
def units():
    from monnutri.data_io import load_portion_table
    return load_portion_table()
