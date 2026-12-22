Change history
==============

With **v1.0** we simplified customization
by allowing developers to override or extend ``UserManager`` properties and methods.

We increased security by having the TokenManager accept parts of passwords,
in addition to the user ID, to invalidate tokens after a password has changed.
The TokenManager now also excepts IDs other than small integers.

Hashlib password hashing is completely configurable through two config settings:
``USER_PASSLIB_CRYPTCONTEXT_SCHEMES`` and ``USER_PASSLIB_CRYPTCONTEXT_KEYWORDS``.
Example: ``SCHEMES=['bcrypt', 'argon2']``, ``KEYWORDS=dict(bcrypt__rounds=12, argon2__memory_cost=512)``.

We added support for MongoDBs (through Flask-MongoEngine)
and for DynamoDBs (through Flask-Flywheel).

We introduced the EmailAdapter interface to support sending emails not only via SMTP,
but also via ``sendmail``, SendGrid, and custom EmailAdapters.

For all of the above we finally had to break compatibility with **v0.6 (stable)**.
For non-customized Flask-User apps, the porting is relatively straightforward.
See the 'Porting from v0.6 to v1.0+' section in our docs.

* v1.1.0 (December 2026):

  Upgrade notes -- please read these when you update an existing app:

    * Remove ``|safe`` from the flash messages in your own page template
      (``{{ message|safe }}`` becomes ``{{ message }}``). Use
      ``flash(Markup(...))`` for your own messages that contain HTML.
    * If you customized ``manage_emails.html``: the email actions now need a
      ``POST`` form with a CSRF token. Copy the new template as a starting point.
    * The built-in templates now use Bootstrap 5. Apps that kept a Bootstrap 3
      layout should also keep their own copies of the ``flask_user`` templates.
    * ``generate_confirm_email_token()`` now takes the User (or UserEmail)
      object instead of its ID. Confirmation and reset links that were sent
      before this update stop working; users can request new ones.
    * If you copied ``register_view()`` into your UserManager, delete your copy
      and move your additions to the new ``customize_new_user()`` method. A copy
      does not receive the fixes below. Copies from v1.0.2.2 also reject every
      invitation, because they read the wrong part of the new tokens.
    * Accepted invitations are deleted. Override ``invitation_accepted()`` if your
      app needs to keep them.
    * MongoDB apps: use ``mongoengine`` instead of Flask-MongoEngine, which does
      not support Flask 3. Call ``mongoengine.connect()`` and pass ``None`` as ``db``.
    * Removed the ``USER_AUTO_LOGIN`` setting, which did nothing.
    * Python 3.10 or higher and passlib 1.9 or higher are required.

    See ``UPGRADING.md`` in the `Flask-User-starter-app
    <https://github.com/lohjine/Flask-User-starter-app>`_ for step by step instructions.

  Security fixes:

    * Signing in with a wildcard such as ``%@example.com`` matched other users.
      Emails and usernames are now compared exactly (and case insensitive).
      This also fixes sign-in for ``john_doe@...`` when ``johnxdoe@...`` exists.
    * Confirmation links only confirm the email address they were sent to.
      Before, a link could confirm an email address that was entered later.
    * Confirmation links sign in only once. They kept working as a password-less
      sign-in link until they expired.
    * Opening a reset password link no longer confirms the email address. This
      now happens after the password has been replaced, and for the address that
      received the link.
    * Flash messages are escaped. The address of a forbidden page was shown as
      HTML, which allowed cross-site scripting.
    * Disabled accounts are signed out right away, instead of keeping access
      until their session or 'remember me' cookie expires.
    * Deleting, confirming and selecting a primary email requires a ``POST`` with
      a CSRF token, and only a confirmed email can become the primary email.
    * The resend confirmation form, the registration form and the sign-in response
      time no longer reveal which emails are registered. The owner of the address
      gets an email instead. Set ``USER_SHOW_EMAIL_DOES_NOT_EXIST = True`` to show
      'This Email is already in use' as before.
    * An invitation can only be used once.
    * With multiple emails per user, an unconfirmed extra address no longer gives
      its owner access to the account that added it, or stops them from registering.

  Other fixes:

    * Users stay signed in after changing their own password. Their other
      sessions are still signed out.
    * Fixed errors (HTTP 500) for sessions of deleted accounts, and for signing
      in to an account without a password.
    * ``current_user == user`` now works. It was always false.
    * ``form.validate_on_submit()`` now works with the Flask-User forms.
    * ``USER_IFIND_MODE = 'nocase_collation'`` is honored for SQL databases.
    * The registration email asks to confirm the email in its subject again.
    * ``MAIL_DEFAULT_SENDER`` may be a ``(name, email)`` tuple.
    * Wrong SMTP credentials are reported as such, and not as a connection error.
    * Fixed the SendGrid adapter for sendgrid 6. Adapters no longer print emails to
      the console.
    * The MongoDB, PynamoDB, Flywheel and sendmail adapters work with Flask 3. They
      no longer need Flask-MongoEngine, Flask-Flywheel and Flask-Sendmail.
    * A page address with an encoded ``&`` or ``%`` is preserved when signing in.
    * A mail server problem no longer shows an error page after a password or
      username has been changed.
    * Invitations work together with multiple emails per user.
    * Users can change the capitals of their own username, and can no longer cause
      an error 500 by registering their own username again.
    * HTML emails greet users by the address they are sent to, also with multiple
      emails per user.

  Improvements:

    * New ``customize_new_user()``, ``user_is_confirmed()`` and
      ``invitation_accepted()`` methods to customize without copying views.
    * Signing in with Auth0 works (``USER_ENABLE_AUTH0``). See ``auth0_app.py``.
    * Translations work again. They now use Flask-Babel
      (``pip install Flask-User[i18n]``), because Flask-BabelEx does not support
      Flask 3. Translation files no longer need to be compiled.
    * The built-in templates use Bootstrap 5, loaded with integrity hashes, and
      tell password managers which field is which.
    * Support for Python 3.14.
    * The example apps work again, and no longer expose the debugger to the
      network. They are no longer installed along with the package.
    * The documentation builds with current Sphinx versions, and ``fabfile.py``
      works with current Fabric versions.

  Earlier changes:

    * Fixed open redirects through ``make_safe_url`` (PYSEC-2021-337): URLs
      whose host is hidden behind backslashes, extra slashes, percent-encoded
      separators, or control characters now resolve to ``/`` instead of
      leaving the site. Covered by ``flask_user/tests/test_safe_url.py``.
    * Dropped Python 2 and legacy Python 3 support.
    * Removed Python 2 urllib and Flask-WTF import fallbacks and obsolete
      ``from __future__ import print_function`` imports.
    * Updated development dependency floors for the modern Flask 3 and
      Flask-SQLAlchemy 3 stack.
    * Moved optional database and email integrations into explicit packaging
      extras.
    * Scoped built-in account action tokens by purpose so confirmation, reset
      password, and invitation links cannot be used interchangeably.
    * Reset password tokens now include the current password hash suffix, so
      they are invalidated after a password change.
    * Preserved field-level validation errors on failed change-password
      submissions and fixed library test client isolation for modern pytest.
    * Replaced active ``datetime.utcnow()`` usage in library views and tests
      with UTC-aware timestamp creation while storing the existing naive UTC
      values.
