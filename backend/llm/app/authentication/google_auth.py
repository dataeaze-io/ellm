# from authlib.integrations.flask_client import OAuth
from authlib.integrations.flask_client import OAuth as AuthlibOAuth
from flask_oauthlib.client import OAuth as azure
class GoogleAuth:
    @classmethod
    def authorization(cls, app):
        google_oauth = AuthlibOAuth(app)

        google = google_oauth.register(
            name="google",
            client_id='25883412839-gl8cc1vbisglk2g11mvgrk9kdbahghik.apps.googleusercontent.com',
            client_secret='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',
            access_token_url="https://accounts.google.com/o/oauth2/token",
            access_token_params=None,
            authorize_url="https://accounts.google.com/o/oauth2/auth",
            authorize_params=None,
            redirect_uri="http://127.0.0.1:5000/authorize",
            api_base_url="https://www.googleapis.com/oauth2/v1/",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
            client_kwargs={"scope": "openid email profile"},
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
        )
        return google_oauth

class MicrosoftAuth:

    @classmethod
    def authorization(cls, app):
        azure_oauth=azure(app)

        Azure = azure_oauth.remote_app(
            'microsoft',
            consumer_key='a3152aef-1a5c-468b-8173-4eaed394dcc3',
            consumer_secret='IFf8Q~He_C5DlLWK_Jw~kynHRpO-jCjb~9Wowb6T',
            request_token_params={'scope': 'User.Read User.ReadBasic.All'},
            base_url='https://graph.microsoft.com/v1.0/',
            request_token_url=None,
            access_token_method='POST',
            access_token_url='https://login.microsoftonline.com/common/oauth2/v2.0/token',
            authorize_url='https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
        )

        return Azure

    

