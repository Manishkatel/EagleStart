"""Screens all roles share: Resource Center, guides, profile, password, help and the question thread."""
from kivy.clock import Clock
from kivy.metrics import dp

from api import ApiError
from screens.base import AppScreen, app
from ui import (
    BLACK, CLEAR, WHITE, YELLOW, Box, Field, Tap, avatar, badge, card, chips, column, divider, eagle,
    error_text, fmt_short, gap, hfill, icon, link, primary_button, row, search_box, section_header, text,
)

TOPICS = [("all", "All"), ("housing", "Housing"), ("transport", "Transport"), ("academics", "Academics")]
RES_ICONS = {"check": "res_check.png", "bus": "res_bus.png", "cap": "res_cap.png", "home": "res_home.png"}


def resource_row(res, on_press):
    tile = Box(size_hint=(None, None), size=(dp(38), dp(38)), bg=YELLOW, radius=dp(10), padding=dp(9))
    tile.add_widget(icon(RES_ICONS.get(res["icon"], "res_check.png"), 20))
    c = Tap(size_hint_y=None, height=dp(56), padding=[dp(14), dp(9)], spacing=dp(12),
            border=YELLOW, border_width=1, radius=dp(14))
    title = text(res["title"], 13, "Bold", pos_hint={"center_y": .5})
    tile.pos_hint = {"center_y": .5}
    c.add_widget(tile)
    c.add_widget(title)
    c.add_widget(icon("chevron_right16.png", 16, pos_hint={"center_y": .5}))
    c.bind(on_release=lambda *_: on_press())
    return c


def open_resource(res):
    app().go("article", id=res["id"])


class LibraryScreen(AppScreen):
    screen_name = "library"
    tab = "library"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.topic = "all"

    def build(self, p):
        self.title_header("Resources", right=self.icon_button("bookmark.png", lambda: app().go("saved")))
        data = app().api.get("resources", topic=self.topic)
        self.add(search_box(lambda: app().go("libsearch")),
                 chips(TOPICS, self.topic, self.pick),
                 row(text("Resources", 16, "Bold", fit=True), hfill(),
                     text(f"{data['total']} guide{'s' if data['total'] != 1 else ''}", 11.5, fit=True)))
        for res in data["results"]:
            self.add(resource_row(res, lambda r=res: open_resource(r)))
        if not data["results"]:
            self.add(text("No guides in this topic yet.", 12.5))

    def pick(self, topic):
        self.topic = topic
        self.refresh(scroll_top=False)


class SearchScreen(AppScreen):
    """Base for all the search screens - results update while you type."""

    title = "Search"
    hint = "Search"

    def build(self, p):
        self.sub_header(self.title)
        self.field = Field("", p.get("q", ""), hint=self.hint, height=44, on_text=self.changed)
        self.results = column(spacing=8)
        self.add(self.field, self.results)
        self.run_search()
        Clock.schedule_once(lambda *_: setattr(self.field.input, "focus", True), 0.2)

    def changed(self, _value):
        Clock.unschedule(self.run_search)
        Clock.schedule_once(self.run_search, 0.25)

    def run_search(self, *_):
        self.params["q"] = self.field.text
        self.results.clear_widgets()
        q = self.field.text
        if not q:
            return
        try:
            items = self.search(q)
        except ApiError as e:
            app().toast(e.message)
            return
        for w in items:
            self.results.add_widget(w)
        if not items:
            self.results.add_widget(text(f"No results for “{q}”.", 12.5))

    def search(self, q):
        raise NotImplementedError


class LibSearchScreen(SearchScreen):
    screen_name = "libsearch"
    tab = "library"
    title = "Search resources"
    hint = "Try “housing”"

    def search(self, q):
        return [resource_row(r, lambda r=r: open_resource(r)) for r in app().api.get("resources", q=q)["results"]]


class SavedScreen(AppScreen):
    screen_name = "saved"
    tab = "library"

    def build(self, p):
        self.sub_header("Saved")
        results = app().api.get("resources", saved=1)["results"]
        for res in results:
            self.add(resource_row(res, lambda r=res: open_resource(r)))
        if not results:
            self.add(text("Tap the bookmark on a guide to save it here.", 12.5))


