""" This module implements utility functions to offer translations.
It uses Flask-Babel (optional) to manage domain specific translation files.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

import io
import os
from flask import current_app, has_app_context, request

_translations_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'translations')

# Load Flask-User translations, if Flask-Babel has been installed
try:
    from babel.messages.mofile import write_mo
    from babel.messages.pofile import read_po
    from babel.support import NullTranslations, Translations
    from flask_babel import Domain, get_locale
    from flask_babel.speaklater import LazyString

    class FlaskUserDomain(Domain):
        """Reads the .po files directly, so that they do not need to be compiled into .mo files."""

        def get_translations(self):
            locale = get_locale()
            language_code = locale.language if locale else 'en'
            if language_code not in self.cache:
                self.cache[language_code] = self._load_translations(language_code)
            return self.cache[language_code]

        def _load_translations(self, language_code):
            po_filename = os.path.join(_translations_dir, language_code, 'LC_MESSAGES', 'flask_user.po')
            if not os.path.isfile(po_filename):
                return NullTranslations()
            mo_file = io.BytesIO()
            with open(po_filename, 'rb') as po_file:
                write_mo(mo_file, read_po(po_file, locale=language_code))
            mo_file.seek(0)
            return Translations(mo_file, domain='flask_user')

    # Retrieve Flask-User translations from the flask_user/translations directory
    domain_translations = FlaskUserDomain(_translations_dir, domain='flask_user')
except ImportError:
    domain_translations = None

def _babel_is_initialized():
    # Flask-Babel may be installed without being used by this app
    return bool(domain_translations) and has_app_context() and 'babel' in current_app.extensions

def gettext(string, **variables):
    if _babel_is_initialized():
        return domain_translations.gettext(string, **variables)
    return string % variables if variables else string

def lazy_gettext(string, **variables):
    # Lazy strings are translated when they are rendered
    return LazyString(gettext, string, **variables) if domain_translations else gettext(string, **variables)

def set_default_domain():
    """Let templates use the Flask-User translations during the current request."""
    if _babel_is_initialized():
        domain_translations.as_default()

def get_language_codes():
    language_codes = []
    for folder in os.listdir(_translations_dir):
        locale_dir = os.path.join(_translations_dir, folder, 'LC_MESSAGES')
        if not os.path.isdir(locale_dir):
            continue
        language_codes.append(folder)
    return language_codes

def init_translations(babel):
    # Install a language selector if one has not yet been installed
    if babel and domain_translations and babel.locale_selector is None:
        # Match the available languages with the languages from the user's browser's accept header
        def get_locale():
            return request.accept_languages.best_match(get_language_codes()) if request else None

        babel.locale_selector = get_locale
