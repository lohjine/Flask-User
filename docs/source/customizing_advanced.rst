Advanced Customizations
=======================
.. include:: includes/customizing_submenu.rst

--------

.. _CustomizingManagers:

Customizing the Email, Password and Token Managers
--------------------------------------------------

Developers can customize the EmailManager, the PasswordManager, and the TokenManager as follows::

    # Customize the EmailManager
    from flask_user import EmailManager
    class CustomEmailManager(EmailManager):
        ...

    # Customize the PasswordManager
    from flask_user import PasswordManager
    class CustomPasswordManager(PasswordManager):
        ...

    # Customize the TokenManager
    from flask_user import TokenManager
    class CustomTokenManager(TokenManager):
        ...

    # Setup Flask-User
    user_manager = UserManager(app, db, User)

    # Customize Flask-User managers
    user_manager.email_manager = CustomEmailManager(app)
    user_manager.password_manager = CustomPasswordManager(app, 'bcrypt')
    user_manager.token_manager = CustomTokenManager(app)

.. seealso::

    | :ref:`EmailManager`,
    | :ref:`PasswordManager`, and
    | :ref:`TokenManager`.

--------

.. _CustomizingUserManager:

Customizing new users, confirmation and invitations
---------------------------------------------------

Override these UserManager methods, instead of copying one of its views into your app.
Your app then keeps receiving the fixes to those views::

    # Customize the UserManager
    from flask_user import UserManager
    class CustomUserManager(UserManager):

        # Set additional properties of a new user, before it is saved
        def customize_new_user(self, user, register_form):
            user.unsubscribe_key = secrets.token_urlsafe(20)

        # Let users sign in without a confirmed email address if there is another way to verify them
        def user_is_confirmed(self, user):
            return bool(user.oauth) or super().user_is_confirmed(user)

        # Keep accepted invitations, instead of deleting them.
        # Note: your app must then make sure that they can not be used again.
        def invitation_accepted(self, user_invitation):
            ...

    # Setup Flask-User
    user_manager = CustomUserManager(app, db, User)

``register_form`` is None when a user did not register with a form, such as with Auth0.

--------

Implementing a CustomDbAdapter
------------------------------

See :ref:`CustomDbAdapters`

Implementing a CustomEmailAdapter
---------------------------------

See :ref:`CustomEmailAdapters`

--------

.. include:: includes/customizing_submenu.rst
