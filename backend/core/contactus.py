import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from flask import jsonify, request

from backend.core.application import DZApplication
from backend.core.mixin_expose_api import ExposeAPIMixin


class ContactUs(ExposeAPIMixin):
    """
    Represents a contact form submission handler.

    Args:
        app (DZApplication): The application instance.

    Attributes:
        app (DZApplication): The application instance.
        cfg (Config): The configuration object.

    Methods:
        send_email: Sends an email with the provided body.
        submit_contactus_form: Submits the contact form and sends an email.

    """

    def __init__(self: "ContactUs", app: DZApplication):
        self.app = app
        self.cfg = self.app.cfg
        self.add_endpoint(rule="/submit-form",
                          methods=["POST"],
                          view_func=self.submit_contactus_form,
                          app=self.app.app,
                          cfg=self.cfg,
                          license_manage=self.app.chat_bot.license_manage,
                          auth_handler=self.app.authorize_google)

    def send_email(self: "ContactUs", body: str):
        """
        Sends an email with the provided body.

        Args:
            body (str): The body of the email.

        Raises:
            smtplib.SMTPException: If there is an SMTP error.
            Exception: If any other error occurs.

        """

        cfg = self.cfg["CONTACTUS"]
        msg = MIMEMultipart()
        msg["From"] = cfg["EMAIL_USER"]
        msg["To"] = cfg["EMAIL_SEND"]
        msg["Subject"] = cfg["EMAIL_SUBJECT"]
        msg.attach(MIMEText(str(body), "plain"))
        text = msg.as_string()

        try:        
            server = smtplib.SMTP(cfg["EMAIL_SMTP_SERVER"], cfg["EMAIL_SMTP_PORT"])
            server.starttls()
            server.login(cfg["EMAIL_USER"], cfg["EMAIL_PASSWORD"])
            server.sendmail(cfg["EMAIL_USER"], cfg["EMAIL_SEND"], text)
        except smtplib.SMTPException as e:
            print("Failed to send email due to SMTP error:", e, flush=True)
            raise e
        except Exception as e:
            print("An error occurred:", e, flush=True)
            raise e
        finally:
            server.quit()

    def submit_contactus_form(self: "ContactUs", **kwargs):
        """
        Submits the contact form and sends an email.

        Returns:
            Response: A JSON response indicating the status of the form submission.

        """

        form_data = request.json
        print("Received Form Data:", form_data)

        try:        
            self.send_email(form_data)
            return jsonify({'message': 'Form submitted successfully! Thanks! We will get back ASAP !!'},
                            status=200)
        except Exception as e:
            print("An error occurred:", e, flush=True)
            return jsonify({'message': 'Error sending email.'}, status=500)
