
class DZSessionHandler:
    def __init__(self,session) -> None:
        self._session= session
        if "history" not in self._session.keys():
            print("initialized history")
            self._session["history"] = []
        if "mode" not in self._session.keys():
            self._session["mode"] = "search"
        if "topic" not in self._session.keys():
            self._session["topic"] = "global"

    # def start_session(self, session):
    #     self._session = session
    #     if "history" not in self._session.keys():
    #         print("initialized history")
    #         self._session["history"] = []
    #     if "mode" not in self._session.keys():
    #         self._session["mode"] = "search"
    #     if "topic" not in self._session.keys():
    #         self._session["topic"] = "global"


    def get_session(self, key):
        # Getter method
        return self._session[key]

    def set_session(self, key, value):
        # Setter method
        self._session[key] = value