class ArticleScreen(AppScreen):
    screen_name = "article"
    tab = "library"

    def build(self, p):
        res = app().api.get(f"resources/{p['id']}")
        self.res = res
        self.sub_header("Campus guide", kicker=False,
                        right=self.icon_button("bookmark.png", self.toggle_save, filled=res["saved"]))
        self.add(badge(res["topic_label"], filled=True), text(res["title"], 22, "Bold"))
        for s in res["sections"]:
            if "bullets" in s:
                items = [row(text("•", 12.5, fit=True), text(b, 12.5), spacing=8) for b in s["bullets"]]
                box = card(text(s.get("box_title", ""), 13, "Bold"), gap(8),
                           column(*items, spacing=2, padding=[dp(4), 0, 0, 0]))
                box.border_width = 1.5
                self.add(box)
            else:
                self.add(column(text(s["heading"], 15, "Bold"), gap(4), text(s["body"], 13)))
        if res["content"]:
            self.add(text(res["content"], 13))
        if app().user["role"] == "student":
            self.add(primary_button("Ask your mentor",
                                    lambda: app().go("s_ask", title=f"Question about “{res['title']}”")))

    def toggle_save(self):
        res = app().api.post(f"resources/{self.res['id']}/save")
        app().toast("Saved to your library" if res["saved"] else "Removed from saved")
        self.refresh(scroll_top=False)


class ProfileScreen(AppScreen):
    screen_name = "profile"
    tab = "profile"

    def build(self, p):
        self.title_header("Profile")
        me = app().api.get("me")
        role = me["role"]
        if role == "student":
            mentor = me["mentor"]
            footer = f"Mentor: {mentor['full_name']}" if mentor else "Mentor: not assigned yet"
            sub = me["university"]
        elif role == "admin":
            s = me.get("stats", {})
            footer = f"{s.get('students', 0)} students · {s.get('mentors', 0)} mentors"
            sub = f"{me['university']} · Admin"
        else:
            footer = "Mentor"
            sub = me["university"]
        footer_w = text(footer, 12, "SemiBold")
        if role == "student" and me["mentor"]:
            footer_w = link(footer, lambda: app().switch_tab("s_inbox"), 12, "SemiBold", halign="left")
        head = row(eagle(71, 42), column(text(me["full_name"], 16, "Bold"), gap(2), text(sub, 11.5),
                                         pos_hint={"center_y": .5}), spacing=10)
        self.add(card(head, gap(12), divider(), gap(8), footer_w))
        self.name_f = Field("Full name", me["full_name"])
        self.email_f = Field("University email", me["email"])
        saved = self.params.pop("saved", False)
        self.add(section_header("Your details"), self.name_f, self.email_f,
                 primary_button("Saved ✓" if saved else "Save", self.save))
        self.add(section_header("Account"))
        rows = [("Password", lambda: app().go("password")), ("Help", lambda: app().go("help")),
                ("Log out", app().sign_out)]
        box = Box(orientation="vertical", size_hint_y=None, height=dp(44) * 3, bg=WHITE, border=YELLOW,
                  border_width=1, radius=dp(16))
        for i, (label, action) in enumerate(rows):
            r = Tap(size_hint_y=None, height=dp(44), padding=[dp(16), 0])
            r.add_widget(text(label, 13, pos_hint={"center_y": .5}))
            r.add_widget(icon("chevron_yellow.png", 15, pos_hint={"center_y": .5}))
            r.bind(on_release=lambda *_, a=action: a())
            box.add_widget(r)
            if i < len(rows) - 1:
                box.add_widget(divider())
        box.height = dp(44) * 3 + 2
        self.add(box)

    def save(self):
        try:
            user = app().api.patch("me", {"full_name": self.name_f.text, "email": self.email_f.text})
        except ApiError as e:
            app().toast(e.message)
            return
        app().user.update(user)
        self.params["saved"] = True
        self.refresh(scroll_top=False)


