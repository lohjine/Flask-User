import importlib

import pytest
from flask import Flask

from flask_user import ConfigError


@pytest.mark.parametrize(
    'module_name,class_name',
    [
        ('flask_user.db_adapters', 'MongoDbAdapter'),
        ('flask_user.db_adapters', 'DynamoDbAdapter'),
        ('flask_user.db_adapters', 'PynamoDbAdapter'),
        ('flask_user.email_adapters', 'SMTPEmailAdapter'),
        ('flask_user.email_adapters', 'SendgridEmailAdapter'),
        ('flask_user.email_adapters', 'SendmailEmailAdapter'),
    ],
)
def test_optional_adapter_classes_are_importable(module_name, class_name):
    module = importlib.import_module(module_name)

    assert getattr(module, class_name).__name__ == class_name


@pytest.fixture()
def minimal_app():
    app = Flask(__name__)
    app.config.update(
        SENDGRID_API_KEY='bogus-test-key',
        TESTING=True,
    )
    return app


def test_sendgrid_adapter_names_missing_dependency_extra(minimal_app, monkeypatch):
    real_import = __import__

    def fake_import(name, *args, **kwargs):
        if name == 'sendgrid':
            raise ImportError
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr('builtins.__import__', fake_import)
    from flask_user.email_adapters import SendgridEmailAdapter

    with pytest.raises(ConfigError) as exc_info:
        SendgridEmailAdapter(minimal_app)

    assert 'pip install sendgrid' in str(exc_info.value)


def test_sendmail_adapter_names_missing_dependency_extra(minimal_app, monkeypatch):
    real_import = __import__

    def fake_import(name, *args, **kwargs):
        if name == 'flask_sendmail':
            raise ImportError
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr('builtins.__import__', fake_import)
    from flask_user.email_adapters import SendmailEmailAdapter

    with pytest.raises(ConfigError) as exc_info:
        SendmailEmailAdapter(minimal_app)

    assert 'pip install Flask-Sendmail' in str(exc_info.value)
