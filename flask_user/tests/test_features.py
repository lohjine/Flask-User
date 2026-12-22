"""Tests for invitations, private registration, customization hooks, Auth0 and sendmail."""

import types
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from flask_user import ConfigError, EmailError, UserManager
from flask_user.tests.test_security import NOW, add_user, make_app, sign_in


def register(client, url='/user/register', email='new@example.com', password='Password1', **kwargs):
    return client.post(url, data=dict(email=email, password=password, retype_password=password, **kwargs))


def user_count(app):
    with app.app_context():
        return app.t.User.query.count()


# *** Registration ***

def test_registration_does_not_reveal_registered_emails():
    app = make_app()
    add_user(app, email='known@example.com')
    known, new = app.test_client(), app.test_client()
    responses = [register(known, email='known@example.com'), register(new, email='new@example.com')]
    assert responses[0].location == responses[1].location
    pages = [client.get('/').text.replace(email, 'EMAIL')
             for client, email in ((known, 'known@example.com'), (new, 'new@example.com'))]
    assert 'A confirmation email has been sent to EMAIL' in pages[0]
    assert pages[0] == pages[1]

    # The owner of the address is informed instead
    recipient, subject, text = app.mailbox[0]
    assert recipient == 'known@example.com'
    assert 'You already have an account' in subject
    assert 'http://localhost/user/forgot-password' in text
    assert 'Dear User' in text
    assert user_count(app) == 2


def test_registration_with_other_errors_does_not_reveal_registered_emails():
    app = make_app()
    add_user(app, email='known@example.com')
    pages = [register(app.test_client(), email=email, password='x').text.replace(email, 'EMAIL')
             for email in ('known@example.com', 'new@example.com')]
    assert 'Password must have' in pages[0]
    assert pages[0] == pages[1]
    assert app.mailbox == []


@pytest.mark.parametrize('config', [
    dict(USER_SHOW_EMAIL_DOES_NOT_EXIST=True),
    dict(USER_ENABLE_CONFIRM_EMAIL=False),
])
def test_registration_can_show_that_an_email_is_in_use(config):
    app = make_app(**config)
    add_user(app, email='known@example.com')
    assert 'This Email is already in use' in register(app.test_client(), email='known@example.com').text


def test_customize_new_user():
    app = make_app()

    class CustomUserManager(UserManager):
        def customize_new_user(self, user, register_form):
            user.username = 'user-' + register_form.email.data
    app.user_manager.__class__ = CustomUserManager
    register(app.test_client())
    assert app.t.value(app.t.User, 1, 'username') == 'user-new@example.com'


def test_failed_registration_email_leaves_nothing_behind():
    app = make_app(multiple_emails=True)

    def fail(*args):
        raise EmailError('Mail server is down')
    app.user_manager.email_adapter.send_email_message = fail
    with pytest.raises(EmailError):
        register(app.test_client())
    with app.app_context():
        assert app.t.User.query.count() == app.t.UserEmail.query.count() == 0


def test_username_can_not_be_registered_twice_while_signed_in():
    app = make_app(USER_ENABLE_USERNAME=True)
    add_user(app, username='joe', email='joe@example.com')
    client = app.test_client()
    client.post('/user/sign-in', data=dict(username='joe', password='Password1'))
    assert 'This Username is already in use' in register(client, username='joe').text


def test_username_capitals_can_be_changed():
    app = make_app(USER_ENABLE_USERNAME=True)
    user_id = add_user(app, username='joe', email='joe@example.com')
    add_user(app, username='ann', email='ann@example.com')
    client = app.test_client()
    client.post('/user/sign-in', data=dict(username='joe', password='Password1'))
    for username, expected in (('Joe', 'Joe'), ('Ann', 'Joe')):
        client.post('/user/change-username', data=dict(new_username=username, old_password='Password1'))
        assert app.t.value(app.t.User, user_id, 'username') == expected


# *** Invitations ***