class PasswordScreen(AppScreen):
    screen_name = "password"
    tab = "profile"

    def build(self, p):
        self.sub_header("Change password")
        self.current = Field("Current password", hint="••••••••••••", password=True)
        self.new = Field("New password", hint="••••••••••••", password=True)
        self.confirm = Field("Confirm new password", hint="••••••••••••", password=True)
        self.add(self.current, self.new, self.confirm)
        if p.get("error"):
            self.add(error_text(p["error"]))
        self.add(primary_button("Update password", self.submit))

    def submit(self):
        try:
            app().api.post("auth/change-password", {"current_password": self.current.input.text,
                                                    "new_password": self.new.input.text,
                                                    "confirm_password": self.confirm.input.text})
        except ApiError as e:
            self.params["error"] = e.message
            self.refresh(scroll_top=False)
            return
        self.params.pop("error", None)
        app().go("done", title="Change password", heading="Password updated",
                 message="Use your new password next time you sign in.", button="Back to profile",
                 target="profile", tab="profile")


FAQ = [
    ("How do I complete a task?",
     "Open the task, tick off each checklist item, set its status to Completed and tap Save."),
    ("Who can see my questions?", "Your assigned mentor and university admins."),
    ("I can’t sign in", "Use Forgot password on the sign-in screen to reset it, or contact support below."),
]


class HelpScreen(AppScreen):
    screen_name = "help"
    tab = "profile"

    def build(self, p):
        self.sub_header("Help")
        for q, a in FAQ:
            self.add(card(text(q, 13, "Bold"), gap(4), text(a, 12.5)))
        self.msg = Field("Contact support", hint="Tell us what you need help with", multiline=True, height=88)
        self.add(self.msg, primary_button("Contact support", self.submit), link("Done", app().back))

    def submit(self):
        try:
            app().api.post("help", {"message": self.msg.text})
        except ApiError as e:
            app().toast(e.message)
            return
        app().go("done", title="Help", heading="Message sent",
                 message="Support will reply to your university email.", button="Back to profile",
                 target="profile", tab="profile")


class QuestionScreen(AppScreen):
    """One question and its replies. Students and mentors both use this screen."""

    screen_name = "question"

    def build(self, p):
        role = app().user["role"]
        self.params.setdefault("tab", "mentor" if role == "student" else "questions")
        q = app().api.get(f"questions/{p['id']}")
        self.q = q
        self.sub_header("Question")
        self.add(badge(q["status"].capitalize(), filled=True), text(q["title"], 20, "Bold"))
        task = q["related_task"]
        if task:
            label = f"{task['title']} · Due {fmt_short(task['due_date'])}" if task["due_date"] else task["title"]
            r = Tap(size_hint_y=None, height=dp(18), spacing=dp(8))
            r.add_widget(icon("task_link.png", 16, pos_hint={"center_y": .5}))
            r.add_widget(text(label, 12, "Medium", pos_hint={"center_y": .5}))
            if role == "student":
                r.add_widget(icon("arrow_ur.png", 14, pos_hint={"center_y": .5}))
                r.bind(on_release=lambda *_: app().go("s_task", id=task["id"], tab="tasks"))
            self.add(r)
        for m in q["messages"]:
            mentor_msg = m["author"]["role"] == "mentor"
            head = row(avatar(m["author"]["initials"], 32, bg=WHITE if mentor_msg else YELLOW),
                       text(m["author"]["full_name"], 13, "Bold", pos_hint={"center_y": .5}), spacing=10)
            self.add(card(head, gap(10), text(m["body"], 13),
                          bg=YELLOW if mentor_msg else WHITE, border=CLEAR if mentor_msg else YELLOW))
        if p.get("sent"):
            self.add(text("Reply sent.", 13, "SemiBold", halign="center"),
                     primary_button("Back to questions", lambda: app().go_back_to(
                         "s_inbox" if role == "student" else "m_questions")))
            return
        self.reply = Field("Reply", hint="Write a reply", multiline=True, height=88)
        self.add(self.reply, primary_button("Send reply", self.send))

    def send(self):
        try:
            app().api.post(f"questions/{self.q['id']}/reply", {"body": self.reply.text})
        except ApiError as e:
            app().toast(e.message)
            return
        self.params["sent"] = True
        self.refresh(scroll_top=False)
