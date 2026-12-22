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
The default installation supports the maintained SQLAlchemy and SMTP path.
Legacy optional adapters are available through extras when an application
explicitly needs them::

    pip install Flask-User[i18n]       # Translations, through Flask-Babel
    pip install Flask-User[mongo]      # Flask-MongoEngine/MongoEngine
    pip install Flask-User[pynamodb]   # PynamoDB
    pip install Flask-User[dynamodb]   # Flask-Flywheel
    pip install Flask-User[sendgrid]   # SendGrid
    pip install Flask-User[sendmail]   # Flask-Sendmail

These integrations depend on external services or system mailers and should be
verified in the target environment.

