import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db


@override_settings(ROOT_URLCONF='config.urls')
def test_public_home_does_not_require_an_account(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'Create my mix' in response.content
    assert b'id="shuffle-tracks"' in response.content
    assert b'Log in' not in response.content


@pytest.mark.parametrize('path', [
    '/sign_up', '/settings', '/your_library', '/like_song', '/chatbot', '/dashboard',
    '/p/example', '/favorites/toggle/1',
])
@pytest.mark.parametrize('method', ['get', 'post'])
@override_settings(ROOT_URLCONF='config.urls', DEBUG=False)
def test_retired_personal_routes_are_not_exposed(client, path, method):
    assert getattr(client, method)(path).status_code == 404