* v1.0.2.3:
    * Display "flash" message when change password fails
      (see `#239 <https://github.com/lingthio/Flask-User/issues/239>`_).
* v1.0.2.2:
    * Added new settings to ``UserManager`` which can be used to customize page
      footers: ``USER_APP_VERSION``, ``USER_CORPORATION_NAME``, and
      ``USER_COPYRIGHT_YEAR`` (see `#280 <https://github.com/lingthio/Flask-User/issues/280>`_).
    * Fixed crash when one tried to change username and ``USER_ENABLE_EMAIL``
      was falsy (see `#267 <https://github.com/lingthio/Flask-User/issues/267>`_).
* v1.0.2.1:
    * Added Slovak, Polish and Ukrainian translations.
    * Fixed bug in "Password Changed" email template (see `#250 <https://github.com/lingthio/Flask-User/issues/250>`_).
    * Fixed crash when USER_ENABLE_INVITE_USER is set (see `#223 <https://github.com/lingthio/Flask-User/issues/223>`_).
    * Updated min allowed version of ``passlib`` from 1.6 to 1.7 (see `#266 <https://github.com/lingthio/Flask-User/issues/266>`_).
* v1.0.2.0 - Production/Stable release. Dropped support for Python 2.6 and 3.3.
* v1.0.1.5 - Removed callbacks/auth0.
* v1.0.1.4 - Fixed calls to get_primary_user_email_object().
* v1.0.1.3 - Changed custom form class attribute names from something like ``self.register_form`` to something like ``self.RegisterFormClass``
* v1.0.1.2 - Use app.permanent_session_lifetime to limit user session lifetime.
* v1.0.1.1 - Alpha release. Breaks backward compatibility with v0.6.

* v0.6.* - Previous version. No longer supported.
* v0.5.* - Previous version. No longer supported.

