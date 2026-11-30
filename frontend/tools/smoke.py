"""Quick test I wrote to open every screen for all 3 roles and screenshot each one.

Backend has to be running with the seed data. Usage:
    python tools/smoke.py [output_dir]
If any screen throws an error it exits with 1 so we know something broke.
"""
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "smoke_out")
os.makedirs(OUT, exist_ok=True)

from kivy.clock import Clock  # noqa: E402

import main  # noqa: E402

PASSWORD = "Eagle2026!"
failures = []


def steps(app):
    def login(email, role):
        app.sign_out(call_api=False)
        data = app.api.post("auth/login", {"email": email, "password": PASSWORD, "role": role})
        app.signed_in(data, remember=False)

    def first(path, key="results", **params):
        return app.api.get(path, **params)[key][0]["id"]

    yield "signin", lambda: app.switch_tab("signin")
    yield "signin_admin", lambda: app.sm.get_screen("signin").pick_role("admin")
    yield "signup", lambda: app.go("signup")
    yield "terms", lambda: app.go("terms")
    yield "reset", lambda: app.switch_tab("reset")

    yield "s_home", lambda: login("mckenzie.chakiya@usm.edu", "student")
    yield "s_tasks", lambda: app.switch_tab("s_tasks")
    yield "s_tasks_expanded", lambda: app.sm.get_screen("s_tasks").expand()
    yield "s_tasksearch", lambda: app.go("s_tasksearch", q="orientation")
    orient = {}
    def open_orient():
        orient["id"] = next(t["id"] for t in app.api.get("tasks")["results"] if t["title"] == "Complete orientation")
        app.go("s_task", id=orient["id"])
    yield "s_task", open_orient
    yield "s_taskedit", lambda: app.go("s_taskedit", id=orient["id"])
    yield "s_tasknew", lambda: app.go("s_taskedit")
    yield "s_inbox", lambda: app.switch_tab("s_inbox")
    yield "s_question", lambda: app.go("question", id=first("questions"), tab="mentor")
    yield "s_ask", lambda: app.go("s_ask")
    yield "done", lambda: app.go("done", title="Ask a question", heading="Question sent",
                                 message="Maaz will reply in your inbox.", button="Back to Ask a Mentor",
                                 target="s_inbox", tab="mentor")
    yield "library", lambda: app.switch_tab("library")
    yield "libsearch", lambda: app.go("libsearch", q="housing")
    yield "saved", lambda: app.go("saved")
    yield "article", lambda: app.go("article", id=first("resources"))
    yield "profile", lambda: app.switch_tab("profile")
    yield "password", lambda: app.go("password")
    yield "help", lambda: app.go("help")

    yield "m_home", lambda: login("qayyum.maaz@usm.edu", "mentor")
    yield "m_students", lambda: app.switch_tab("m_students")
    yield "m_student", lambda: app.go("m_student", id=first("mentor/students"))
    yield "m_message", lambda: app.go("m_message", id=first("mentor/students"), name="Chakiya McKenzie")
    yield "m_questions", lambda: app.switch_tab("m_questions")
    yield "m_question", lambda: app.go("question", id=first("questions", status="pending"), tab="questions")
    yield "m_studentsearch", lambda: app.go("m_studentsearch", q="chakiya")

    yield "a_home", lambda: login("katel.manish@usm.edu", "admin")
    yield "a_manage", lambda: app.switch_tab("a_manage")
    yield "a_people", lambda: app.switch_tab("a_people")
    yield "a_person", lambda: app.go("a_person", id=first("admin/people"))
    yield "a_deactivate", lambda: app.go("a_deactivate", id=first("admin/people"), name="Chakiya McKenzie")
    yield "a_tasks", lambda: app.go("a_tasks")
    yield "a_taskedit", lambda: app.go("a_taskedit", id=first("admin/tasks"))
    yield "a_resources", lambda: app.go("a_resources")
    yield "a_newguide", lambda: app.go("a_newguide")
    yield "a_assign", lambda: app.go("a_assign")
    yield "a_choose", lambda: app.go("a_choose", id=first("admin/unassigned"), name="Muhammad Sarim Naveed")
    yield "a_profile", lambda: app.switch_tab("profile")


def run():
    app = main.EagleStartApp()
    seq = steps(app)

    def shoot(name):
        app.root.export_to_png(os.path.join(OUT, f"{name}.png"))

    def next_step(*_):
        try:
            name, action = next(seq)
        except StopIteration:
            app.stop()
            return
        try:
            action()
        except Exception:
            failures.append(name)
            traceback.print_exc()
        Clock.schedule_once(lambda *_: (shoot(name), Clock.schedule_once(next_step, 0.05)), 0.8)

    Clock.schedule_once(next_step, 1.0)
    app.run()
    print("FAILED:" if failures else "All screens rendered.", failures)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    run()
