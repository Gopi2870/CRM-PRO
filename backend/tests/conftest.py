import mongomock
import pytest
from fastapi.testclient import TestClient

from app.core.database import set_database_for_testing
from app.main import app


@pytest.fixture(scope="function")
def test_db():
    client = mongomock.MongoClient()
    db = client["crm_pro_test"]
    set_database_for_testing(db)
    yield db
    client.close()


@pytest.fixture(scope="function")
def client(test_db):
    with TestClient(app) as c:
        yield c
