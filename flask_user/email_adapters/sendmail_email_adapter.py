"""This module implements the EmailAdapter interface for sendmail.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

import subprocess
from email.message import EmailMessage
from email.utils import formataddr

from flask_user import current_app, EmailError
from flask_user.email_adapters import EmailAdapterInterface


class SendmailEmailAdapter(EmailAdapterInterface):
    """ Implements the EmailAdapter interface to send emails with the ``sendmail`` program of this server.

    Set ``MAIL_MAILER`` if the program is not at ``/usr/sbin/sendmail``.
    """
    def __init__(self, app, sender_email=None, sender_name=None):
        """Args:
            app(Flask): The Flask application instance.
        """
        super(SendmailEmailAdapter, self).__init__(app)
        self.sendmail_path = app.config.get('MAIL_MAILER', '/usr/sbin/sendmail')

    def send_email_message(self, recipient, subject, html_message, text_message, sender_email, sender_name):
        """ Send email message via sendmail.

        Args:
            recipient: Email address or tuple of (Name, Email-address).
            subject: Subject line.
            html_message: The message body in HTML.
            text_message: The message body in plain text.
        """
        if current_app.testing:
            return

        # Prepare email message
        message = EmailMessage()
        message['Subject'] = subject
        message['From'] = formataddr((sender_name, sender_email))
        message['To'] = recipient if isinstance(recipient, str) else formataddr(recipient)
        message.set_content(text_message)
        message.add_alternative(html_message, subtype='html')

        # Send email message. '-t' reads the recipients from the message, '-i' ignores lines with a single dot.
        try:
            subprocess.run([self.sendmail_path, '-t', '-i'], input=bytes(message), check=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            raise EmailError('Sendmail error: Check your MAIL_MAILER setting. %s' % e) from e
