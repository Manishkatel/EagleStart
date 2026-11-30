"""Student screens (Flow 1 in our Figma): home, tasks, task details, Ask a Mentor."""
from kivy.metrics import dp

from api import ApiError
from screens.base import AppScreen, app
from screens.shared import SearchScreen
from ui import (
    BLACK, CLEAR, WHITE, YELLOW, Box, Field, Tap, avatar, badge, card, checkbox_row, chips, column, eagle,
    error_text, fmt_long, fmt_short, gap, hfill, icon, link, parse_user_date, primary_button,
    progress_bar, row, search_box, section_header, segmented, text, to_date,
)

STATUSES = [("not_started", "Not started"), ("in_progress", "In progress"), ("completed", "Completed")]


def date_tile(due):
    d = to_date(due)
    tile = Box(orientation="vertical", size_hint=(None, None), size=(dp(44), dp(48)), bg=YELLOW,
               radius=dp(10), padding=[0, dp(7)])
    tile.add_widget(text(f"{d:%b}".upper() if d else "—", 8, "Bold", halign="center"))
    tile.add_widget(text(str(d.day) if d else "", 18, "Bold", halign="center"))
    return tile


def status_icon(status):
    if status == "completed":
        b = Box(size_hint=(None, None), size=(dp(28), dp(28)), bg=YELLOW, border=YELLOW, border_width=1,
                radius=dp(8), padding=dp(6))
        b.add_widget(icon("check_done.png", 16))
    elif status == "in_progress":
        b = Box(size_hint=(None, None), size=(dp(28), dp(28)), padding=dp(6))
        b.add_widget(icon("circle_progress.png", 16))
    else:
        b = Box(size_hint=(None, None), size=(dp(28), dp(28)), border=YELLOW, border_width=1, radius=dp(8),
                padding=dp(6))
        b.add_widget(icon("circle_todo.png", 16))
    b.pos_hint = {"center_y": .5}
    return b


def task_row(task):
    """A task card on the Tasks screen."""
    sub = (f"Completed {fmt_short(task['completed_at'])}" if task["status"] == "completed"
           else f"Due {fmt_short(task['due_date'])}" if task["due_date"] else "No due date")
    info = column(text(task["title"], 13.5, "Bold"), gap(2), text(sub, 11.5), gap(2),
                  badge(task["status_label"]), pos_hint={"center_y": .5})
    c = Tap(size_hint_y=None, height=dp(86), padding=[dp(14), dp(10)], spacing=dp(12), border=YELLOW,
            border_width=1, radius=dp(16))
    for w in (status_icon(task["status"]), info, icon("chevron_right.png", 14, pos_hint={"center_y": .5})):
        c.add_widget(w)
    c.bind(on_release=lambda *_: app().go("s_task", id=task["id"]))
    return c


