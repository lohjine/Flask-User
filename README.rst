Flask-User v1.1
===============

.. image:: https://travis-ci.org/lingthio/Flask-User.svg?branch=master
    :target: https://travis-ci.org/lingthio/Flask-User

.. image:: https://codecov.io/gh/lingthio/Flask-User/branch/master/graph/badge.svg
    :target: https://codecov.io/gh/lingthio/Flask-User

.. image:: https://img.shields.io/pypi/v/Flask-User.svg
    :target: https://pypi.org/project/Flask-User

.. image:: https://img.shields.io/pypi/pyversions/Flask-User.svg
    :target: https://pypi.org/project/Flask-User

.. image:: https://img.shields.io/pypi/l/Flask-User?style=flat
    :target: https://pypi.org/project/Flask-User

| **Attention:**
| Flask-User v1.1 is a Production/Stable version.
| Upgrading an existing site? See `UPGRADING.md <https://github.com/lohjine/Flask-User-starter-app/blob/master/UPGRADING.md>`_ of the starter app.
| The previous version is `Flask-User v0.6 <http://flask-user.readthedocs.io/en/v0.6/>`_.


User Authentication and Management
----------------------------------
| So, you're writing a Flask web application and would like to authenticate your users.
| You start with a simple **Login** page, but soon enough you'll need to handle:

* **Registrations** and **Email Confirmations**
* **Change Usernames**, **Change Passwords**, and **Forgotten Passwords**

And wouldn't it be nice to also offer:

* **Added Security**
* **Increased Reliability**
* **Role-based Authorization**
* **Internationalization** (Chinese, Dutch, English, Farsi, Finnish, French, German, Italian, Polish, Russian, Slovak, Spanish, Swedish, Turkish and Ukrainian)


Customizable, yet Ready to use
------------------------------
* **Largely Configurable** -- By overriding configuration settings.
* **Fully Customizable** -- By overriding methods and properties.
* **Ready to use** -- Through sensible defaults.
* Supports **SQL** databases via Flask-SQLAlchemy.
* Supports **MongoDB** (MongoEngine) and **DynamoDB** (PynamoDB) databases.
* Sends email via **SMTP**, **SendGrid** or **sendmail**.
* Signs in with a password, or with **Auth0**.


Well documented
---------------
- `Latest documentation <https://flask-user.readthedocs.io/en/latest/>`_
- `Flask-User v0.6 documentation <https://flask-user.readthedocs.io/en/v0.6/>`_
- `Flask-User v0.5 documentation <https://flask-user.readthedocs.io/en/v0.5/>`_

Additional features
-------------------
* **MIT License**
* **Tested** on Python 3.10 through 3.14. Coverage: Over 90%.
* **Event hooking** -- Through efficient signals.
* **Support for multiple emails per user**

Minimal Requirements
--------------------
- Python 3.10+
- bcrypt 4+
- cryptography 42+
- Flask 3.0+
- Flask-Login 0.6.3+
- Flask-WTF 1.2+
- passlib 1.9+

Optional Requirements
---------------------
The default install targets the SQLAlchemy and SMTP path. Optional integrations
are available as extras when an application explicitly uses them::

    pip install Flask-User[i18n]       # Translations, through Flask-Babel
    pip install Flask-User[mongo]
    pip install Flask-User[pynamodb]
    pip install Flask-User[dynamodb]
    pip install Flask-User[sendgrid]
    pip install Flask-User[sendmail]

Alternatives
------------
* `Flask-Login <https://flask-login.readthedocs.org/en/latest/>`_
* `Flask-Security <https://pythonhosted.org/Flask-Security/>`_

Authors
-------
| **Lead developer and Maintainer**
| Ling Thio -- https://github.com/lingthio
|
| **Collaborators and Maintainers**
| Andrey Semakin -- https://github.com/and-semakin
|
| **Contributors**
| `Many contributors <https://github.com/lingthio/Flask-User/graphs/contributors>`_

Contact us
----------
.. image:: http://img.shields.io/static/v1?label=Issues&message=Flask-User&logo=github
    :target: https://github.com/lingthio/Flask-User/issues

.. image:: https://badges.gitter.im/Flask-User/community.svg
    :target: https://gitter.im/Flask-User/community?utm_source=badge&utm_medium=badge&utm_campaign=pr-badge

.. image:: http://img.shields.io/static/v1?label=Telegram&message=@flask_user&logo=telegram&color=blue
    :target: https://t.me/flask_user
