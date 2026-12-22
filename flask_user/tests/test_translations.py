import pytest

from flask_user.translation_utils import get_language_codes
from .test_security import make_app


def test_pages_are_english_without_babel():
    app = make_app()
    page = app.test_client().get('/user/sign-in', headers={'Accept-Language': 'nl'}).text
    assert 'New here? Register.' in page


def test_pages_follow_the_browser_language(monkeypatch):
    flask_babel = pytest.importorskip('flask_babel')
    # Flask-Babel must be initialized before Flask-User
    monkeypatch.setattr('flask_user.tests.test_security.SQLAlchemy',
                        lambda app, SQLAlchemy=__import__('flask_sqlalchemy').SQLAlchemy: flask_babel.Babel(app) and SQLAlchemy(app))
    app = make_app()
    client = app.test_client()

    pages = {code: client.get('/user/sign-in', headers={'Accept-Language': code}).text for code in get_language_codes()}
    assert len(pages) == 15
    assert 'New here? Register.' in pages['en']
    # The Finnish catalog is mostly untranslated
    assert all('New here? Register.' not in page for code, page in pages.items() if code not in ('en', 'fi'))
    assert 'Wachtwoord' in pages['nl']      # Label from a form class (lazy string)

    # Validation errors are translated too
    response = client.post('/user/sign-in', data={}, headers={'Accept-Language': 'nl'})
    assert 'Wachtwoord is verplicht' in response.text
