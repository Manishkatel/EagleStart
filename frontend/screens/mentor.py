"""Mentor screens (Flow 2 in our Figma): home, students, student details, messaging, questions."""
from datetime import datetime

from kivy.metrics import dp

from api import ApiError
from screens.base import AppScreen, app
from screens.shared import SearchScreen
from ui import (
    YELLOW, Box, Field, Tap, avatar, badge, card, chips, column, divider, eagle, fmt_short, gap, hfill,
    icon, link, primary_button, progress_bar, row, search_box, section_header, text,
)


def student_line(s, on_press, padding=(0, 7)):
    """One student line: avatar, name, 5/8, yellow progress bar and "3 tasks left" or "Check in"."""
    pr = s["progress"]
    status = f"{pr['left']} task{'s' if pr['left'] != 1 else ''} left" if pr["on_track"] else "Check in"
    if pr["left"] == 0:
        status = "All tasks done"
    info = column(row(text(s["full_name"], 13.5, "Bold", fit=True), hfill(),
                      text(f"{pr['done']}/{pr['total']}", 13.5, "Bold", fit=True)),
                  gap(4), progress_bar(pr["done"] / pr["total"] if pr["total"] else 0, color=YELLOW), gap(4),
                  text(status, 11.5), pos_hint={"center_y": .5})
    r = Tap(size_hint_y=None, spacing=dp(10), padding=[0, dp(padding[1])])
    av = avatar(s["initials"], 36)
    av.pos_hint = {"center_y": .5}
    r.add_widget(av)
    r.add_widget(info)
    info.bind(height=lambda *_: setattr(r, "height", info.height + dp(padding[1] * 2)))
    r.height = info.height + dp(padding[1] * 2)
    r.bind(on_release=lambda *_: on_press())
    return r


def open_student(s):
    app().go("m_student", id=s["id"])


class MentorHomeScreen(AppScreen):
    screen_name = "m_home"
    tab = "home"

    def build(self, p):
        d = app().api.get("mentor/dashboard")
        hour = datetime.now().hour
        greeting = "Morning" if hour < 12 else "Afternoon" if hour < 18 else "Evening"
        first = d["user"]["full_name"].split()[0]
        self.title_header(f"{greeting}, {first}", kicker="MENTOR", right=eagle(61, 36))
        st = d["stats"]
        stats = Box(size_hint_y=None, height=dp(74), padding=[dp(20), dp(14)], bg=YELLOW, radius=dp(16))
        for i, (n, label, target) in enumerate([(st["students"], "Students", "m_students"),
                                                (st["questions"], "Questions", "m_questions"),
                                                (st["on_track"], "On track", "m_students")]):
            s = Tap(orientation="vertical", size_hint_x=None, width=dp(70))
            s.add_widget(text(str(n), 24, "Bold"))
            s.add_widget(text(label, 10.5))
            s.bind(on_release=lambda *_, t=target: app().switch_tab(t))
            if i:
                stats.add_widget(hfill())
            stats.add_widget(s)
        self.add(stats)

        self.add(section_header("Questions", f"All {st['questions']} →", lambda: app().switch_tab("m_questions")))
        qs = d["pending_questions"]
        if qs:
            rows = []
            for q in qs:
                top = row(avatar(q["student"]["initials"], 28),
                          text(q["student"]["full_name"], 13, "Bold", fit=True, pos_hint={"center_y": .5}),
                          hfill(), text(fmt_short(q["created_at"]), 11.5, fit=True, pos_hint={"center_y": .5}),
                          spacing=10)
                bottom = row(text(q["title"], 12.5, pos_hint={"center_y": .5}), badge("Pending", filled=True),
                             spacing=8)
                r = Tap(orientation="vertical", size_hint_y=None, padding=[0, dp(8)], spacing=dp(4))
                r.add_widget(top)
                r.add_widget(bottom)
                r.height = top.height + bottom.height + dp(20)
                r.bind(on_release=lambda *_, q=q: app().go("question", id=q["id"], tab="questions"))
                rows.append(r)
            self.add(card(*rows))
        else:
            self.add(card(text("No pending questions. You're all caught up.", 12.5)))

        self.add(section_header("Students", f"All {st['students']} →", lambda: app().switch_tab("m_students")))
        if d["students"]:
            self.add(card(*[student_line(s, lambda s=s: open_student(s)) for s in d["students"]]))
        else:
            self.add(card(text("No students assigned to you yet.", 12.5)))


