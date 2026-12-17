import json

def test_import_export_json_csv(client, auth, deck):
    client.post(f'/api/cards?deck_id={deck}', headers=auth, json={'front': 'F', 'back': 'B', 'tags': ['x']})
    r = client.get(f'/api/decks/{deck}/export?format=json', headers=auth)
    assert r.status_code == 200
    data = r.json()
    assert data['deck']['name'] == 'Deck Teste'
    assert len(data['cards']) == 1

    r = client.get(f'/api/decks/{deck}/export?format=csv', headers=auth)
    assert r.status_code == 200 and 'front,back' in r.text

    payload = json.dumps({'deck': {'name': 'x'}, 'cards': [{'front': 'F2', 'back': 'B2', 'tags': ['y']}]})
    r = client.post('/api/decks/import?name=Importado&format=json', headers={**auth, 'Content-Type': 'application/json'}, content=payload)
    assert r.status_code == 201, r.text
    imported = r.json()['id']
    r = client.get(f'/api/cards?deck_id={imported}', headers=auth)
    assert len(r.json()) == 1
