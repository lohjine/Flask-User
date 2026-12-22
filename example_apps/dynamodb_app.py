# This file contains an example Flask-User application.
# To keep the example simple, we are applying some unusual techniques:
# - Placing everything in one file
# - Using class-based configuration (instead of file-based configuration)
# - Using string-based templates (instead of file-based templates)
#
# Flywheel is no longer maintained, and its date fields fail on current Python versions. This example
# can therefore only sign in with a username. Use PynamoDB for new apps. See pynamodb_app.py.

import os

from flask import Flask, render_template_string
from flask_user import login_required, UserManager, UserMixin
from flywheel import Engine, Field, GlobalIndex, Model


# Use a Class-based config to avoid needing a 2nd file
# os.getenv() enables configuration through OS environment variables
class ConfigClass(object):
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'This is an INSECURE secret!! DO NOT use this in production!!')

    # Amazon Web Services settings. Credentials are read from the usual AWS environment variables or files.
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')

    # Flask-User settings
    USER_APP_NAME = "Flask-User DynamoDB App"  # Shown in page footers
    USER_ENABLE_EMAIL = False    # Disable email authentication
    USER_ENABLE_USERNAME = True  # Enable username authentication


def create_app():
    """ Flask application factory """

    # Setup Flask app and app.config
    app = Flask(__name__)
    app.config.from_object(__name__ + '.ConfigClass')

    # Connect to DynamoDB
    db = Engine()
    db.connect_to_region(app.config['AWS_REGION'])

    # Define the User data model. Make sure to add flask_user UserMixin !!!
    class User(Model, UserMixin):
        __metadata__ = {
            "_name": "users",
            'throughput': {
                'read': 1,
                'write': 1,
            },
            'global_indexes': [
                GlobalIndex.all('username-index', 'username').throughput(read=1, write=1),
            ],
        }

        id = Field(hash_key=True)
        active = Field(data_type=bool)

        # User authentication information
        username = Field()
        password = Field()

        # User information
        first_name = Field()
        last_name = Field()

    # Setup Flask-User
    user_manager = UserManager(app, db, User)

    # Create all database tables
    db.register(User)
    db.create_schema()

    # The Home page is accessible to anyone
    @app.route('/')
    def home_page():
        return render_template_string("""
            {% extends "flask_user_layout.html" %}
            {% block content %}
                <h2>Home page</h2>
                <p>This page can be accessed by anyone.</p><br/>
                <p><a href={{ url_for('user.register') }}>Register</a></p>
                <p><a href={{ url_for('user.login') }}>Sign in</a></p>
                <p><a href={{ url_for('home_page') }}>Home page</a> (anyone)</p>
                <p><a href={{ url_for('members_page') }}>Members page</a> (login required)</p>
            {% endblock %}
            """)

    # The Members page is only accessible to authenticated users
    @app.route('/members')
    @login_required  # Use of @login_required decorator
    def members_page():
        return render_template_string("""
            {% extends "flask_user_layout.html" %}
            {% block content %}
                <h2>Members page</h2>
                <p>This page can only be accessed by authenticated users.</p><br/>
                <p><a href={{ url_for('user.register') }}>Register</a></p>
                <p><a href={{ url_for('user.login') }}>Sign in</a></p>
                <p><a href={{ url_for('home_page') }}>Home page</a> (anyone)</p>
                <p><a href={{ url_for('members_page') }}>Members page</a> (login required)</p>
            {% endblock %}
            """)

    return app


# Start development web server
if __name__ == '__main__':
    app = create_app()
    app.run(port=5000, debug=True)    # Never expose the debugger with host='0.0.0.0'

