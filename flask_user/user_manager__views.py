"""This module implements UserManager view methods.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

import secrets
from datetime import datetime, timezone
from urllib.parse import quote, urlencode

from flask import current_app, flash, redirect, render_template, request, session, url_for
from flask_login import COOKIE_NAME, current_user, login_user, logout_user
from flask_wtf import FlaskForm
from markupsafe import Markup

from .decorators import login_required
from .forms import EMAIL_IN_USE_MESSAGE
from . import signals
from .translation_utils import gettext as _    # map _() to gettext()


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# This class mixes into the UserManager class.
# Mixins allow for maintaining code and docs across several files.
class UserManager__Views(object):
    """Flask-User views."""

    def auth0_sign_in_view(self):
        """Redirect to the Auth0 sign-in page."""
        # Auth0 returns the state. It proves that this browser started the sign-in.
        session['auth0_state'] = secrets.token_urlsafe(32)
        session['auth0_next_url'] = self._get_safe_next_url('next', self.USER_AFTER_LOGIN_ENDPOINT)
        return redirect(self._auth0_url('/authorize', dict(
            response_type='code',
            client_id=current_app.config['AUTH0_CLIENT_ID'],
            redirect_uri=url_for('user.auth0_callback', _external=True),
            scope='openid profile email',
            state=session['auth0_state'])))

    def auth0_callback_view(self):
        """Sign in the user that Auth0 authenticated. Creates a User when needed."""
        state = session.pop('auth0_state', None)
        safe_next_url = self.make_safe_url(session.pop('auth0_next_url', '/'))

        user_info = None
        if state and secrets.compare_digest(state.encode(), request.args.get('state', '').encode()):
            if request.args.get('code'):
                user_info = self._get_auth0_user_info(request.args['code'])
        if not user_info:
            flash(_('Signing in was cancelled or has failed. Please try again.'), 'error')
            return redirect(url_for('user.login'))

        # Users are matched by email, so the email must have been verified
        email = user_info.get('email')
        if not email or not user_info.get('email_verified'):
            flash(_('Please verify your email address first, and sign in again.'), 'error')
            return redirect(url_for('user.login'))

        user, user_email = self.db_manager.get_user_and_user_email_by_email(email)
        is_new_user = not user
        if is_new_user:
            user = self.db_manager.add_user()
            user_email = self.db_manager.add_user_email(user=user, email=email, is_primary=True)
            for field_name, claim in (('first_name', 'given_name'), ('last_name', 'family_name')):
                if hasattr(user, field_name):
                    setattr(user, field_name, user_info.get(claim) or '')
            self.customize_new_user(user, None)
        if is_new_user or not user_email.email_confirmed_at:
            user_email.email_confirmed_at = utcnow()
            self.db_manager.save_user_and_user_email(user, user_email)
            self.db_manager.commit()
        if is_new_user:
            signals.user_registered.send(current_app._get_current_object(), user=user, user_invitation=None)

        return self._do_login_user(user, safe_next_url)

    def _auth0_url(self, path, params):
        return 'https://%s%s?%s' % (current_app.config['AUTH0_DOMAIN'], path, urlencode(params))

    def _get_auth0_user_info(self, code):
        """Exchange the authorization code for the user's profile. Returns None on failure."""
        import requests    # Installed with: pip install Flask-User[auth0]

        base_url = 'https://' + current_app.config['AUTH0_DOMAIN']
        try:
            response = requests.post(base_url + '/oauth/token', timeout=10, json=dict(
                grant_type='authorization_code',
                client_id=current_app.config['AUTH0_CLIENT_ID'],
                client_secret=current_app.config['AUTH0_CLIENT_SECRET'],
                code=code,
                redirect_uri=url_for('user.auth0_callback', _external=True)))
            response.raise_for_status()
            headers = {'Authorization': 'Bearer ' + response.json()['access_token']}
            response = requests.get(base_url + '/userinfo', timeout=10, headers=headers)
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, KeyError):
            current_app.logger.exception('Auth0 sign-in failed')
            return None

    @login_required
    def change_password_view(self):
        """ Prompt for old password and new password and change the user's password."""

        # Initialize form
        form = self.ChangePasswordFormClass(request.form)

        # Process valid POST
        if request.method == 'POST':
            if not form.validate():
                flash(_('There was an error changing your password.'), 'error')
                self.prepare_domain_translations()
                return render_template(self.USER_CHANGE_PASSWORD_TEMPLATE, form=form)

            # Hash password
            new_password = form.new_password.data
            password_hash = self.hash_password(new_password)

            # Update user.password
            current_user.password = password_hash
            self.db_manager.save_object(current_user)
            self.db_manager.commit()

            # Session tokens include a part of the password hash, so this change signs out
            # every session of this user. Renew the current session to stay signed in here.
            remember_cookie = current_app.config.get('REMEMBER_COOKIE_NAME', COOKIE_NAME)
            login_user(current_user._get_current_object(), remember=remember_cookie in request.cookies)

            # Send password_changed email
            if self.USER_ENABLE_EMAIL and self.USER_SEND_PASSWORD_CHANGED_EMAIL:
                self.email_manager.send_password_changed_email(current_user)

            # Send changed_password signal
            signals.user_changed_password.send(current_app._get_current_object(), user=current_user)

            # Flash a system message
            flash(_('Your password has been changed successfully.'), 'success')

            # Redirect to 'next' URL
            safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_CHANGE_PASSWORD_ENDPOINT)
            return redirect(safe_next_url)

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_CHANGE_PASSWORD_TEMPLATE, form=form)


    @login_required
    def change_username_view(self):
        """ Prompt for new username and old password and change the user's username."""

        # Initialize form
        form = self.ChangeUsernameFormClass(request.form)

        # Process valid POST
        if request.method == 'POST' and form.validate():

            # Change username
            new_username = form.new_username.data
            current_user.username=new_username
            self.db_manager.save_object(current_user)
            self.db_manager.commit()

            # Send username_changed email
            if self.USER_ENABLE_EMAIL and self.USER_SEND_USERNAME_CHANGED_EMAIL:
                self.email_manager.send_username_changed_email(current_user)

            # Send changed_username signal
            signals.user_changed_username.send(current_app._get_current_object(), user=current_user)

            # Flash a system message
            flash(_("Your username has been changed to '%(username)s'.", username=new_username), 'success')

            # Redirect to 'next' URL
            safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_CHANGE_USERNAME_ENDPOINT)
            return redirect(safe_next_url)

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_CHANGE_USERNAME_TEMPLATE, form=form)


    def confirm_email_view(self, token):
        """ Verify email confirmation token and activate the user account."""
        # Verify token
        data_items = self.verify_confirm_email_token(token)

        # Retrieve user, user_email by ID
        user = None
        user_email = None
        if data_items:
            user, user_email = self.db_manager.get_user_and_user_email_by_id(data_items[0])

        # The token only confirms the email address that it was sent to
        if not user or not user_email or data_items[1:] != [self._email_fingerprint(user_email.email)]:
            flash(_('Invalid confirmation token.'), 'error')
            return redirect(url_for('user.login'))

        # Do not let a used confirmation link sign in again
        if user_email.email_confirmed_at:
            flash(_('Your email has been confirmed.'), 'success')
            return redirect(url_for('user.login'))

        # Set UserEmail.email_confirmed_at
        user_email.email_confirmed_at=utcnow()
        self.db_manager.save_user_and_user_email(user, user_email)
        self.db_manager.commit()

        # Send confirmed_email signal
        signals.user_confirmed_email.send(current_app._get_current_object(), user=user)

        # Flash a system message
        flash(_('Your email has been confirmed.'), 'success')

        # Auto-login after confirm or redirect to login page
        safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_CONFIRM_ENDPOINT)
        if self.USER_AUTO_LOGIN_AFTER_CONFIRM:
            return self._do_login_user(user, safe_next_url)  # auto-login
        else:
            return redirect(url_for('user.login') + '?next=' + quote(safe_next_url))  # redirect to login page


    @login_required
    def edit_user_profile_view(self):
        # Initialize form
        form = self.EditUserProfileFormClass(request.form, obj=current_user)

        # Process valid POST
        if request.method == 'POST' and form.validate():
            # Update fields
            form.populate_obj(current_user)

            # Save object
            self.db_manager.save_object(current_user)
            self.db_manager.commit()

            return redirect(self._endpoint_url(self.USER_AFTER_EDIT_USER_PROFILE_ENDPOINT))

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_EDIT_USER_PROFILE_TEMPLATE, form=form)

    @login_required
    def email_action_view(self, id, action):
        """ Perform action 'action' on UserEmail object 'id'. Requires a POST with a valid CSRF token.
        """

        # An empty form validates the CSRF token
        if not FlaskForm().validate():
            return self.unauthorized_view()

        # Retrieve UserEmail by id
        user_email = self.db_manager.get_user_email_by_id(id=id)

        # Users may only change their own UserEmails
        if not user_email or user_email.user_id != current_user.id:
            return self.unauthorized_view()

        # Delete UserEmail
        if action == 'delete':
            # Primary UserEmail can not be deleted
            if user_email.is_primary:
                return self.unauthorized_view()
            # Delete UserEmail
            self.db_manager.delete_object(user_email)
            self.db_manager.commit()

        # Set UserEmail.is_primary
        elif action == 'make-primary':
            # Only a confirmed email can become the primary email
            if not user_email.email_confirmed_at:
                return self.unauthorized_view()
            # Disable previously primary emails
            user_emails = self.db_manager.find_user_emails(current_user)
            for other_user_email in user_emails:
                if other_user_email.is_primary:
                    other_user_email.is_primary=False
                    self.db_manager.save_object(other_user_email)
            # Enable current primary email
            user_email.is_primary=True
            self.db_manager.save_object(user_email)
            self.db_manager.commit()

        # Send confirm email
        elif action == 'confirm':
            self._send_confirm_email_email(user_email.user, user_email)
            self._flash_confirm_email_sent(user_email.email)
        else:
            return self.unauthorized_view()

        return redirect(url_for('user.manage_emails'))


    def forgot_password_view(self):
        """Prompt for email and send reset password email."""

        # Initialize form
        form = self.ForgotPasswordFormClass(request.form)

        # Process valid POST
        if request.method == 'POST' and form.validate():
            # Get User and UserEmail by email
            email = form.email.data
            user, user_email = self.db_manager.get_user_and_user_email_by_email(email)

            if user and user_email and not self._is_unconfirmed_extra_email(user_email):
                # Send reset_password email
                self.email_manager.send_reset_password_email(user, user_email)

                # Send forgot_password signal
                signals.user_forgot_password.send(current_app._get_current_object(), user=user)

            # Flash a system message
            flash(_(
                "A reset password email has been sent to '%(email)s'. Open that email and follow the instructions to reset your password.",
                email=email), 'success')

            # Redirect to the login page
            return redirect(self._endpoint_url(self.USER_AFTER_FORGOT_PASSWORD_ENDPOINT))

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_FORGOT_PASSWORD_TEMPLATE, form=form)

    @login_required
    def manage_emails_view(self):

        # Retrieve a user's UserEmails
        user_emails = self.db_manager.find_user_emails(user=current_user)
        form = self.AddEmailFormClass()

        # Process valid POST request
        if request.method == "POST":
            self._release_unconfirmed_email(form.email.data)
        if request.method == "POST" and form.validate():
            # Add a new UserEmail
            new_email = form.email.data
            user_email = self.db_manager.add_user_email(user=current_user, email=new_email)
            # Save new UserEmail
            self.db_manager.save_object(user_email)
            self.db_manager.commit()
            return redirect(url_for('user.manage_emails'))

        # Process GET or invalid POST request
        self.prepare_domain_translations()
        return render_template(self.USER_MANAGE_EMAILS_TEMPLATE,
                      user_emails=user_emails,
                      form=form,
                      )

    @login_required
    def invite_user_view(self):
        """ Allows users to send invitations to register an account """

        invite_user_form = self.InviteUserFormClass(request.form)

        if request.method == 'POST' and invite_user_form.validate():
            # Find User and UserEmail by email
            email = invite_user_form.email.data
            user, user_email = self.db_manager.get_user_and_user_email_by_email(email)
            if user:
                flash(_('User with that email has already registered'), 'error')
                return redirect(url_for('user.invite_user'))

            # Add UserInvitation
            user_invitation = self.db_manager.add_user_invitation(
                email=email,
                invited_by_user_id=current_user.id)
            self.db_manager.commit()

            try:
                # Send invite_user email
                self.email_manager.send_invite_user_email(current_user, user_invitation)
            except Exception:
                # delete new UserInvitation object if send fails
                self.db_manager.delete_object(user_invitation)
                self.db_manager.commit()
                raise

            # Send sent_invitation signal
            signals \
                .user_sent_invitation \
                .send(current_app._get_current_object(), user_invitation=user_invitation,
                      form=invite_user_form)

            # Flash a system message
            flash(_('Invitation has been sent.'), 'success')

            # Redirect
            safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_INVITE_ENDPOINT)
            return redirect(safe_next_url)

        self.prepare_domain_translations()
        return render_template(self.USER_INVITE_USER_TEMPLATE, form=invite_user_form)


    def login_view(self):
        """Prepare and process the login form."""

        # Authenticate username/email and login authenticated users.

        safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_LOGIN_ENDPOINT)
        safe_reg_next = self._get_safe_next_url('reg_next', self.USER_AFTER_REGISTER_ENDPOINT)

        # Immediately redirect already logged in users
        if self.call_or_get(current_user.is_authenticated) and self.USER_AUTO_LOGIN_AT_LOGIN:
            return redirect(safe_next_url)

        # Auth0 replaces the login form
        if self.USER_ENABLE_AUTH0:
            self.prepare_domain_translations()
            return render_template(self.USER_LOGIN_AUTH0_TEMPLATE, next_url=safe_next_url)

        # Initialize form
        login_form = self.LoginFormClass(request.form)  # for login.html
        register_form = self.RegisterFormClass()  # for login_or_register.html
        if request.method != 'POST':
            login_form.next.data = register_form.next.data = safe_next_url
            login_form.reg_next.data = register_form.reg_next.data = safe_reg_next

        # Process valid POST
        if request.method == 'POST' and login_form.validate():
            # Retrieve User
            user = None
            user_email = None
            if self.USER_ENABLE_USERNAME:
                # Find user record by username
                user = self.db_manager.find_user_by_username(login_form.username.data)

                # Find user record by email (with form.username)
                if not user and self.USER_ENABLE_EMAIL:
                    user, user_email = self.db_manager.get_user_and_user_email_by_email(login_form.username.data)
            else:
                # Find user by email (with form.email)
                user, user_email = self.db_manager.get_user_and_user_email_by_email(login_form.email.data)

            if user:
                # Log user in
                safe_next_url = self.make_safe_url(login_form.next.data)
                return self._do_login_user(user, safe_next_url, login_form.remember_me.data)

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_LOGIN_TEMPLATE,
                      form=login_form,
                      login_form=login_form,
                      register_form=register_form)

    def logout_view(self):
        """Process the logout link."""
        """ Sign the user out."""

        # Send user_logged_out signal
        signals.user_logged_out.send(current_app._get_current_object(), user=current_user)

        # Use Flask-Login to sign out user
        logout_user()

        # Flash a system message
        flash(_('You have signed out successfully.'), 'success')

        # Redirect to logout_next endpoint or '/'
        safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_LOGOUT_ENDPOINT)
        if self.USER_ENABLE_AUTH0:
            # Sign out of Auth0 too. Otherwise the next sign-in would not ask for a password.
            return redirect(self._auth0_url('/v2/logout', dict(
                client_id=current_app.config['AUTH0_CLIENT_ID'],
                returnTo=request.host_url.rstrip('/') + safe_next_url)))
        return redirect(safe_next_url)

    def register_view(self):
        """ Display registration form and create new User."""

        safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_LOGIN_ENDPOINT)
        safe_reg_next_url = self._get_safe_next_url('reg_next', self.USER_AFTER_REGISTER_ENDPOINT)

        # Initialize form
        login_form = self.LoginFormClass()  # for login_or_register.html
        register_form = self.RegisterFormClass(request.form)  # for register.html

        # invite token used to determine validity of registeree
        invite_token = request.values.get("token")

        # require invite without a token should disallow the user from registering
        if self.USER_REQUIRE_INVITATION and not invite_token:
            flash(_('Registration is invite only'), 'error')
            return redirect(url_for('user.login'))

        user_invitation = None
        if invite_token and self.db_manager.UserInvitationClass:
            data_items = self.verify_invite_token(invite_token)
            if data_items:
                user_invitation_id = data_items[0]
                user_invitation = self.db_manager.get_user_invitation_by_id(user_invitation_id)

            if not user_invitation:
                flash(_('Invalid invitation token'), 'error')
                return redirect(url_for('user.login'))

            register_form.invite_token.data = invite_token

        if request.method != 'POST':
            login_form.next.data = register_form.next.data = safe_next_url
            login_form.reg_next.data = register_form.reg_next.data = safe_reg_next_url
            if user_invitation:
                register_form.email.data = user_invitation.email

        # Process POST
        is_valid = False
        if request.method == 'POST':
            if 'email' in register_form:
                self._release_unconfirmed_email(register_form.email.data)
            is_valid = register_form.validate()

            # Do not tell visitors that an email address is registered. Tell its owner instead.
            if not is_valid and self._hide_email_in_use(register_form, user_invitation) and not register_form.errors:
                email = register_form.email.data
                user, user_email = self.db_manager.get_user_and_user_email_by_email(email)
                self.hash_password(register_form.password.data)    # Take as long as a new registration
                self.email_manager.send_already_registered_email(user, user_email)
                self._flash_confirm_email_sent(email)
                return redirect(self.make_safe_url(register_form.reg_next.data))

        if is_valid:
            user = self.db_manager.add_user()
            register_form.populate_obj(user)
            user_email = self.db_manager.add_user_email(user=user, is_primary=True)
            register_form.populate_obj(user_email)

            # Store password hash instead of password
            user.password = self.hash_password(user.password)
            self.customize_new_user(user, register_form)

            # Email confirmation depends on the USER_ENABLE_CONFIRM_EMAIL setting
            request_email_confirmation = self.USER_ENABLE_CONFIRM_EMAIL
            # Users that register through an invitation, can skip this process
            # but only when they register with an email that matches their invitation.
            if user_invitation:
                if user_invitation.email.lower() == register_form.email.data.lower():
                    user_email.email_confirmed_at=utcnow()
                    request_email_confirmation = False

            self.db_manager.save_user_and_user_email(user, user_email)
            self.db_manager.commit()

            # Send 'registered' email and delete new User object if send fails
            if self.USER_SEND_REGISTERED_EMAIL:
                try:
                    # Send 'confirm email' or 'registered' email
                    self._send_registered_email(user, user_email, request_email_confirmation)
                except Exception:
                    # delete new User object if send  fails
                    if user_email is not user:
                        self.db_manager.delete_object(user_email)
                    self.db_manager.delete_object(user)
                    self.db_manager.commit()
                    raise

            # Send user_registered signal
            signals.user_registered.send(current_app._get_current_object(),
                                         user=user,
                                         user_invitation=user_invitation)

            # An invitation can only be used once
            if user_invitation:
                self.invitation_accepted(user_invitation)

            # Redirect if USER_ENABLE_CONFIRM_EMAIL is set
            if self.USER_ENABLE_CONFIRM_EMAIL and request_email_confirmation:
                safe_reg_next_url = self.make_safe_url(register_form.reg_next.data)
                return redirect(safe_reg_next_url)

            # Auto-login after register or redirect to login page
            if 'reg_next' in request.args:
                safe_reg_next_url = self.make_safe_url(register_form.reg_next.data)
            else:
                safe_reg_next_url = self._endpoint_url(self.USER_AFTER_CONFIRM_ENDPOINT)
            if self.USER_AUTO_LOGIN_AFTER_REGISTER:
                return self._do_login_user(user, safe_reg_next_url)  # auto-login
            else:
                return redirect(url_for('user.login') + '?next=' + quote(safe_reg_next_url))  # redirect to login page

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_REGISTER_TEMPLATE,
                      form=register_form,
                      login_form=login_form,
                      register_form=register_form)


    def resend_email_confirmation_view(self):
        """Prompt for email and re-send email conformation email."""

        # Initialize form
        form = self.ResendEmailConfirmationFormClass(request.form)

        # Process valid POST
        if request.method == 'POST' and form.validate():

            # Find user by email
            email = form.email.data
            user, user_email = self.db_manager.get_user_and_user_email_by_email(email)

            # Send confirm_email email
            if user:
                self._send_confirm_email_email(user, user_email)

            # Always show the same message, to not reveal which emails are registered
            self._flash_confirm_email_sent(email)

            # Redirect to the login page
            return redirect(self._endpoint_url(self.USER_AFTER_RESEND_EMAIL_CONFIRMATION_ENDPOINT))

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_RESEND_CONFIRM_EMAIL_TEMPLATE, form=form)


    def reset_password_view(self, token):
        """ Verify the password reset token, Prompt for new password, and set the user's password."""
        # Verify token

        if self.call_or_get(current_user.is_authenticated):
            logout_user()

        data_items = self.verify_reset_password_token(token)

        user = None
        if data_items:
            # Get User by user ID
            user_id = data_items[0]
            user = self.db_manager.get_user_by_id(user_id)
            if not user or len(data_items) < 3 or (user.password or '')[-8:] != data_items[1]:
                user = None

        if not user:
            flash(_('Your reset password token is invalid.'), 'error')
            return redirect(self._endpoint_url('user.login'))


        # Initialize form
        form = self.ResetPasswordFormClass(request.form)

        # Process valid POST
        if request.method == 'POST' and form.validate():
            # Change password
            password_hash = self.hash_password(form.new_password.data)
            user.password=password_hash
            self.db_manager.save_object(user)

            # The token was received by email, so mark that email as confirmed. This must wait
            # until the password has been replaced: whoever registered this email address
            # before its owner did must not end up with a confirmed account.
            email_owner = user_email = None
            if data_items[2]:
                email_owner, user_email = self.db_manager.get_user_and_user_email_by_id(data_items[2])
            if email_owner and email_owner.id == user.id and not user_email.email_confirmed_at:
                user_email.email_confirmed_at = utcnow()
                self.db_manager.save_object(user_email)
            self.db_manager.commit()

            # Send 'password_changed' email
            if self.USER_ENABLE_EMAIL and self.USER_SEND_PASSWORD_CHANGED_EMAIL:
                self.email_manager.send_password_changed_email(user)

            # Send reset_password signal
            signals.user_reset_password.send(current_app._get_current_object(), user=user)

            # Flash a system message
            flash(_("Your password has been reset successfully."), 'success')

            # Auto-login after reset password or redirect to login page
            safe_next_url = self._get_safe_next_url('next', self.USER_AFTER_RESET_PASSWORD_ENDPOINT)
            if self.USER_AUTO_LOGIN_AFTER_RESET_PASSWORD:
                return self._do_login_user(user, safe_next_url)  # auto-login
            else:
                return redirect(url_for('user.login') + '?next=' + quote(safe_next_url))  # redirect to login page

        # Render form
        self.prepare_domain_translations()
        return render_template(self.USER_RESET_PASSWORD_TEMPLATE, form=form)

    def unauthenticated_view(self):
        """ Prepare a Flash message and redirect to USER_UNAUTHENTICATED_ENDPOINT"""
        # Prepare Flash message
        url = request.url
        flash(_("You must be signed in to access '%(url)s'.", url=url), 'error')

        # Redirect to USER_UNAUTHENTICATED_ENDPOINT
        safe_next_url = self.make_safe_url(url)
        return redirect(self._endpoint_url(self.USER_UNAUTHENTICATED_ENDPOINT)+'?next='+quote(safe_next_url))


    def unauthorized_view(self):
        """ Prepare a Flash message and redirect to USER_UNAUTHORIZED_ENDPOINT"""
        # Prepare Flash message
        # Note: request.path is decoded and may contain HTML
        url = quote(request.script_root + request.path)
        flash(_("You do not have permission to access '%(url)s'.", url=url), 'error')

        # Redirect to USER_UNAUTHORIZED_ENDPOINT
        return redirect(self._endpoint_url(self.USER_UNAUTHORIZED_ENDPOINT))

    # def unconfirmed_email_view(self):
    #     """ Prepare a Flash message and redirect to USER_UNCONFIRMED_ENDPOINT"""
    #     # Prepare Flash message
    #     url = request.script_root + request.path
    #     flash(_("You must confirm your email to access '%(url)s'.", url=url), 'error')
    #
    #     # Redirect to USER_UNCONFIRMED_EMAIL_ENDPOINT
    #     return redirect(self._endpoint_url(self.USER_UNCONFIRMED_EMAIL_ENDPOINT))


    def _hide_email_in_use(self, register_form, user_invitation):
        """Remove the 'email is in use' error from the form, unless it may be shown.

        Returns True if the email address is in use and the error has been removed.
        """
        if not (self.USER_ENABLE_EMAIL and self.USER_ENABLE_CONFIRM_EMAIL and self.USER_SEND_REGISTERED_EMAIL) \
                or self.USER_SHOW_EMAIL_DOES_NOT_EXIST or 'email' not in register_form:
            return False
        email_field = register_form.email
        # Invited users received the invitation at this address, so it is theirs
        if user_invitation and user_invitation.email.lower() == (email_field.data or '').lower():
            return False
        errors = [str(error) for error in email_field.errors]
        if str(EMAIL_IN_USE_MESSAGE) not in errors:
            return False
        email_field.errors = [error for error in errors if error != str(EMAIL_IN_USE_MESSAGE)]
        return True

    def _is_unconfirmed_extra_email(self, user_email):
        # With multiple emails per user, anyone can add an address that is not theirs. It must not
        # give access to their account until it has been confirmed.
        return bool(self.db_manager.UserEmailClass) \
            and not user_email.is_primary and not user_email.email_confirmed_at

    def _release_unconfirmed_email(self, email):
        """Let the owner use an email address that another user added, but never confirmed."""
        if email and self.db_manager.UserEmailClass:
            user, user_email = self.db_manager.get_user_and_user_email_by_email(email)
            if user_email and self._is_unconfirmed_extra_email(user_email):
                self.db_manager.delete_object(user_email)
                self.db_manager.commit()

    def _send_registered_email(self, user, user_email, request_email_confirmation):
        if self.USER_ENABLE_EMAIL and self.USER_SEND_REGISTERED_EMAIL:

            # Send 'registered' email, with or without a confirmation request
            self.email_manager.send_registered_email(user, user_email, request_email_confirmation)

            # Flash a system message
            if request_email_confirmation:
                email = user_email.email if user_email else user.email
                flash(_('A confirmation email has been sent to %(email)s with instructions to complete your registration.', email=email), 'success')
            else:
                flash(_('You have registered successfully.'), 'success')


    def _send_confirm_email_email(self, user, user_email):

        # Send 'confirm_email' or 'registered' email
        if self.USER_ENABLE_EMAIL and self.USER_ENABLE_CONFIRM_EMAIL:
            # Send email
            self.email_manager.send_confirm_email_email(user, user_email)


    def _flash_confirm_email_sent(self, email):
        flash(_('A confirmation email has been sent to %(email)s with instructions to complete your registration.', email=email), 'success')


    def _do_login_user(self, user, safe_next_url, remember_me=False):
        # User must have been authenticated
        if not user: return self.unauthenticated_view()

        # Check if user account has been disabled
        if not user.active:
            flash(_('Your account has not been enabled.'), 'error')
            return redirect(url_for('user.login'))

        # Check if user has a confirmed email address
        if self.USER_ENABLE_EMAIL \
                and self.USER_ENABLE_CONFIRM_EMAIL \
                and not current_app.user_manager.USER_ALLOW_LOGIN_WITHOUT_CONFIRMED_EMAIL \
                and not self.user_is_confirmed(user):
            url = url_for('user.resend_email_confirmation')
            flash(Markup(_('Your email address has not yet been confirmed. Check your email Inbox and Spam folders for the confirmation email or <a href="%(url)s">Re-send confirmation email</a>.', url=url)), 'error')
            return redirect(url_for('user.login'))

        # Use Flask-Login to sign in user
        login_user(user, remember=remember_me)

        # Send user_logged_in signal
        signals.user_logged_in.send(current_app._get_current_object(), user=user)

        # Flash a system message
        flash(_('You have signed in successfully.'), 'success')

        # Redirect to 'next' URL
        return redirect(safe_next_url)


    # Returns safe URL from query param ``param_name`` if query param exists.
    # Returns url_for(default_endpoint) otherwise.
    def _get_safe_next_url(self, param_name, default_endpoint):

        # Returns safe URL from query param ``param_name`` if query param exists.
        if param_name in request.args:
            safe_next_url = current_app.user_manager.make_safe_url(request.args[param_name])

        # Returns url_for(default_endpoint) otherwise.
        else:
            safe_next_url = self._endpoint_url(default_endpoint)

        return safe_next_url


    def _endpoint_url(self, endpoint):
        return url_for(endpoint) if endpoint else '/'
