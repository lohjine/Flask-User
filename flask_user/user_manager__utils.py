"""This module implements UserManager utility methods.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

from urllib.parse import unquote, urlsplit, urlunsplit

from flask_login import current_user


# This class mixes into the UserManager class.
# Mixins allow for maintaining code and docs across several files.
class UserManager__Utils(object):
    """Flask-User utility methods."""

    # Flask-Login 0.2 uses functions while 0.3 uses properties
    def call_or_get(self, function_or_property):
        """| Calls ``function_or_property`` if it's a function.
        | Gets ``function_or_property`` otherwise.

        In Flask-Login 0.2 ``is_authenticated`` and ``is_active`` were
        implemented as functions, while in 0.3+ they are implemented as properties.

        Example::

            if self.call_or_get(current_user.is_authenticated):
                pass
        """
        return function_or_property() if callable(function_or_property) else function_or_property

    def email_is_available(self, new_email):
        """Check if ``new_email`` is available.

        | Returns True if ``new_email`` does not exist or belongs to the current user.
        | Return False otherwise.
        """

        user, user_email = self.db_manager.get_user_and_user_email_by_email(new_email)
        return (user == None)

    def generate_token(self, *args):
        """Convenience method that calls self.token_manager.generate_token(*args)."""
        return self.token_manager.generate_token(*args)

    def generate_confirm_email_token(self, object_id):
        """Generate a purpose-scoped email confirmation token."""
        return self.generate_token('confirm_email', object_id)

    def generate_invite_token(self, user_invitation_id):
        """Generate a purpose-scoped invitation token."""
        return self.generate_token('invite_user', user_invitation_id)

    def generate_reset_password_token(self, user):
        """Generate a reset token that is invalidated by password changes."""
        return self.generate_token('reset_password', user.id, user.password[-8:])

    def hash_password(self, password):
        """Convenience method that calls self.password_manager.hash_password(password)."""
        return self.password_manager.hash_password(password)

    def make_safe_url(self, url):
        """Makes a URL safe by removing optional hostname and port.

        Example:

            | ``make_safe_url('https://hostname:80/path1/path2?q1=v1&q2=v2#fragment')``
            | returns ``'/path1/path2?q1=v1&q2=v2#fragment'``

        Override this method if you need to allow a list of safe hostnames.
        """
        if isinstance(url, bytes):
            url = url.decode()

        if not url or url == "b''":
            return '/'

        # Browsers treat backslashes as slashes and "//host" as another host, and
        # urlsplit() does not see hosts hidden that way (PYSEC-2021-337). Reject
        # anything that could leave the site instead of trying to repair it.
        url = str(url).strip()
        decoded_url = unquote(url)
        if '\\' in decoded_url or decoded_url.startswith('//') \
                or any(ord(character) < 32 for character in decoded_url):
            return '/'
        try:
            parts = urlsplit(url)
        except ValueError:
            return '/'
        decoded_path = unquote(parts.path)
        if '\\' in decoded_path or decoded_path.startswith('//') \
                or any(ord(character) < 32 for character in decoded_path):
            return '/'

        # Keep only the local path, query and fragment.
        path = parts.path or '/'
        if not path.startswith('/'):
            return '/'
        return urlunsplit(('', '', path, parts.query, parts.fragment))

    def prepare_domain_translations(self):
        """Set domain_translations for current request context."""
        from .translation_utils import domain_translations
        if domain_translations:
            domain_translations.as_default()

    def verify_password(self, password, password_hash):
        """Convenience method that calls self.password_manager.verify_password(password, password_hash).
        """
        return self.password_manager.verify_password(password, password_hash)

    def verify_token(self, token, expiration_in_seconds=None):
        """Convenience method that calls self.token_manager.verify_token(token, expiration_in_seconds)."""
        return self.token_manager.verify_token(token, expiration_in_seconds)

    def verify_confirm_email_token(self, token):
        """Verify and decode a purpose-scoped email confirmation token."""
        return self._verify_purpose_token(token, 'confirm_email', self.USER_CONFIRM_EMAIL_EXPIRATION)

    def verify_invite_token(self, token):
        """Verify and decode a purpose-scoped invitation token."""
        return self._verify_purpose_token(token, 'invite_user', self.USER_INVITE_EXPIRATION)

    def verify_reset_password_token(self, token):
        """Verify and decode a purpose-scoped reset password token."""
        return self._verify_purpose_token(token, 'reset_password', self.USER_RESET_PASSWORD_EXPIRATION)

    def _verify_purpose_token(self, token, purpose, expiration_in_seconds):
        data_items = self.verify_token(token, expiration_in_seconds)
        if not data_items or data_items[0] != purpose:
            return None
        return data_items[1:]
