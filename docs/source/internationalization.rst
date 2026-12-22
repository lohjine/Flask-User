Internationalization
====================
Flask-User ships with the following language translations:

* Chinese Simplified (zh)
* Dutch (nl)
* English (en)
* German (de)
* Farsi (fa)
* Finnish (fi)
* French (fr)
* Italian (it)
* Polish (pl)
* Russian (ru)
* Slovak (sk)
* Spanish (es)
* Swedish (sv)
* Turkish (tr)
* Ukrainian (uk)

They can be found in the Flask-User installation directory, under the ``translations`` subdirectory.
Each translation file is called ``flask_user.po`` (called a domain translation)
to differentiate from your application's translations, typically called ``messages.po``.
Flask-User reads the ``.po`` files directly; they do not need to be compiled.

REQUIRED: Installing Flask-Babel
--------------------------------
Flask-User uses ``Flask-Babel``. The older ``Flask-BabelEx`` does not support Flask 3
and is no longer used::

    pip install Flask-Babel

REQUIRED: Initializing Flask-Babel
----------------------------------

Flask-Babel must be initialized:

    - After Flask initialization
    - After the app config has been loaded
    - Before Flask-User initialization

Example::

    from flask import Flask, request
    from flask_babel import Babel
    from flask_user import UserManager
        ...
    # Setup Flask
    app = Flask(__name__)
        ...
    # Read applicaton config
    app.config.from_object('app.config.settings')
        ...
    # Initialize Flask-Babel
    babel = Babel(app)
        ...
    # Initialize Flask-User
    user_manager = UserManager(app, db, User)

REQUIRED: Setting your browser language preference
--------------------------------------------------
You will need to add and prioritize one of the Flask-User supported languages
in your browser.

For Google Chrome:

- Chrome > Preferences. Search for 'Language'.
- Expand the 'Language' bar > Add languages.
- Check the 'Dutch' checkbox > Add.
- Make sure to move it to the top: Three dots > Move to top.

You can test this with the :doc:`basic_app`.
