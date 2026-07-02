import pytest
from flask import Flask

from flask_user import ConfigError
from flask_user.token_manager import TokenManager


def test_token_manager_rejects_short_secret_key_by_default():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'short secret'

    with pytest.raises(ConfigError) as exc_info:
        TokenManager(app)

    assert 'SECRET_KEY must be at least 32 bytes' in str(exc_info.value)


def test_token_manager_allows_short_secret_key_when_explicitly_configured():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY='short secret',
        USER_ALLOW_SHORT_SECRET_KEY=True,
    )

    token_manager = TokenManager(app)
    token = token_manager.generate_token('abc', 123)

    assert token_manager.verify_token(token) == ['abc', 123]


def test_token_manager_accepts_strong_secret_key_by_default():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'x' * 32

    token_manager = TokenManager(app)
    token = token_manager.generate_token('abc', 123)

    assert token_manager.verify_token(token) == ['abc', 123]
