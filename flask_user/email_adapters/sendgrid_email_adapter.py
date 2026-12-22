"""This module implements the EmailAdapter interface for SendGrid.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

# Non-system imports are moved into the methods to make them an optional requirement

from flask_user import current_app, ConfigError
from flask_user.email_adapters import EmailAdapterInterface

SENDGRID_IMPORT_ERROR_MESSAGE = 'The sendgrid package is missing. Install sendgrid with "pip install sendgrid".'

class SendgridEmailAdapter(EmailAdapterInterface):
    """ Implements the EmailAdapter interface to send emails with SendGrid Web API v3 using sendgrid-python."""
    def __init__(self, app):
        """Check config settings and setup SendGrid Web API v3.

        Args:
            app(Flask): The Flask application instance.
        """

        super(SendgridEmailAdapter, self).__init__(app)

        sendgrid_api_key = app.config.get('SENDGRID_API_KEY')
        if not sendgrid_api_key:
            raise ConfigError(
                "The SENDGRID_API_KEY setting is missing. Set SENDGRID_API_KEY in your app config.")

        # Setup sendgrid-python
        try:
            from sendgrid import SendGridAPIClient
            self.sg = SendGridAPIClient(sendgrid_api_key)
        except ImportError:
            raise ConfigError(SENDGRID_IMPORT_ERROR_MESSAGE)


    def send_email_message(self, recipient, subject, html_message, text_message, sender_email, sender_name):
        """ Send email message via sendgrid-python.

        Args:
            recipient: Email address or tuple of (Name, Email-address).
            subject: Subject line.
            html_message: The message body in HTML.
            text_message: The message body in plain text.
        """

        if not current_app.testing:  # pragma: no cover
            try:
                from sendgrid.helpers.mail import Email, Mail
            except ImportError:
                raise ConfigError(SENDGRID_IMPORT_ERROR_MESSAGE)

            # Send mail via the Sendgrid API. Raises an exception on failure.
            self.sg.send(Mail(
                from_email=Email(sender_email, sender_name),
                to_emails=recipient,
                subject=subject,
                plain_text_content=text_message,
                html_content=html_message))

