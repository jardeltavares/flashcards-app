def test_register_and_login(client):
    r = client.post('/api/auth/register', json={'email': 'authnew@test.com', 'name': 'Novo', 'password': 'Senha12345!'})
    assert r.status_code == 201, r.text
    assert 'access_token' in r.json()
    r = client.post('/api/auth/login', json={'email': 'authnew@test.com', 'password': 'Senha12345!'})
    assert r.status_code == 200
    assert r.json()['token_type'] == 'bearer'


def test_login_wrong_password(client):
    r = client.post('/api/auth/login', json={'email': 'authnew@test.com', 'password': 'errada'})
    assert r.status_code == 401


def test_password_reset_flow(client):
    r = client.post('/api/auth/password/request', json={'email': 'authnew@test.com'})
    assert r.status_code == 202
    token = r.json()['token']
    r = client.post('/api/auth/password/reset', json={'token': token, 'new_password': 'NovaSenha123!'})
    assert r.status_code == 204
    r = client.post('/api/auth/login', json={'email': 'authnew@test.com', 'password': 'NovaSenha123!'})
    assert r.status_code == 200


def test_refresh_token_rotation(client):
    r = client.post('/api/auth/login', json={'email': 'authnew@test.com', 'password': 'NovaSenha123!'})
    tokens = r.json()
    r = client.post('/api/auth/refresh', json={'refresh_token': tokens['refresh_token']})
    assert r.status_code == 200
    new_refresh = r.json()['refresh_token']
    assert new_refresh != tokens['refresh_token']
    r = client.post('/api/auth/refresh', json={'refresh_token': tokens['refresh_token']})
    assert r.status_code == 401
