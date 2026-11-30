"""EagleStart - main file for the Kivy app.

Start the Django backend first (see README), then run:
    python main.py
If the backend is somewhere else, set EAGLESTART_API (default is http://127.0.0.1:8000/api).
"""
import os
import sys

os.environ.setdefault("KIVY_LOG_MODE", "PYTHON")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kivy.config import Config  # noqa: E402

Config.set("graphics", "width", "402")
Config.set("graphics", "height", "860")
Config.set("input", "mouse", "mouse,multitouch_on_demand")

from kivy.animation import Animation  # noqa: E402
from kivy.app import App  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.graphics import Color, Rectangle  # noqa: E402
from kivy.metrics import dp  # noqa: E402
from kivy.storage.jsonstore import JsonStore  # noqa: E402
from kivy.uix.floatlayout import FloatLayout  # noqa: E402
from kivy.uix.screenmanager import NoTransition, ScreenManager, SlideTransition  # noqa: E402

import ui  # noqa: E402
from api import Api, ApiError  # noqa: E402

ui.register_fonts()

from screens import admin, auth, mentor, shared, student  # noqa: E402
from screens.base import DoneScreen  # noqa: E402

SCREENS = [
    auth.SignInScreen, auth.SignUpScreen, auth.ResetScreen, auth.TermsScreen, DoneScreen,
    shared.LibraryScreen, shared.LibSearchScreen, shared.SavedScreen, shared.ArticleScreen,
    shared.ProfileScreen, shared.PasswordScreen, shared.HelpScreen, shared.QuestionScreen,
    student.StudentHomeScreen, student.TasksScreen, student.TaskSearchScreen, student.TaskDetailScreen,
    student.TaskEditScreen, student.InboxScreen, student.AskScreen,
    mentor.MentorHomeScreen, mentor.StudentsScreen, mentor.StudentSearchScreen, mentor.StudentDetailScreen,
    mentor.MessageScreen, mentor.MentorQuestionsScreen,
    admin.AdminHomeScreen, admin.ManageScreen, admin.PeopleScreen, admin.PeopleSearchScreen,
    admin.PersonScreen, admin.DeactivateScreen, admin.AdminTasksScreen, admin.AdminTaskEditScreen,
    admin.AdminResourcesScreen, admin.NewGuideScreen, admin.AssignScreen, admin.ChooseMentorScreen,
]

HOME = {"student": "s_home", "mentor": "m_home", "admin": "a_home"}


class EagleStartApp(App):
    title = "EagleStart"

    def build(self):
        Window.clearcolor = ui.WHITE
        self.icon = ui.asset("eagle.png")
        self.api = Api()
        self.user = None
        self.history = []
        self.store = JsonStore(os.path.join(self.user_data_dir, "session.json"))
        self.sm = ScreenManager(transition=SlideTransition(duration=.18))
        for cls in SCREENS:
            self.sm.add_widget(cls(name=cls.screen_name))
        root = FloatLayout()
        with root.canvas.before:
            Color(*ui.WHITE)
            bg = Rectangle()
        root.bind(pos=lambda *_: setattr(bg, "pos", root.pos), size=lambda *_: setattr(bg, "size", root.size))
        root.add_widget(self.sm)
        self.toast_label = ui.Box(size_hint=(None, None), bg=(0, 0, 0, .85), radius=dp(12),
                                  padding=[dp(14), dp(10)], opacity=0)
        self.toast_text = ui.text("", 12.5, "SemiBold", color=ui.WHITE, halign="center")
        self.toast_label.add_widget(self.toast_text)
        root.add_widget(self.toast_label)
        Clock.schedule_once(lambda *_: self.restore_session(), 0)
        return root

    # ===== session =====
    def restore_session(self):
        if self.user:  # already signed in
            return
        if self.store.exists("session"):
            self.api.token = self.store.get("session")["token"]
            try:
                self.user = self.api.get("me")
                self._show(HOME[self.user["role"]], {}, NoTransition())
                return
            except ApiError:
                self.api.token = None
                self.store.delete("session")
        self._show("signin", {}, NoTransition())

    def signed_in(self, data, remember):
        self.api.token = data["token"]
        self.user = data["user"]
        if remember:
            self.store.put("session", token=data["token"])
        elif self.store.exists("session"):
            self.store.delete("session")
        self.switch_tab(HOME[self.user["role"]])

    def sign_out(self, call_api=True):
        if call_api and self.api.token:
            try:
                self.api.post("auth/logout")
            except ApiError:
                pass
        self.api.token = None
        self.user = None
        if self.store.exists("session"):
            self.store.delete("session")
        self.switch_tab("signin")

    # ===== navigation =====
    def _show(self, name, params, transition):
        screen = self.sm.get_screen(name)
        screen.params = dict(params)
        self.sm.transition = transition
        if self.sm.current == name:
            screen.refresh()
        else:
            self.sm.current = name

    def go(self, name, /, **params):
        """Open a screen on top of the current one (details, forms, search)."""
        current = self.sm.current_screen
        self.history.append((current.name, dict(current.params)))
        self._show(name, params, SlideTransition(direction="left", duration=.18))

    def back(self):
        if self.history:
            name, params = self.history.pop()
            self._show(name, params, SlideTransition(direction="right", duration=.18))
        elif self.user:
            self.switch_tab(HOME[self.user["role"]])
        else:
            self.switch_tab("signin")

    def go_back_to(self, name, /, **params):
        """Go back to `name` if we came through it, otherwise just open it."""
        for i in range(len(self.history) - 1, -1, -1):
            if self.history[i][0] == name:
                merged = {**self.history[i][1], **params}
                del self.history[i:]
                self._show(name, merged, SlideTransition(direction="right", duration=.18))
                return
        self.history.clear()
        self._show(name, params, SlideTransition(direction="right", duration=.18))

    def switch_tab(self, name, /, **params):
        self.history.clear()
        self._show(name, params, NoTransition())

    # ===== feedback =====
    def toast(self, message):
        self.toast_text.text = message
        width = min(Window.width - dp(40), dp(340))
        self.toast_label.width = width
        self.toast_text.width = width - dp(28)
        self.toast_text.texture_update()
        self.toast_label.height = self.toast_text.texture_size[1] + dp(20)
        self.toast_label.pos = ((Window.width - width) / 2, dp(86))
        Animation.cancel_all(self.toast_label)
        self.toast_label.opacity = 0
        (Animation(opacity=1, d=.15) + Animation(d=2.4) + Animation(opacity=0, d=.3)).start(self.toast_label)


if __name__ == "__main__":
    EagleStartApp().run()