@pytest.fixture(params=[False, True])
def invite_app(request):
    app = make_app(multiple_emails=request.param, invitations=True, USER_REQUIRE_INVITATION=True)
    user_id = add_user(app, email='host@example.com')
    if request.param:
        app.t.add(app.t.UserEmail, user_id=user_id, email='host@example.com', email_confirmed_at=NOW, is_primary=True)
    app.host = sign_in(app, 'host@example.com')
    return app


def invite(app, email='guest@example.com'):
    app.host.post('/user/invite', data=dict(email=email))
    recipient, subject, text = app.mailbox.pop()
    assert recipient == email
    return text.split('http://localhost')[1].split()[0]


def test_invitation_can_be_used_once(invite_app):
    first_url, second_url = invite(invite_app), invite(invite_app)
    guest = invite_app.test_client()
    register(guest, first_url, 'guest@example.com')
    assert guest.get('/member').status_code == 200    # Confirmed by the invitation

    for url in (first_url, second_url):
        client = invite_app.test_client()
        assert register(client, url, 'other@example.com').location == '/user/sign-in'
    assert user_count(invite_app) == 2


def test_invitation_survives_a_failed_registration(invite_app):
    url = invite(invite_app)
    register(invite_app.test_client(), url, 'guest@example.com', password='x')
    register(invite_app.test_client(), url, 'guest@example.com')
    assert user_count(invite_app) == 2


# *** Multiple emails ***

def test_unconfirmed_extra_email_does_not_belong_to_the_user():
    app = make_app(multiple_emails=True)
    attacker_id = add_user(app)
    app.t.add(app.t.UserEmail, user_id=attacker_id, email='attacker@example.com', email_confirmed_at=NOW, is_primary=True)
    attacker = sign_in(app, 'attacker@example.com')
    attacker.post('/user/manage-emails', data=dict(email='victim@example.com'))

    # The owner does not get access to (or gets lured into) the account of the attacker
    victim = app.test_client()
    victim.post('/user/forgot-password', data=dict(email='victim@example.com'))
    assert app.mailbox == []

    register(victim, email='victim@example.com')
    recipient, subject, text = app.mailbox.pop()
    victim.get(text.split('http://localhost')[1].split()[0])
    assert victim.get('/member').status_code == 200
    with app.app_context():
        assert app.t.UserEmail.query.filter_by(email='victim@example.com').one().user_id != attacker_id


# *** Other fixes ***

def test_next_url_is_decoded_once():
    app = make_app()
    add_user(app, email='joe@example.com')
    client = app.test_client()
    page = client.get(client.get('/member?q=a%26b%25').location).text
    assert 'value="/member?q=a%26b%25"' in page


def test_mail_problem_does_not_break_a_saved_password_change():
    app = make_app()
    add_user(app, email='joe@example.com')
    client = sign_in(app, 'joe@example.com')

    def fail(*args):
        raise EmailError('Mail server is down')
    app.user_manager.email_adapter.send_email_message = fail
    response = client.post('/user/change-password', data=dict(
        old_password='Password1', new_password='Password2', retype_password='Password2'))
    assert response.status_code == 302


def test_sendmail_adapter(monkeypatch):
    from flask_user.email_adapters import SendmailEmailAdapter
    app = make_app(TESTING=False)
    adapter = SendmailEmailAdapter(app)
    calls = []
    monkeypatch.setattr('subprocess.run', lambda command, input, **kwargs: calls.append((command, input.decode())))
    with app.app_context():
        adapter.send_email_message('joe@example.com', 'Subject', '<p>Html</p>', 'Text', 'noreply@example.com', 'My, App')
        with pytest.raises(ValueError):    # No header injection
            adapter.send_email_message('joe@example.com', 'a\nBcc: x@example.com', '', '', 'noreply@example.com', 'App')
    command, message = calls[0]
    assert command == ['/usr/sbin/sendmail', '-t', '-i']
    assert 'To: joe@example.com' in message
    assert 'From: "My, App" <noreply@example.com>' in message
    assert '<p>Html</p>' in message

    adapter.sendmail_path = '/does/not/exist'
    monkeypatch.undo()
    with app.app_context(), pytest.raises(EmailError, match='MAIL_MAILER'):
        adapter.send_email_message('joe@example.com', 'Subject', '', '', 'noreply@example.com', 'App')


