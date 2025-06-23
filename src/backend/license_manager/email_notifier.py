import smtplib
from email.message import EmailMessage


# ------------------------ Email Notifier ------------------------
class EmailNotifier:
    def __init__(self, sender_email, sender_password, receivers):
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.receivers = receivers

    def send(self, subject, html_body, attachment_stream, attachment_name):
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.sender_email
        msg["To"] = ", ".join(self.receivers)
        msg.set_content(html_body, subtype='html')
        msg.add_alternative(html_body, subtype='html')

        if attachment_stream:
            msg.add_attachment(
                attachment_stream.read(),
                maintype='application',
                subtype='vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                filename=attachment_name
            )

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(self.sender_email, self.sender_password)
            smtp.send_message(msg)