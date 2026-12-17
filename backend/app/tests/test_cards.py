def test_create_deck_and_card(client, auth, deck):
    r = client.get('/api/decks', headers=auth)
    assert r.status_code == 200
    assert any(d['id'] == deck for d in r.json())

    r = client.post(f'/api/cards?deck_id={deck}', headers=auth, json={
        'front': 'Qual é a capital do Brasil?', 'back': 'Brasília', 'tags': ['geografia'],
    })
    assert r.status_code == 201, r.text
    card_id = r.json()['id']
    assert r.json()['tags'] == ['geografia']

    r = client.get(f'/api/cards?deck_id={deck}', headers=auth)
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.patch(f'/api/cards/{card_id}', headers=auth, json={'back': 'Brasilia'})
    assert r.status_code == 200
    assert r.json()['back'] == 'Brasilia'


def test_deck_duplicate(client, auth, deck):
    client.post(f'/api/cards?deck_id={deck}', headers=auth, json={'front': 'P', 'back': 'R'})
    r = client.post(f'/api/decks/{deck}/duplicate', headers=auth)
    assert r.status_code == 201, r.text
    r = client.get(f'/api/cards?deck_id={r.json()["id"]}', headers=auth)
    assert len(r.json()) == 1
