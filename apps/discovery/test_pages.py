import pytest


def test_home_shows_the_mix_form_without_login(client):
    response = client.get('/')
    assert response.status_code == 200
    for text in (b'Create my mix', b'What are you in the mood for?', b'Choose a length', b'id="shuffle-tracks"'):
        assert text in response.content
    assert b'Log in' not in response.content


def test_uptime_monitors_can_use_head(client):
    assert client.head('/').status_code == 200


def test_home_rejects_post(client):
    assert client.post('/').status_code == 405


@pytest.mark.parametrize('path', ['/admin/', '/sign_up', '/settings', '/your_library', '/chatbot', '/dashboard', '/p/example'])
def test_retired_routes_are_gone(client, path):
    assert client.get(path).status_code == 404
