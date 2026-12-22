============
Installation
============

We recommend making use of virtualenv, virtualenvwrapper and pip::

    # Create virtual enviroment
    mkvirtualenv my_app

    # Switch to virtual environment
    workon my_app

    # Install Flask-User
    pip install Flask-User

Optional uninstalls
-------------------
- Flask-User installs bcrypt for its default passlib hash of 'bcrypt'.
- Flask-User installs Flask-Mail for its default SMTPEmailAdapter.
- Flask-User installs Flask-SQLAlchemy for its default SQLDbAdapter.

If you configure/customize Flask-User away from their defaults, certain packages may be uninstalled::

    # Optionally uninstall unused packages
    pip uninstall bcrypt
    pip uninstall Flask-Mail
    pip uninstall Flask-SQLAlchemy

Optional integrations
---------------------
The default installation supports SQLAlchemy and SMTP.
Install one of these extras for other features::

    pip install Flask-User[i18n]       # Translations, through Flask-Babel
    pip install Flask-User[auth0]      # Sign in with Auth0
    pip install Flask-User[mongo]      # MongoDB, through MongoEngine
    pip install Flask-User[pynamodb]   # DynamoDB, through PynamoDB
    pip install Flask-User[dynamodb]   # DynamoDB, through Flywheel (no longer maintained)
    pip install Flask-User[sendgrid]   # SendGrid

