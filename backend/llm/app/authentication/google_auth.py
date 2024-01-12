from authlib.integrations.flask_client import OAuth

class GoogleAuth:
    @classmethod
    def authorization(cls, app):
        oauth = OAuth(app)
        google = oauth.register(
            name="google",
            client_id="275582697300-rfe0bkchfequtf9o81feih70embklcvs.apps.googleusercontent.com",
            client_secret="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",
            access_token_url="https://accounts.google.com/o/oauth2/token",
            access_token_params=None,
            authorize_url="https://accounts.google.com/o/oauth2/auth",
            authorize_params=None,
            redirect_uri="http://localhost:3000/authorize",
            api_base_url="https://www.googleapis.com/oauth2/v1/",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
            client_kwargs={"scope": "openid email profile"},
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
        )
        return oauth
