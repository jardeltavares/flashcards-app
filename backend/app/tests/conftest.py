import os
os.environ['DATABASE_URL'] = 'sqlite+pysqlite:///./test.db'
os.environ['SECRET_KEY'] = 'test-secret-key'
os.environ['ADMIN_EMAIL'] = 'admin@test.com'
os.environ['ADMIN_PASSWORD'] = 'AdminPass123!'
os.environ['RATE_LIMIT_PER_MINUTE'] = '100000'

import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import Base, engine


@pytest.fixture(scope='session', autouse=True)
def setup_db():
    if os.path.exists('test.db'):
        os.remove('test.db')
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def user_token(client):
    email = f'user-{uuid.uuid4().hex[:8]}@test.com'
    r = client.post('/api/auth/register', json={'email': email, 'name': 'Usuario Teste', 'password': 'Senha12345!'})
    assert r.status_code == 201, r.text
    return r.json()['access_token']


@pytest.fixture()
def auth(user_token):
    return {'Authorization': f'Bearer {user_token}'}


@pytest.fixture()
def admin_token(client):
    r = client.post('/api/auth/login', json={'email': 'admin@test.com', 'password': 'AdminPass123!'})
    assert r.status_code == 200, r.text
    return r.json()['access_token']


@pytest.fixture()
def admin_auth(admin_token):
    return {'Authorization': f'Bearer {admin_token}'}


@pytest.fixture()
def deck(client, auth):
    r = client.post('/api/decks', headers=auth, json={'name': 'Deck Teste', 'description': 'Desc', 'category': 'Testes'})
    assert r.status_code == 201, r.text
    return r.json()['id']