# *** Auth0 ***

AUTH0 = dict(USER_ENABLE_AUTH0=True, USER_ENABLE_EMAIL=False,
             AUTH0_DOMAIN='tenant.auth0.com', AUTH0_CLIENT_ID='id', AUTH0_CLIENT_SECRET='secret')


@pytest.fixture()
def auth0(monkeypatch):
    app = make_app(**AUTH0)
    app.profile = dict(email='joe@example.com', email_verified=True, given_name='Joe')

    def reply(expected_url, data):
        def request(url, **kwargs):
            assert url == expected_url
            app.request = kwargs
            return types.SimpleNamespace(json=lambda: data(), raise_for_status=lambda: None)
        return request
    monkeypatch.setattr(requests, 'post', reply('https://tenant.auth0.com/oauth/token', lambda: dict(access_token='token')))
    monkeypatch.setattr(requests, 'get', reply('https://tenant.auth0.com/userinfo', lambda: app.profile))
    return app


def auth0_sign_in(client, next_url='/member', **changes):
    location = urlparse(client.get('/user/auth0/sign-in', query_string=dict(next=next_url)).location)
    query = {name: values[0] for name, values in parse_qs(location.query).items()}
    assert (location.netloc, location.path) == ('tenant.auth0.com', '/authorize')
    assert query['redirect_uri'] == 'http://localhost/callbacks/auth0'
    return client.get('/callbacks/auth0', query_string={'code': 'code', 'state': query['state'], **changes})


def test_auth0_sign_in(auth0):
    client = auth0.test_client()
    page = client.get(client.get('/member').location).text
    assert '/user/auth0/sign-in?next=/member' in page

    assert auth0_sign_in(client).location == '/member'
    assert client.get('/member').text == 'joe@example.com'
    assert auth0.request['headers'] == {'Authorization': 'Bearer token'}

    assert client.get('/user/sign-out').location == \
        'https://tenant.auth0.com/v2/logout?client_id=id&returnTo=http%3A%2F%2Flocalhost%2F'
    assert client.get('/member').status_code == 302

    assert auth0_sign_in(client).location == '/member'
    assert user_count(auth0) == 1    # The same user


@pytest.mark.parametrize('changes', [dict(state='forged'), dict(state=''), dict(code=''), dict(state='é')])
def test_auth0_rejects_invalid_callbacks(auth0, changes):
    client = auth0.test_client()
    assert auth0_sign_in(client, **changes).location == '/user/sign-in'
    assert client.get('/member').status_code == 302
    assert auth0.test_client().get('/callbacks/auth0?code=code&state=').location == '/user/sign-in'


def test_auth0_requires_a_verified_email(auth0):
    auth0.profile['email_verified'] = False
    assert auth0_sign_in(auth0.test_client()).location == '/user/sign-in'
    assert user_count(auth0) == 0


def test_auth0_does_not_leave_the_site(auth0):
    assert auth0_sign_in(auth0.test_client(), next_url='https://evil.example/x').location == '/x'
    assert auth0_sign_in(auth0.test_client(), next_url='//evil.example').location == '/'


def test_auth0_provider_failure(auth0, monkeypatch):
    def fail(url, **kwargs):
        raise requests.ConnectionError
    monkeypatch.setattr(requests, 'post', fail)
    assert auth0_sign_in(auth0.test_client()).location == '/user/sign-in'


def test_auth0_does_not_accept_passwords(auth0):
    add_user(auth0, email='old@example.com', username='old')
    client = auth0.test_client()
    client.post('/user/sign-in', data=dict(username='old', email='old@example.com', password='Password1'))
    assert client.get('/member').status_code == 302
    assert client.get('/user/register').status_code == 404


def test_auth0_settings_are_checked():
    with pytest.raises(ConfigError, match='AUTH0_CLIENT_SECRET'):
        make_app(**{**AUTH0, 'AUTH0_CLIENT_SECRET': ''})
