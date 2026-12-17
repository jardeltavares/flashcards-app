def test_review_updates_fsrs_state(client, auth, deck):
    card = client.post(f'/api/cards?deck_id={deck}', headers=auth, json={'front': 'Pergunta', 'back': 'Resposta'}).json()
    q = client.get('/api/study/queue', headers=auth).json()
    assert any(item['card_id'] == card['id'] for item in q)

    r = client.post('/api/study/answer', headers=auth, json={'card_id': card['id'], 'rating': 3})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data['state'] == 'review'
    assert data['scheduled_days'] >= 1
    assert data['stability'] > 0
    assert data['difficulty'] > 0

    r = client.get('/api/study/reviews', headers=auth)
    assert r.status_code == 200
    assert any(x['card_id'] == card['id'] for x in r.json())

    r = client.get('/api/users/me/history', headers=auth)
    assert any(x['card_id'] == card['id'] for x in r.json())
