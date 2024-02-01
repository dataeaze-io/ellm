
class ConversationHandler:
    # session = {}
    def __int__(self, session):
        print("this is session", session , flush=True)
        self.session = session



    @classmethod
    def process_user_details(cls, user_info, token , session):
        # ConversationHandler.session['profile'] = user_info
        # ConversationHandler.session['token'] = token
        session['profile'] = user_info
        session['token'] = token
        print("******************** this is user info", user_info , flush=True)
        print("********************  this is session profile",session['profile'] , flush= True )
