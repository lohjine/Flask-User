"""Regression tests for security fixes. Every test uses its own app, database and mailbox."""

import datetime
import re
import smtplib
import types

import pytest
from flask import Flask, render_template_string
from flask_sqlalchemy import SQLAlchemy

from flask_user import EmailError, UserManager, UserMixin, current_user, login_required, roles_required

NOW = datetime.datetime(2026, 1, 1)


def make_app(multiple_emails=False, invitations=False, **config):
    app = Flask(__name__)
    app.config.update(dict(
        SECRET_KEY='a-secret-key-for-automated-tests-only',
        SQLALCHEMY_DATABASE_URI='sqlite://',
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        USER_EMAIL_SENDER_EMAIL='noreply@example.com',
        USER_ENABLE_USERNAME=False,
        USER_ENABLE_MULTIPLE_EMAILS=multiple_emails,
        USER_ENABLE_INVITE_USER=invitations,
        USER_PASSLIB_CRYPTCONTEXT_KEYWORDS=dict(bcrypt__rounds=4),  # Fast
    ), **config)
    db = SQLAlchemy(app)

    class User(db.Model, UserMixin):
        id = db.Column(db.Integer, primary_key=True)
        active = db.Column(db.Boolean(), nullable=False, default=True)
        username = db.Column(db.String(50), unique=True)
        email = db.Column(db.String(255), unique=True)
        email_confirmed_at = db.Column(db.DateTime())
        password = db.Column(db.String(255), nullable=False, default='')
        roles = []

    class UserEmail(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
        user = db.relationship('User', uselist=False)
        email = db.Column(db.String(255), unique=True)
        email_confirmed_at = db.Column(db.DateTime())
        is_primary = db.Column(db.Boolean(), nullable=False, default=False)

    class UserInvitation(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        email = db.Column(db.String(255), nullable=False)
        invited_by_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    user_manager = UserManager(app, db, User, UserEmailClass=UserEmail if multiple_emails else None,
                               UserInvitationClass=UserInvitation if invitations else None)
    app.mailbox = []
    if user_manager.USER_ENABLE_EMAIL:
        user_manager.email_adapter.send_email_message = \
            lambda recipient, subject, html, text, *sender: app.mailbox.append((recipient, subject, text))

    @app.route('/')
    def home():
        return render_template_string('{% extends "flask_user_layout.html" %}')

    @app.route('/member')
    @login_required
    def member():
        return current_user.email or 'member'

    @app.route('/item/<path:name>')
    @roles_required('admin')
    def item(name):
        return name

    def add(model, **kwargs):
        with app.app_context():
            if 'password' in kwargs:
                kwargs['password'] = kwargs['password'] and user_manager.hash_password(kwargs['password'])
            obj = model(**kwargs)
            db.session.add(obj)
            db.session.commit()
            return obj.id

    def change(model, id, **kwargs):
        with app.app_context():
            obj = db.session.get(model, id)
            for name, value in kwargs.items():
                setattr(obj, name, value)
            db.session.commit()

    def value(model, id, name):
        with app.app_context():
            obj = db.session.get(model, id)
            return obj and getattr(obj, name)

    with app.app_context():
        db.create_all()
    app.t = types.SimpleNamespace(db=db, User=User, UserEmail=UserEmail, add=add, change=change, value=value)
    return app


@pytest.fixture()
def app():
    return make_app()


def add_user(app, email='member@example.com', password='Password1', confirmed=True, **kwargs):
    return app.t.add(app.t.User, email=email, password=password,
                     email_confirmed_at=NOW if confirmed else None, **kwargs)


def sign_in(app, email='member@example.com', password='Password1', **kwargs):
    client = app.test_client()
    client.response = client.post('/user/sign-in', data=dict(email=email, password=password, **kwargs))
    return client


def signed_in_as(client):
    response = client.get('/member')
    return response.text if response.status_code == 200 else None


def mailed_path(app):
    return re.search(r'http://localhost(/\S+)', app.mailbox[-1][2]).group(1)


def test_email_lookup_does_not_support_wildcards(app):
    add_user(app, 'johnxdoe@example.com')
    add_user(app, 'john_doe@example.com', 'Password2')

    assert signed_in_as(sign_in(app, '%@example.com')) is None
    assert signed_in_as(sign_in(app, 'JOHN_doe@example.com', 'Password2')) == 'john_doe@example.com'


def test_nocase_collation_mode_is_honored():
    app = make_app(USER_IFIND_MODE='nocase_collation')
    add_user(app)
    assert signed_in_as(sign_in(app)) == 'member@example.com'
    assert signed_in_as(sign_in(app, 'MEMBER@example.com')) is None    # This test column has no NOCASE collation


def test_account_without_password_can_not_sign_in(app):
    add_user(app, password='')
    client = sign_in(app)
    assert client.response.status_code == 200
    assert signed_in_as(client) is None


def test_long_passwords_can_sign_in(app):
    # bcrypt 5 raises an error for passwords over 72 bytes
    add_user(app, password='Long password ' * 10)
    assert signed_in_as(sign_in(app, password='Long password ' * 10))


def test_unknown_email_takes_as_long_as_wrong_password(app, monkeypatch):
    calls = []
    password_manager = app.user_manager.password_manager
    original = password_manager.hash_password
    monkeypatch.setattr(password_manager, 'hash_password', lambda password: calls.append(1) or original(password))
    sign_in(app, 'nobody@example.com')
    assert calls


@pytest.mark.parametrize('active', [False, None])
def test_disabled_or_deleted_account_is_signed_out(app, active):
    user_id = add_user(app)
    client = sign_in(app)
    assert signed_in_as(client)

    if active is None:
        with app.app_context():
            app.t.db.session.delete(app.t.db.session.get(app.t.User, user_id))
            app.t.db.session.commit()
    else:
        app.t.change(app.t.User, user_id, active=False)

    assert signed_in_as(client) is None
    assert client.get('/').status_code == 200


def test_password_change_signs_out_other_sessions_only(app):
    add_user(app)
    this_client, other_client = sign_in(app, remember_me='y'), sign_in(app)
    this_client.post('/user/change-password', data=dict(
        old_password='Password1', new_password='Password2', retype_password='Password2'))

    assert signed_in_as(this_client)
    assert signed_in_as(other_client) is None

    # The renewed 'remember me' cookie still works without a session
    this_client.delete_cookie('session')
    assert signed_in_as(this_client)


def test_users_are_compared_by_id(app):
    first, second = add_user(app), add_user(app, 'second@example.com')
    with app.app_context():
        User, session = app.t.User, app.t.db.session
        user = session.get(User, first)
        session.expunge(user)
        assert user == session.get(User, first)
        assert user != session.get(User, second)
        assert user != 'user' and User() != User()
    with app.test_request_context():
        from flask_login import login_user
        user = app.t.db.session.get(app.t.User, first)
        login_user(user)
        assert current_user == user and user == current_user


def test_confirmation_link_is_bound_to_its_email_and_signs_in_once(app):
    user_id = add_user(app, 'attacker@example.com', confirmed=False)
    app.test_client().post('/user/resend-email-confirmation', data=dict(email='attacker@example.com'))
    link = mailed_path(app)

    # The link must not confirm another email address
    app.t.change(app.t.User, user_id, email='victim@example.com')
    assert signed_in_as_after(app, link) is None
    assert app.t.value(app.t.User, user_id, 'email_confirmed_at') is None

    app.t.change(app.t.User, user_id, email='attacker@example.com')
    assert signed_in_as_after(app, link) == 'attacker@example.com'
    assert signed_in_as_after(app, link) is None    # Second use


def signed_in_as_after(app, link):
    client = app.test_client()
    client.get(link)
    return signed_in_as(client)


def test_reset_link_confirms_email_only_after_the_password_was_replaced(app):
    user_id = add_user(app, confirmed=False)
    client = app.test_client()
    client.post('/user/forgot-password', data=dict(email='member@example.com'))
    link = mailed_path(app)

    client.get(link)
    assert app.t.value(app.t.User, user_id, 'email_confirmed_at') is None

    client.post(link, data=dict(new_password='Password2', retype_password='Password2'))
    assert app.t.value(app.t.User, user_id, 'email_confirmed_at')
    assert signed_in_as(client)


def test_resend_confirmation_does_not_reveal_registered_emails(app):
    add_user(app, confirmed=False)
    messages = []
    for email in ('MEMBER@example.com', 'nobody@example.com'):
        response = app.test_client().post('/user/resend-email-confirmation', data=dict(email=email), follow_redirects=True)
        messages.append(re.search('class="alert.*', response.text).group(0).replace(email, 'EMAIL'))
    assert messages[0] == messages[1]
    assert len(app.mailbox) == 1


def test_flash_messages_are_escaped(app):
    add_user(app)
    add_user(app, 'unconfirmed@example.com', confirmed=False)
    client = sign_in(app)
    client.get('/item/<img src=x onerror=alert(1)>')
    page = client.get('/').text
    assert 'You do not have permission' in page
    assert '<img' not in page

    # Messages with intentional HTML still render as HTML
    client = sign_in(app, 'unconfirmed@example.com')
    assert '<a href="/user/resend-email-confirmation">' in client.get('/user/sign-in').text


def test_email_actions_require_post_and_csrf_token():
    app = make_app(multiple_emails=True, WTF_CSRF_ENABLED=True)
    user_id = app.t.add(app.t.User, password='Password1')
    for i, (email, confirmed) in enumerate([('one@example.com', NOW), ('two@example.com', NOW), ('three@example.com', None)]):
        app.t.add(app.t.UserEmail, user_id=user_id, email=email, email_confirmed_at=confirmed, is_primary=i == 0)

    client = app.test_client()
    def token(url):
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', client.get(url).text).group(1)
    client.post('/user/sign-in', data=dict(email='one@example.com', password='Password1', csrf_token=token('/user/sign-in')))
    csrf_token = token('/user/manage-emails')

    delete, make_primary = '/user/email/2/delete', '/user/email/%d/make-primary'
    assert client.get(delete).status_code == 405
    client.post(delete)
    assert app.t.value(app.t.UserEmail, 2, 'email') == 'two@example.com'

    client.post(make_primary % 3, data=dict(csrf_token=csrf_token))    # Not confirmed
    assert app.t.value(app.t.UserEmail, 1, 'is_primary')
    client.post(make_primary % 2, data=dict(csrf_token=csrf_token))
    assert app.t.value(app.t.UserEmail, 2, 'is_primary')
    client.post('/user/email/1/delete', data=dict(csrf_token=csrf_token))
    assert app.t.value(app.t.UserEmail, 1, 'email') is None


def test_reset_password_confirms_the_email_that_received_the_link():
    app = make_app(multiple_emails=True)
    user_id = app.t.add(app.t.User, password='Password1')
    app.t.add(app.t.UserEmail, user_id=user_id, email='primary@example.com', is_primary=True)
    app.t.add(app.t.UserEmail, user_id=user_id, email='second@example.com')
    client = app.test_client()
    client.post('/user/forgot-password', data=dict(email='primary@example.com'))
    client.post(mailed_path(app), data=dict(new_password='Password2', retype_password='Password2'))

    assert app.t.value(app.t.UserEmail, 1, 'email_confirmed_at')
    assert app.t.value(app.t.UserEmail, 2, 'email_confirmed_at') is None


def test_forms_support_validate_on_submit(app):
    add_user(app)
    with app.test_request_context(method='POST', data=dict(email='member@example.com', password='Password1')):
        assert app.user_manager.LoginFormClass().validate_on_submit()


def test_confirmation_email_subject_asks_to_confirm(app):
    app.test_client().post('/user/register', data=dict(
        email='new@example.com', password='Password1', retype_password='Password1'))
    assert app.mailbox[-1][1].endswith('Confirm your email')


def test_mail_default_sender_tuple():
    app = make_app(USER_EMAIL_SENDER_EMAIL='', MAIL_DEFAULT_SENDER=('My App', 'app@example.com'))
    assert app.user_manager.USER_EMAIL_SENDER_NAME == 'My App'
    assert app.user_manager.USER_EMAIL_SENDER_EMAIL == 'app@example.com'


@pytest.mark.parametrize('error,message', [
    (smtplib.SMTPAuthenticationError(535, b'no'), 'MAIL_USERNAME'),
    (smtplib.SMTPRecipientsRefused({}), 'SMTP error'),
    (ConnectionRefusedError(), 'MAIL_SERVER'),
])
def test_smtp_errors_name_the_actual_cause(app, monkeypatch, error, message):
    from flask_user.email_adapters import SMTPEmailAdapter
    adapter = SMTPEmailAdapter(app)
    app.testing = False

    def fail(_):
        raise error
    monkeypatch.setattr(adapter.mail, 'send', fail)
    with app.app_context(), pytest.raises(EmailError, match=message):
        adapter.send_email_message('to@example.com', 'subject', 'html', 'text', 'from@example.com', 'Name')


def test_sendgrid_adapter_sends_with_current_api(app, monkeypatch):
    pytest.importorskip('sendgrid')
    from flask_user.email_adapters import SendgridEmailAdapter
    app.config['SENDGRID_API_KEY'] = 'key'
    adapter = SendgridEmailAdapter(app)
    app.testing = False
    sent = []
    monkeypatch.setattr(adapter.sg, 'send', lambda mail: sent.append(mail.get()))
    with app.app_context():
        adapter.send_email_message('to@example.com', 'subject', '<p>html</p>', 'text', 'from@example.com', 'Name')
    assert sent[0]['from'] == {'email': 'from@example.com', 'name': 'Name'}
    assert sent[0]['personalizations'][0]['to'] == [{'email': 'to@example.com'}]
    assert [content['type'] for content in sent[0]['content']] == ['text/plain', 'text/html']


def test_pynamo_adapter_finds_case_insensitive(monkeypatch):
    pytest.importorskip('pynamodb')
    from pynamodb.attributes import UnicodeAttribute
    from pynamodb.models import Model
    from flask_user.db_adapters import PynamoDbAdapter

    class User(Model):
        id = UnicodeAttribute(hash_key=True)
        email = UnicodeAttribute()

    user = User(id='1', email='Member@example.com')
    monkeypatch.setattr(User, 'scan', lambda *args, **kwargs: iter([user]))
    adapter = PynamoDbAdapter(types.SimpleNamespace(user_manager=types.SimpleNamespace(USER_IFIND_MODE='ifind')))
    assert adapter.ifind_first_object(User, email='mEmber@example.com') is user
    assert adapter.ifind_first_object(User, email='other@example.com') is None
    monkeypatch.setattr(User, 'scan', lambda *args, **kwargs: iter([]))
    assert adapter.find_first_object(User, email='x') is None