class StudentsScreen(AppScreen):
    screen_name = "m_students"
    tab = "students"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.filter = "all"

    def build(self, p):
        self.title_header("Students", right=eagle(44, 26))
        d = app().api.get("mentor/students", filter=self.filter)
        c = d["counts"]
        self.add(search_box(lambda: app().go("m_studentsearch")),
                 chips([("all", f"All {c['all']}"), ("track", f"On track {c['track']}"),
                        ("checkin", f"Check in {c['checkin']}")], self.filter, self.pick))
        for s in d["results"]:
            self.add(card(student_line(s, lambda s=s: open_student(s), padding=(0, 0)), padding=(16, 12),
                          on_press=lambda s=s: open_student(s)))
        if not d["results"]:
            self.add(text("No students here.", 12.5))

    def pick(self, f):
        self.filter = f
        self.refresh(scroll_top=False)


class StudentSearchScreen(SearchScreen):
    screen_name = "m_studentsearch"
    tab = "students"
    title = "Search students"
    hint = "Try “chakiya”"

    def search(self, q):
        return [card(student_line(s, lambda s=s: open_student(s), padding=(0, 0)), padding=(16, 12))
                for s in app().api.get("mentor/students", q=q)["results"]]


class StudentDetailScreen(AppScreen):
    screen_name = "m_student"
    tab = "students"

    def build(self, p):
        s = app().api.get(f"mentor/students/{p['id']}")
        self.sub_header(s["full_name"])
        pr = s["progress"]
        head = row(avatar(s["initials"], 44),
                   column(text(s["full_name"], 16, "Bold"), gap(2), text(s["university"], 11.5),
                          pos_hint={"center_y": .5}), spacing=12)
        self.add(card(head, gap(12), divider(), gap(10),
                      text(f"{pr['done']} of {pr['total']} tasks complete · {pr['left']} tasks left", 12, "SemiBold"),
                      gap(8), progress_bar(pr["done"] / pr["total"] if pr["total"] else 0, color=YELLOW)))
        self.add(section_header("Still to do"))
        if s["todo"]:
            rows = [row(icon("circle_todo.png", 16, pos_hint={"center_y": .5}),
                        text(t["title"], 13, pos_hint={"center_y": .5}),
                        text(f"Due {fmt_short(t['due_date'])}" if t["due_date"] else "", 11.5, fit=True,
                             pos_hint={"center_y": .5}), spacing=12, height=30) for t in s["todo"]]
            self.add(card(*rows, spacing=4))
        else:
            self.add(card(text("Every task is done.", 13)))
        first = s["full_name"].split()[0]
        self.add(primary_button(f"Message {first}", lambda: app().go("m_message", id=s["id"], name=s["full_name"])))


class MessageScreen(AppScreen):
    screen_name = "m_message"
    tab = "students"

    def build(self, p):
        first = p["name"].split()[0]
        self.sub_header(f"Message {first}")
        self.msg = Field("Message", f"Hi {first}, how is your checklist going?", multiline=True, height=120)
        self.add(self.msg, primary_button("Send message", self.send), link("Cancel", app().back))

    def send(self):
        p = self.params
        try:
            data = app().api.post(f"mentor/students/{p['id']}/message", {"body": self.msg.text})
        except ApiError as e:
            app().toast(e.message)
            return
        first = p["name"].split()[0]
        app().go("done", title=f"Message {first}", heading="Message sent", message=data["detail"],
                 button=f"Back to {first}", target="m_student", target_params={"id": p["id"]}, tab="students")


class MentorQuestionsScreen(AppScreen):
    screen_name = "m_questions"
    tab = "questions"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.filter = "all"

    def build(self, p):
        self.title_header("Questions", right=eagle(44, 26))
        d = app().api.get("questions", status=self.filter)
        c = d["counts"]
        self.add(chips([("all", f"All {c['all']}"), ("pending", f"Pending {c['pending']}"),
                        ("answered", f"Answered {c['answered']}")], self.filter, self.pick))
        for q in d["results"]:
            top = row(badge(q["status"].capitalize(), filled=True), hfill(),
                      text(fmt_short(q["created_at"]), 11.5, fit=True))
            who = row(avatar(q["student"]["initials"], 28),
                      text(q["student"]["full_name"], 13, "Bold", pos_hint={"center_y": .5}), spacing=10)
            self.add(card(top, gap(8), who, gap(6), text(q["title"], 13.5, "Bold"), padding=(14, 11),
                          on_press=lambda q=q: app().go("question", id=q["id"], tab="questions")))
        if not d["results"]:
            self.add(text("No questions here.", 12.5))

    def pick(self, f):
        self.filter = f
        self.refresh(scroll_top=False)
