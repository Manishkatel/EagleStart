"""Admin screens (Flow 3 in our Figma): overview, manage, people, tasks, guides, assigning mentors."""
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout

from api import ApiError
from screens.base import AppScreen, app
from screens.shared import SearchScreen, open_resource, resource_row
from screens.student import TaskEditScreen
from ui import (
    YELLOW, Box, Field, Tap, avatar, card, chips, column, divider, eagle, error_text, fmt_short, gap,
    hfill, icon, link, primary_button, row, search_box, secondary_button, segmented, text,
)


def manage_grid(o):
    grid = GridLayout(cols=2, spacing=dp(12), size_hint_y=None, height=dp(112) * 2 + dp(12))
    tiles = [("Tasks", f"{o['tasks']} tasks", "a_tasks"),
             ("Resources", f"{o['resources']} guides", "a_resources"),
             ("Mentors", f"{o['unassigned']} unassigned", "a_assign"),
             ("Users", f"{o['accounts']} accounts", "a_people")]
    for title, sub, target in tiles:
        t = Tap(orientation="vertical", padding=dp(14), border=YELLOW, border_width=1, radius=dp(16))
        t.add_widget(text(title, 13, "Bold"))
        t.add_widget(text(sub, 11.5))
        t.add_widget(Box())
        t.bind(on_release=lambda *_, tg=target: app().switch_tab(tg) if tg == "a_people" else app().go(tg))
        grid.add_widget(t)
    return grid


def assign_card(o):
    n = o["unassigned"]
    if not n:
        return card(text("Every student has a mentor", 13, "Bold"))
    return card(text(f"{n} student{'s' if n != 1 else ''} need{'s' if n == 1 else ''} a mentor", 13, "Bold"),
                gap(2), text("Assign mentors →", 11.5), on_press=lambda: app().go("a_assign"))


def person_row(person, on_press, trailing=None):
    info = column(text(person["full_name"], 13.5, "Bold"), gap(2), text(person["subtitle"], 11.5),
                  pos_hint={"center_y": .5})
    av = avatar(person["initials"], 36)
    av.pos_hint = {"center_y": .5}
    parts = [av, info, trailing or icon("chevron_right.png", 14, pos_hint={"center_y": .5})]
    c = Tap(size_hint_y=None, height=dp(62), padding=[dp(14), dp(8)], spacing=dp(12), border=YELLOW,
            border_width=1, radius=dp(16), opacity=1 if person.get("is_active", True) else .55)
    for w in parts:
        c.add_widget(w)
    if on_press:
        c.bind(on_release=lambda *_: on_press())
    return c


def open_person(person):
    app().go("a_person", id=person["id"])


class AdminHomeScreen(AppScreen):
    screen_name = "a_home"
    tab = "home"

    def build(self, p):
        o = app().api.get("admin/overview")
        self.title_header("Overview", kicker="ADMIN", right=eagle(61, 36))
        stats = row(spacing=0)
        for i, (n, label) in enumerate([(o["students"], "Students"), (o["mentors"], "Mentors"),
                                        (f"{o['progress']}%", "Progress")]):
            s = Tap(orientation="vertical", size_hint=(None, None), size=(dp(70), dp(42)))
            s.add_widget(text(str(n), 24, "Bold", halign="left" if i < 2 else "right"))
            s.add_widget(text(label, 10.5, halign="left" if i < 2 else "right"))
            s.bind(on_release=lambda *_, r=label: app().switch_tab("a_people"))
            if i:
                stats.add_widget(hfill())
            stats.add_widget(s)
        stats.height = dp(42)
        self.add(card(text(o["university"], 13, "Bold"), gap(10), stats), assign_card(o),
                 row(text("Manage", 16, "Bold", fit=True), hfill()), manage_grid(o))


class ManageScreen(AppScreen):
    screen_name = "a_manage"
    tab = "manage"

    def build(self, p):
        o = app().api.get("admin/overview")
        self.title_header("Manage", right=eagle(44, 26))
        self.add(text("Everything your university runs in EagleStart.", 12.5), manage_grid(o), assign_card(o))