class StudentHomeScreen(AppScreen):
    screen_name = "s_home"
    tab = "home"

    def build(self, p):
        d = app().api.get("student/dashboard")
        first = d["user"]["full_name"].split()[0] if d["user"]["full_name"] else ""
        self.title_header(f"Hello, {first}", right=eagle(61, 36))
        pr = d["progress"]
        self.add(card(text("PROGRESS", 9.5, "SemiBold"),
                      text(f"{pr['done']} of {pr['total']} complete", 18, "Bold"),
                      gap(6), text(f"{pr['percent']}%", 22, "Bold"), gap(8),
                      progress_bar(pr["done"] / pr["total"] if pr["total"] else 0), gap(8),
                      on_press=lambda: app().switch_tab("s_tasks")))
        n = d["next_count"]
        self.add(section_header("Next", f"{n} task{'s' if n != 1 else ''}", lambda: app().switch_tab("s_tasks")))
        if d["next_tasks"]:
            rows = []
            for t in d["next_tasks"]:
                r = Tap(size_hint_y=None, height=dp(60), spacing=dp(10), padding=[0, dp(6)])
                info = column(text(t["title"], 13, "Bold"), gap(2), badge(t["status_label"]),
                              pos_hint={"center_y": .5})
                r.add_widget(date_tile(t["due_date"]))
                r.add_widget(info)
                r.bind(on_release=lambda *_, tid=t["id"]: app().go("s_task", id=tid, tab="tasks"))
                rows.append(r)
            self.add(card(*rows))
        else:
            self.add(card(text("Everything is done. Nice work!", 13, "Bold")))

        self.add(section_header("Mentor", "Inbox", lambda: app().switch_tab("s_inbox")))
        mc = d["mentor_card"]
        if mc["mentor"]:
            m = mc["mentor"]
            head = row(avatar(m["initials"], 38), text(m["full_name"], 13, "Bold", pos_hint={"center_y": .5}),
                       spacing=10)
            if mc["unread_replies"]:
                n = mc["unread_replies"]
                rb = badge(f"{n} repl{'ies' if n != 1 else 'y'}")
                rb.pos_hint = {"top": 1}
                head.add_widget(rb)
            body = mc["latest_reply"] or "Ask your mentor anything about getting ready for campus."
            target = (lambda: app().go("question", id=mc["latest_question_id"], tab="mentor")) \
                if mc["latest_question_id"] else (lambda: app().switch_tab("s_inbox"))
            self.add(card(head, gap(8), text(body, 12), on_press=target))
        else:
            self.add(card(text("No mentor yet", 13, "Bold"), gap(4),
                          text("Your university will assign a mentor soon.", 12)))
        res = Tap(size_hint_y=None, height=dp(50), padding=[dp(16), 0], bg=YELLOW, radius=dp(12))
        res.add_widget(text("Resources", 13, "Bold", pos_hint={"center_y": .5}))
        res.add_widget(icon("arrow_ur.png", 18, pos_hint={"center_y": .5}))
        res.bind(on_release=lambda *_: app().switch_tab("library"))
        self.add(res)


class TasksScreen(AppScreen):
    screen_name = "s_tasks"
    tab = "tasks"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.filter = "all"
        self.sort = "due"
        self.expanded = False

    def build(self, p):
        self.title_header("Tasks", logo_left=True,
                          right=self.icon_button("plus.png", lambda: app().go("s_taskedit"), filled=True))
        d = app().api.get("tasks", filter=self.filter, sort=self.sort)
        pr, counts = d["progress"], d["counts"]
        self.add(card(row(text(f"{pr['done']} of {pr['total']} completed", 13, "Bold", fit=True), hfill(),
                          text(f"{pr['percent']}%", 13, "Bold", fit=True)),
                      gap(8), progress_bar(pr["done"] / pr["total"] if pr["total"] else 0, color=YELLOW),
                      gap(8), text(f"{pr['left']} to go", 11.5)))
        self.add(search_box(lambda: app().go("s_tasksearch")),
                 chips([("all", f"All {counts['all']}"), ("todo", f"To do {counts['todo']}"),
                        ("done", f"Done {counts['done']}")], self.filter, self.pick))
        sort = Tap(size_hint=(None, None), size=(dp(120), dp(18)), spacing=dp(6))
        sort.add_widget(icon("sort.png", 14, pos_hint={"center_y": .5}))
        sort.add_widget(text("Due date" if self.sort == "due" else "Name", 11.5, "SemiBold"))
        sort.bind(on_release=lambda *_: self.toggle_sort())
        self.add(sort)

        results = d["results"]
        hidden = []
        if self.filter == "all" and not self.expanded:
            done = sorted((t for t in results if t["status"] == "completed"),
                          key=lambda t: t["completed_at"] or "", reverse=True)
            hidden = done[1:]
            results = [t for t in results if t not in hidden]
        for t in results:
            self.add(task_row(t))
        if not results:
            self.add(text("No tasks here.", 12.5))
        if hidden:
            more = Tap(size_hint_y=None, height=dp(32), spacing=dp(8))
            more.add_widget(hfill())
            more.add_widget(icon("chevrons_down.png", 14, pos_hint={"center_y": .5}))
            more.add_widget(text(f"{len(hidden)} more completed", 12.5, "SemiBold", fit=True,
                                 pos_hint={"center_y": .5}))
            more.add_widget(hfill())
            more.bind(on_release=lambda *_: self.expand())
            self.add(more)

    def pick(self, f):
        self.filter = f
        self.refresh(scroll_top=False)

    def toggle_sort(self):
        self.sort = "name" if self.sort == "due" else "due"
        self.refresh(scroll_top=False)

    def expand(self):
        self.expanded = True
        self.refresh(scroll_top=False)


