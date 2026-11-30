"""Sign in, sign up, reset password and terms screens (same for all 3 roles)."""
from kivy.metrics import dp

from api import ApiError
from screens.base import AppScreen, app
from ui import (
    Field, Tap, column, eagle, error_text, gap, hfill, icon, link, primary_button, row, segmented,
    text, text_link,
)

ROLES = [("student", "Student"), ("mentor", "Mentor"), ("admin", "Admin")]


def logo_row():
    return row(eagle(74.5, 44), text("EagleStart", 22, "Bold", fit=True, pos_hint={"center_y": .5}), hfill(),
               spacing=12, height=44)


class SignInScreen(AppScreen):
    screen_name = "signin"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.role = "student"
        self.remember = True
        self.error = ""

    def build(self, p):
        self.body.padding = [dp(24), dp(30), dp(24), dp(16)]
        self.body.spacing = dp(14)
        self.add(logo_row(), gap(36), text("Sign in", 24, "Bold"))
        role_field = column(text("Sign in as", 12.5, "SemiBold"), gap(7),
                            segmented(ROLES, self.role, self.pick_role))
        email = getattr(self, "email", None)
        self.email = Field("University email", email.text if email else p.get("email", ""),
                           hint="katel.manish@usm.edu")
        self.password = Field("Password", hint="••••••••••••", password=True)
        self.password.input.bind(on_text_validate=lambda *_: self.submit())
        remember = Tap(size_hint=(None, None), size=(dp(110), dp(20)), spacing=dp(6))
        remember.add_widget(icon("checkbox.png" if self.remember else "box_empty.png", 16,
                                 pos_hint={"center_y": .5}))
        remember.add_widget(text("Remember me", 12.5, pos_hint={"center_y": .5}))
        remember.bind(on_release=lambda *_: self.toggle_remember())
        forgot = text_link("Forgot password?", lambda: app().go("reset", email=self.email.text), 12.5, "Bold")
        self.add(role_field, self.email, self.password, row(remember, hfill(), forgot, height=20))
        if self.error:
            self.add(error_text(self.error))
        self.add(primary_button("Sign in", self.submit))
        if self.role == "admin":
            self.add(text("Need access? Ask your university’s EagleStart lead.", 12.5, halign="center"))
        else:
            self.add(link("Create account", lambda: app().go("signup")))

    def pick_role(self, role):
        self.role = role
        self.refresh(scroll_top=False)

    def toggle_remember(self):
        self.remember = not self.remember
        self.refresh(scroll_top=False)

    def submit(self):
        self.error = ""
        try:
            data = app().api.post("auth/login", {"email": self.email.text, "password": self.password.input.text,
                                                 "role": self.role})
        except ApiError as e:
            self.error = e.message
            self.refresh(scroll_top=False)
            return
        self.password.text = ""
        app().signed_in(data, remember=self.remember)


class SignUpScreen(AppScreen):
    screen_name = "signup"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.role = "student"
        self.agree = False
        self.error = ""
        self.values = {}

    def build(self, p):
        self.body.padding = [dp(24), dp(30), dp(24), dp(16)]
        self.body.spacing = dp(14)
        v = self.values
        self.name_f = Field("Full name", v.get("full_name", ""), hint="Full name")
        self.email_f = Field("University email", v.get("email", ""), hint="katel.manish@usm.edu")
        self.pw_f = Field("Password", v.get("password", ""), hint="••••••••••••", password=True)
        role_field = column(text("Role", 12.5, "SemiBold"), gap(7),
                            segmented(ROLES[:2], self.role, self.pick_role))
        terms = Tap(size_hint_y=None, height=dp(22), spacing=dp(8))
        terms.add_widget(icon("checkbox.png" if self.agree else "box_empty.png", 16, pos_hint={"center_y": .5}))
        terms.add_widget(text("I agree to [b][ref=terms]Terms & Privacy[/ref][/b]", 12.5, markup=True,
                              pos_hint={"center_y": .5},
                              on_ref_press=lambda *_: (self.keep(), app().go("terms"))))
        terms.bind(on_release=lambda *_: self.toggle_agree())
        self.add(logo_row(), gap(30), self.name_f, self.email_f, self.pw_f, role_field, terms)
        if self.error:
            self.add(error_text(self.error))
        self.add(primary_button("Create account", self.submit))
        self.add(row(hfill(), text("Have an account?", 13, fit=True),
                     text_link("Sign in", lambda: app().switch_tab("signin"), 13, "Bold"), hfill(),
                     spacing=6, height=24))

    def keep(self):
        self.values = {"full_name": self.name_f.text, "email": self.email_f.text, "password": self.pw_f.input.text}

    def pick_role(self, role):
        self.keep()
        self.role = role
        self.refresh(scroll_top=False)

    def toggle_agree(self):
        self.keep()
        self.agree = not self.agree
        self.error = ""
        self.refresh(scroll_top=False)

    def submit(self):
        self.keep()
        if not self.agree:
            self.error = "Agree to Terms & Privacy to create your account."
            self.refresh(scroll_top=False)
            return
        try:
            data = app().api.post("auth/signup", {**self.values, "role": self.role, "agree_terms": True})
        except ApiError as e:
            self.error = e.message
            self.refresh(scroll_top=False)
            return
        self.values, self.error, self.agree = {}, "", False
        app().signed_in(data, remember=True)


class ResetScreen(AppScreen):
    screen_name = "reset"

    def build(self, p):
        self.sub_header("Reset password")
        self.email = Field("University email", p.get("email", ""), hint="katel.manish@usm.edu")
        self.add(gap(8), text("Forgot your password?", 18, "Bold"),
                 text("Enter your university email and we’ll send you a link to reset your password.", 13),
                 self.email, primary_button("Send reset link", self.submit),
                 link("Back to sign in", app().back))

    def submit(self):
        try:
            data = app().api.post("auth/password-reset", {"email": self.email.text})
        except ApiError as e:
            app().toast(e.message)
            return
        app().go("done", title="Reset password", heading="Check your email", message=data["detail"],
                 button="Back to sign in", target="signin")


class TermsScreen(AppScreen):
    screen_name = "terms"

    def build(self, p):
        self.sub_header("Terms & Privacy")
        self.add(text("Terms of use", 15, "Bold"),
                 text("EagleStart helps you prepare for campus life. Use it to track your arrival tasks, "
                      "read campus guides and ask your mentor questions. Keep your account details to "
                      "yourself and be respectful in every message.", 13),
                 text("Your privacy", 15, "Bold"),
                 text("Your mentor and university staff can see your task progress and the questions you "
                      "ask, so they can help you get ready. We never share your information outside your "
                      "university.", 13),
                 primary_button("Done", app().back))