class PeopleScreen(AppScreen):
    screen_name = "a_people"
    tab = "people"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.role = "all"

    def build(self, p):
        self.title_header("People", right=eagle(44, 26))
        d = app().api.get("admin/people", role=None if self.role == "all" else self.role)
        c = d["counts"]
        self.add(search_box(lambda: app().go("a_peoplesearch")),
                 chips([("all", f"All {c['all']}"), ("student", f"Students {c['students']}"),
                        ("mentor", f"Mentors {c['mentors']}")], self.role, self.pick))
        for person in d["results"]:
            self.add(person_row(person, lambda x=person: open_person(x)))

    def pick(self, role):
        self.role = role
        self.refresh(scroll_top=False)


class PeopleSearchScreen(SearchScreen):
    screen_name = "a_peoplesearch"
    tab = "people"
    title = "Search people"
    hint = "Try “chakiya”"

    def search(self, q):
        return [person_row(x, lambda x=x: open_person(x)) for x in app().api.get("admin/people", q=q)["results"]]


class PersonScreen(AppScreen):
    screen_name = "a_person"
    tab = "people"

    def build(self, p):
        x = app().api.get(f"admin/people/{p['id']}")
        self.person = x
        self.sub_header(x["full_name"])
        role_label = x["role"].capitalize()
        head = row(avatar(x["initials"], 44),
                   column(text(x["full_name"], 16, "Bold"), gap(2), text(f"{role_label} · {x['university']}", 11.5),
                          pos_hint={"center_y": .5}), spacing=12)
        if x["role"] == "student":
            footer = f"Mentor: {x['mentor']['full_name']}" if x["mentor"] else "No mentor yet"
        else:
            footer = x["subtitle"].split(" · ", 1)[-1]
        parts = [head, gap(12), divider(), gap(8), text(footer, 12, "SemiBold")]
        if not x["is_active"]:
            parts += [gap(6), text("Account deactivated", 12, "Bold")]
        self.add(card(*parts))
        if x["role"] == "student" and not x["mentor"]:
            self.add(secondary_button("Assign a mentor", lambda: app().go("a_choose", id=x["id"], name=x["full_name"])))
        self.add(primary_button("Reset password", self.reset))
        if x["is_active"]:
            self.add(secondary_button("Deactivate account",
                                      lambda: app().go("a_deactivate", id=x["id"], name=x["full_name"])))
        else:
            self.add(secondary_button("Reactivate account", self.reactivate))

    def reset(self):
        x = self.person
        try:
            data = app().api.post(f"admin/people/{x['id']}/reset-password")
        except ApiError as e:
            app().toast(e.message)
            return
        app().go("done", title=x["full_name"], heading="Reset link sent", message=data["detail"],
                 button="Back to people", target="a_people", tab="people")

    def reactivate(self):
        app().api.post(f"admin/people/{self.person['id']}/deactivate", {"active": True})
        app().toast("Account reactivated")
        self.refresh(scroll_top=False)


class DeactivateScreen(AppScreen):
    screen_name = "a_deactivate"
    tab = "people"

    def build(self, p):
        self.sub_header("Deactivate account")
        self.add(gap(8), text(f"Deactivate {p['name']}?", 18, "Bold"),
                 text("They won’t be able to sign in. You can turn their account back on later.", 13),
                 primary_button("Deactivate", self.confirm), link("Cancel", app().back))

    def confirm(self):
        p = self.params
        try:
            app().api.post(f"admin/people/{p['id']}/deactivate")
        except ApiError as e:
            app().toast(e.message)
            return
        app().go("done", title=p["name"], heading="Account deactivated",
                 message=f"{p['name']} can no longer sign in.", button="Back to people", target="a_people",
                 tab="people")