class TaskSearchScreen(SearchScreen):
    screen_name = "s_tasksearch"
    tab = "tasks"
    title = "Search tasks"
    hint = "Try “orientation”"

    def search(self, q):
        return [task_row(t) for t in app().api.get("tasks", q=q)["results"]]


class TaskDetailScreen(AppScreen):
    screen_name = "s_task"
    tab = "tasks"

    def build(self, p):
        if p.get("task") is None or p["task"]["id"] != p["id"]:
            p["task"] = app().api.get(f"tasks/{p['id']}")
        t = p["task"]
        self.sub_header("Task details", right=self.icon_button("more.png", lambda: app().go("s_taskedit", id=t["id"])))
        self.add(card(text(t["title"], 18, "Bold"), padding=(16, 18)))
        due = Field("Due date", fmt_long(t["due_date"]) or "No due date", readonly=True,
                    trailing_icon="calendar.png")
        due.input.bind(focus=lambda _, f: f and app().go("s_taskedit", id=t["id"]))
        self.add(due)
        self.add(column(text("Status", 12.5, "SemiBold"), gap(7),
                        segmented(STATUSES, t["status"], self.set_status, outlined=False, height=40)))
        items = t["checklist"]
        n_done = sum(1 for i in items if i["done"])
        self.add(row(text("Checklist", 16, "Bold", fit=True), hfill(),
                     text(f"{n_done} of {len(items)} done", 11.5, fit=True)))
        if items:
            self.add(card(*[checkbox_row(i["text"], i["done"], lambda i=i: self.toggle(i), strike=True)
                            for i in items], spacing=12))
        if t["notes"]:
            self.add(card(text("Notes", 12.5, "SemiBold"), gap(4), text(t["notes"], 13)))
        self.add(primary_button("Save", self.save))

    def set_status(self, status):
        self.params["task"]["status"] = status
        self.refresh(scroll_top=False)

    def toggle(self, item):
        item["done"] = not item["done"]
        self.refresh(scroll_top=False)

    def save(self):
        t = self.params["task"]
        try:
            app().api.patch(f"tasks/{t['id']}", {"status": t["status"],
                                                 "checklist": {str(i["id"]): i["done"] for i in t["checklist"]}})
        except ApiError as e:
            app().toast(e.message)
            return
        app().toast("Task saved")
        self.params["task"] = None
        app().back()


