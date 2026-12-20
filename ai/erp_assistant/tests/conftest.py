import pytest

from ai.erp_assistant.build_db import build_demo_db
from ai.erp_assistant.docs import build_documents
from ai.erp_assistant.golden import build_golden


@pytest.fixture(scope="session")
def db(tmp_path_factory):
    return build_demo_db(tmp_path_factory.mktemp("rag") / "fake.db")


@pytest.fixture(scope="session")
def docs(db):
    return build_documents(db)


@pytest.fixture(scope="session")
def golden(db):
    return build_golden(db)
