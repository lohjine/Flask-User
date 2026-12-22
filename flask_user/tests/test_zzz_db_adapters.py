"""Tests the account pages with every NoSQL database adapter.

They run in memory, and are skipped if the packages are not installed. Install them with:
``pip install mongoengine mongomock pynamodb flywheel "moto[dynamodb]"``
"""

import re
import uuid

import pytest
from flask import Flask

from flask_user import UserManager, UserMixin, current_user, login_required


def mongoengine_models():
    db = pytest.importorskip('mongoengine')
    mongomock = pytest.importorskip('mongomock')
    db.disconnect()
    db.connect('test', mongo_client_class=mongomock.MongoClient)

    class User(db.Document, UserMixin):
        active = db.BooleanField(default=True)
        username = db.StringField()
        email = db.StringField()
        email_confirmed_at = db.DateTimeField()
        password = db.StringField(default='')
        roles = db.ListField(db.StringField(), default=[])

    class UserInvitation(db.Document):
        email = db.StringField()
        invited_by_user_id = db.ObjectIdField()

    return None, User, UserInvitation


def pynamodb_models():
    pytest.importorskip('pynamodb')
    from pynamodb.attributes import BooleanAttribute, ListAttribute, UTCDateTimeAttribute, UnicodeAttribute
    from pynamodb.models import Model

    class User(Model, UserMixin):
        class Meta:
            table_name = 'users'
            region = 'us-east-1'
        id = UnicodeAttribute(hash_key=True, default=lambda: str(uuid.uuid4()))
        active = BooleanAttribute()
        username = UnicodeAttribute(null=True)
        email = UnicodeAttribute(null=True)
        email_confirmed_at = UTCDateTimeAttribute(null=True)
        password = UnicodeAttribute(default='')
        roles = ListAttribute(default=list)

    class UserInvitation(Model):
        class Meta:
            table_name = 'user_invitations'
            region = 'us-east-1'
        id = UnicodeAttribute(hash_key=True, default=lambda: str(uuid.uuid4()))
        email = UnicodeAttribute()
        invited_by_user_id = UnicodeAttribute(null=True)

    return None, User, UserInvitation


def flywheel_models():
    pytest.importorskip('flywheel')
    from flywheel import Engine, Field, GlobalIndex, Model

    class User(Model, UserMixin):
        __metadata__ = {'_name': 'users', 'global_indexes': [GlobalIndex.all('username-index', 'username')]}
        id = Field(hash_key=True)
        active = Field(data_type=bool)
        username = Field()
        password = Field()
        roles = Field(data_type=list, default=[])

    engine = Engine()
    engine.connect('us-east-1', access_key='test', secret_key='test')
    engine.register(User)
    return engine, User, None


# Flywheel does not support emails: its date fields fail on current Python versions
BACKENDS_WITH_EMAIL = [mongoengine_models, pynamodb_models]


def make_app(request, **config):
    if request.param is not mongoengine_models:
        moto = pytest.importorskip('moto')
        monkeypatch = request.getfixturevalue('monkeypatch')
        for name in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY'):
            monkeypatch.setenv(name, 'test')    # Never use real credentials
        mock = moto.mock_aws()
        mock.start()
        request.addfinalizer(mock.stop)
    db, User, UserInvitation = request.param()

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY='a-secret-key-for-automated-tests-only',
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        USER_EMAIL_SENDER_EMAIL='noreply@example.com',
        USER_PASSLIB_CRYPTCONTEXT_KEYWORDS=dict(bcrypt__rounds=4),
        **config
    )
    user_manager = UserManager(app, db, User, UserInvitationClass=UserInvitation)
    app.links = []

    def send_email_message(recipient, subject, html, text, *sender):
        app.links += re.findall(r'http://localhost(\S+)', text)
    if user_manager.USER_ENABLE_EMAIL:
        user_manager.email_adapter.send_email_message = send_email_message

    @app.route('/member')
    @login_required
    def member():
        return current_user.username or current_user.email

    @app.route('/')
    def home():
        return ''

    with app.app_context():
        user_manager.db_manager.drop_all_tables()
        user_manager.db_manager.create_all_tables()
    return app


@pytest.fixture(params=BACKENDS_WITH_EMAIL)
def app(request):
    return make_app(request, USER_ENABLE_USERNAME=False, USER_ENABLE_INVITE_USER=True)


@pytest.fixture(params=BACKENDS_WITH_EMAIL + [flywheel_models])
def username_app(request):
    return make_app(request, USER_ENABLE_EMAIL=False)


def register(client, url='/user/register', email='Joe@example.com'):
    return client.post(url, data=dict(email=email, password='Password1', retype_password='Password1'))


def sign_in(client, email='Joe@example.com', password='Password1'):
    client.post('/user/sign-in', data=dict(email=email, password=password))
    return client.get('/member').status_code == 200


def test_account_pages(app):
    client = app.test_client()
    register(client)
    assert not sign_in(client)    # Not confirmed yet
    client.get(app.links[0])
    assert client.get('/member').text == 'Joe@example.com'

    client.post('/user/change-password', data=dict(
        old_password='Password1', new_password='Password2', retype_password='Password2'))
    assert client.get('/member').status_code == 200
    assert not sign_in(app.test_client())
    assert sign_in(app.test_client(), 'JOE@example.com', 'Password2')    # Case insensitive

    app.links.clear()
    client.post('/user/forgot-password', data=dict(email='joe@example.com'))
    client.post(app.links[0], data=dict(new_password='Password3', retype_password='Password3'))
    assert sign_in(app.test_client(), password='Password3')

    # The same email can not register again
    app.links.clear()
    register(app.test_client(), email='joe@EXAMPLE.com')
    assert app.links == ['/user/sign-in', '/user/forgot-password']


def test_sign_in_with_username(username_app):
    client = username_app.test_client()
    data = dict(username='Joe', password='Password1', retype_password='Password1')
    client.post('/user/register', data=data)
    assert client.get('/member').text == 'Joe'
    assert 'already in use' in username_app.test_client().post('/user/register', data=dict(data, username='JOE')).text

    client.post('/user/change-username', data=dict(new_username='Ann', old_password='Password1'))
    client = username_app.test_client()
    client.post('/user/sign-in', data=dict(username='ann', password='Password1'))
    assert client.get('/member').text == 'Ann'

    with username_app.app_context():
        db_manager = username_app.user_manager.db_manager
        user = db_manager.find_user_by_username('Ann')
        db_manager.add_user_role(user, 'admin')
        db_manager.save_object(user)
        assert db_manager.get_user_by_id(user.id).has_roles('admin')
        db_manager.delete_object(user)
        assert db_manager.get_user_by_id(user.id) is None


def test_invitations_and_roles(app):
    client = app.test_client()
    register(client)
    client.get(app.links.pop())
    client.post('/user/invite', data=dict(email='ann@example.com'))
    invitation_url = app.links.pop()
    register(app.test_client(), invitation_url, 'ann@example.com')
    assert sign_in(app.test_client(), 'ann@example.com')
    response = register(app.test_client(), invitation_url, 'eve@example.com')
    assert response.location == '/user/sign-in'    # Already used

    with app.app_context():
        db_manager = app.user_manager.db_manager
        user, user_email = db_manager.get_user_and_user_email_by_email('ann@example.com')
        db_manager.add_user_role(user, 'admin')
        db_manager.save_object(user)
        assert db_manager.get_user_by_id(user.id).has_roles('admin')
        db_manager.delete_object(user)
        assert db_manager.get_user_by_id(user.id) is None
        assert db_manager.get_user_by_id('unknown') is None