class TaskEditScreen(AppScreen):
    """New/Edit task form. Admins reuse it too, they just get "Assigned to" instead of notes."""

    screen_name = "s_taskedit"
    tab = "tasks"
    admin = False

    def build(self, p):
        base = "admin/tasks" if self.admin else "tasks"
        task = app().api.get(f"{base}/{p['id']}") if p.get("id") else {}
        self.sub_header("Edit task" if task else "New task")
        self.title_f = Field("Task name", p.get("title", task.get("title", "")), hint="Add a task name")
        self.due_f = Field("Due date", p.get("due", fmt_long(task.get("due_date"))), hint="Choose a date",
                           trailing_icon="calendar.png")
        self.add(self.title_f, self.due_f)
        if self.admin:
            self.add(Field("Assigned to", task.get("assigned_to_label", "All students"), readonly=True))
        else:
            self.notes_f = Field("Notes", task.get("notes", ""), hint="Add details", multiline=True, height=88)
            self.add(self.notes_f)
        if p.get("error"):
            self.add(error_text(p["error"]))
        self.add(primary_button("Save changes" if task else "Save task", lambda: self.save(base, task)))
        if task:
            self.add(link("Delete task", lambda: self.delete(base, task)))
        else:
            self.add(link("Cancel", app().back))

    def save(self, base, task):
        self.params["title"], self.params["due"] = self.title_f.text, self.due_f.text
        try:
            data = {"title": self.title_f.text, "due_date": parse_user_date(self.due_f.text)}
            if not self.admin:
                data["notes"] = self.notes_f.text
            if task:
                app().api.patch(f"{base}/{task['id']}", data)
            else:
                app().api.post(base, data)
        except (ApiError, ValueError) as e:
            self.params["error"] = getattr(e, "message", str(e))
            self.refresh(scroll_top=False)
            return
        app().toast("Task saved")
        app().back()

    def delete(self, base, task):
        try:
            app().api.delete(f"{base}/{task['id']}")
        except ApiError as e:
            app().toast(e.message)
            return
        app().toast("Task deleted")
        app().go_back_to("a_tasks" if self.admin else "s_tasks")


class InboxScreen(AppScreen):
    screen_name = "s_inbox"
    tab = "mentor"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.filter = "all"

    def build(self, p):
        self.title_header("Ask a Mentor", right=eagle(44, 26))
        d = app().api.get("questions", status=self.filter)
        m = d.get("mentor")
        if m:
            info = column(text(m["full_name"], 13.5, "Bold"), gap(2), text("Your mentor", 11.5),
                          pos_hint={"center_y": .5})
            self.add(card(row(avatar(m["initials"], 44), info, spacing=12)))
        else:
            self.add(card(text("No mentor yet", 13.5, "Bold"), gap(2),
                          text("Questions you ask now go to your mentor once one is assigned.", 11.5)))
        c = d["counts"]
        self.add(primary_button("+ Ask a question", lambda: app().go("s_ask")),
                 chips([("all", f"All {c['all']}"), ("pending", f"Pending {c['pending']}"),
                        ("answered", f"Answered {c['answered']}")], self.filter, self.pick))
        for q in d["results"]:
            when = fmt_short(q["created_at"]) + (" · New reply" if q["has_unread_reply"] else "")
            top = row(badge(q["status"].capitalize(), filled=True), hfill(), text(when, 11.5, fit=True))
            self.add(card(top, gap(8), text(q["title"], 13.5, "Bold"), padding=(14, 11),
                          on_press=lambda q=q: app().go("question", id=q["id"], tab="mentor")))
        if not d["results"]:
            self.add(text("No questions here yet.", 12.5))

    def pick(self, f):
        self.filter = f
        self.refresh(scroll_top=False)


class AskScreen(AppScreen):
    screen_name = "s_ask"
    tab = "mentor"

    def build(self, p):
        self.sub_header("Ask a question")
        mentor = (app().user.get("mentor") or {}).get("full_name", "your mentor").split()[0]
        self.title_f = Field("Your question", p.get("title", ""), hint="What would you like to ask?")
        self.details_f = Field("Details", hint=f"Add any details that will help {mentor} answer",
                               multiline=True, height=110)
        self.add(self.title_f, self.details_f, primary_button("Send question", self.send), link("Cancel", app().back))

    def send(self):
        try:
            app().api.post("questions", {"title": self.title_f.text, "details": self.details_f.text})
        except ApiError as e:
            app().toast(e.message)
            return
        mentor = (app().user.get("mentor") or {}).get("full_name", "Your mentor").split()[0]
        app().go("done", title="Ask a question", heading="Question sent",
                 message=f"{mentor} will reply in your inbox.", button="Back to Ask a Mentor",
                 target="s_inbox", tab="mentor")
