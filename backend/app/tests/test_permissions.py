import uuid
def test_admin_can_list_users(client, admin_auth):
    r = client.get('/api/admin/users', headers=admin_auth)
    assert r.status_code == 200, r.text
    assert r.json()['total'] >= 2


def test_user_cannot_access_admin(client, auth):
    r = client.get('/api/admin/users', headers=auth)
    assert r.status_code == 403


def test_admin_create_block_and_delete_user(client, admin_auth):
    r = client.post('/api/admin/users', headers=admin_auth, json={'email': 'managed@test.com', 'name': 'Gerenciado', 'password': 'Senha12345!'})
    assert r.status_code == 201, r.text
    uid = r.json()['id']
    r = client.post(f'/api/admin/users/{uid}/block?blocked=true', headers=admin_auth)
    assert r.status_code == 200 and r.json()['is_blocked'] is True
    r = client.post(f'/api/admin/users/{uid}/reset-password?new_password=NovaSenha123!', headers=admin_auth)
    assert r.status_code == 204
    r = client.delete(f'/api/admin/users/{uid}', headers=admin_auth)
    assert r.status_code == 204


def test_isolation_between_users(client, auth):
    other = client.post('/api/auth/register', json={'email': f'other-{uuid.uuid4().hex[:8]}@test.com', 'name': 'Outro', 'password': 'Senha12345!'}).json()
    other_headers = {'Authorization': f"Bearer {other['access_token']}"}
    deck = client.post('/api/decks', headers=other_headers, json={'name': 'Deck Privado'}).json()['id']
    assert client.get(f'/api/decks/{deck}', headers=auth).status_code == 404
    assert client.get(f'/api/decks/{deck}', headers=other_headers).status_code == 200
    card = client.post(f'/api/cards?deck_id={deck}', headers=other_headers, json={'front': 'P', 'back': 'R'}).json()['id']
    assert client.get(f'/api/cards/{card}', headers=auth).status_code == 404
    assert client.patch(f'/api/cards/{card}', headers=auth, json={'front': 'Hack'}).status_code == 404


def test_dashboard_and_admin_stats(client, auth, admin_auth):
    r = client.get('/api/users/me/dashboard', headers=auth)
    assert r.status_code == 200
    assert 'total_cards' in r.json()
    r = client.get('/api/admin/stats', headers=admin_auth)
    assert r.status_code == 200
    assert r.json()['total_users'] >= 1