class AdminTasksScreen(AppScreen):
    screen_name = "a_tasks"
    tab = "manage"

    def build(self, p):
        self.sub_header("Manage tasks", right=self.icon_button("plus.png", lambda: app().go("a_taskedit"), filled=True))
        for t in app().api.get("admin/tasks")["results"]:
            info = column(text(t["title"], 13.5, "Bold"), gap(2),
                          text(f"Due {fmt_short(t['due_date'])}" if t["due_date"] else "No due date", 11.5),
                          pos_hint={"center_y": .5})
            c = Tap(size_hint_y=None, height=dp(62), padding=[dp(14), dp(8)], spacing=dp(12), border=YELLOW,
                    border_width=1, radius=dp(16))
            c.add_widget(info)
            c.add_widget(icon("chevron_right.png", 14, pos_hint={"center_y": .5}))
            c.bind(on_release=lambda *_, t=t: app().go("a_taskedit", id=t["id"]))
            self.add(c)


class AdminTaskEditScreen(TaskEditScreen):
    screen_name = "a_taskedit"
    tab = "manage"
    admin = True


class AdminResourcesScreen(AppScreen):
    screen_name = "a_resources"
    tab = "manage"

    def build(self, p):
        self.sub_header("Manage resources",
                        right=self.icon_button("plus.png", lambda: app().go("a_newguide"), filled=True))
        for res in app().api.get("resources")["results"]:
            self.add(resource_row(res, lambda r=res: app().go("article", id=r["id"], tab="manage")))


GUIDE_TOPICS = [("housing", "Housing"), ("transport", "Transport"), ("academics", "Academics")]


class NewGuideScreen(AppScreen):
    screen_name = "a_newguide"
    tab = "manage"

    def build(self, p):
        self.sub_header("New guide")
        self.params.setdefault("topic", "housing")
        self.title_f = Field("Title", p.get("title", ""), hint="Add a title")
        self.content_f = Field("Content", p.get("content", ""), hint="Write the guide", multiline=True, height=160)
        self.add(self.title_f, column(text("Topic", 12.5, "SemiBold"), gap(7),
                                      segmented(GUIDE_TOPICS, p["topic"], self.pick)), self.content_f)
        if p.get("error"):
            self.add(error_text(p["error"]))
        self.add(primary_button("Publish guide", self.publish), link("Cancel", app().back))

    def keep(self):
        self.params.update(title=self.title_f.text, content=self.content_f.text)

    def pick(self, topic):
        self.keep()
        self.params["topic"] = topic
        self.refresh(scroll_top=False)

    def publish(self):
        self.keep()
        p = self.params
        try:
            app().api.post("resources", {"title": p["title"], "topic": p["topic"], "content": p["content"]})
        except ApiError as e:
            p["error"] = e.message
            self.refresh(scroll_top=False)
            return
        app().toast("Guide published")
        app().back()


class AssignScreen(AppScreen):
    screen_name = "a_assign"
    tab = "manage"

    def build(self, p):
        self.sub_header("Assign mentors")
        students = app().api.get("admin/unassigned")["results"]
        n = len(students)
        self.add(text(f"{n} student{'s' if n != 1 else ''} need{'s' if n == 1 else ''} a mentor." if n
                      else "Every student has a mentor.", 12.5))
        for s in students:
            btn = Tap(size_hint=(None, None), size=(dp(56), dp(24)), bg=YELLOW, radius=dp(8),
                      pos_hint={"center_y": .5})
            btn.add_widget(text("Assign", 11, "Bold", halign="center"))
            btn.bind(on_release=lambda *_, s=s: app().go("a_choose", id=s["id"], name=s["full_name"]))
            self.add(person_row(s, lambda s=s: app().go("a_choose", id=s["id"], name=s["full_name"]), trailing=btn))


class ChooseMentorScreen(AppScreen):
    screen_name = "a_choose"
    tab = "manage"

    def build(self, p):
        self.sub_header("Choose a mentor")
        self.add(text(f"Assign a mentor to {p['name']}.", 12.5))
        for m in app().api.get("admin/mentors")["results"]:
            m = dict(m, subtitle=m["subtitle"].split(" · ", 1)[-1])
            self.add(person_row(m, lambda m=m: self.assign(m)))

    def assign(self, mentor):
        p = self.params
        try:
            data = app().api.post("admin/assign", {"student": p["id"], "mentor": mentor["id"]})
        except ApiError as e:
            app().toast(e.message)
            return
        app().go("done", title="Assign mentors", heading="Mentor assigned", message=data["detail"],
                 button="Back to assign mentors", target="a_assign", tab="manage")
