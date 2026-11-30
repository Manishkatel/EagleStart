from django.core.management import call_command
from rest_framework.test import APITestCase

from .management.commands.seed import SEED_PASSWORD
from .models import Question, StudentTask, User


class ApiFlowTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)

    def login(self, email, role):
        r = self.client.post("/api/auth/login", {"email": email, "password": SEED_PASSWORD, "role": role})
        self.assertEqual(r.status_code, 200, r.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        return r.data["user"]

    def test_login_rejects_wrong_role(self):
        r = self.client.post("/api/auth/login", {"email": "mckenzie.chakiya@usm.edu",
                                                 "password": SEED_PASSWORD, "role": "mentor"})
        self.assertEqual(r.status_code, 400)

    def test_signup_copies_tasks_and_requires_terms(self):
        body = {"full_name": "New Student", "email": "new.student@usm.edu",
                "password": "Sturdy-pass-42", "role": "student"}
        self.assertEqual(self.client.post("/api/auth/signup", body).status_code, 400)
        r = self.client.post("/api/auth/signup", {**body, "agree_terms": True})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(User.objects.get(email="new.student@usm.edu").tasks.count(), 8)

    def test_student_dashboard_matches_wireframe(self):
        self.login("mckenzie.chakiya@usm.edu", "student")
        r = self.client.get("/api/student/dashboard")
        self.assertEqual(r.data["progress"], {"done": 5, "total": 8, "left": 3, "percent": 63, "on_track": True})
        self.assertEqual([t["title"] for t in r.data["next_tasks"]], ["Get student ID", "Complete orientation"])
        self.assertEqual(r.data["mentor_card"]["unread_replies"], 1)

    def test_student_task_update_and_filters(self):
        self.login("mckenzie.chakiya@usm.edu", "student")
        r = self.client.get("/api/tasks", {"filter": "todo"})
        self.assertEqual(r.data["counts"], {"all": 8, "todo": 3, "done": 5})
        task = next(t for t in r.data["results"] if t["title"] == "Get student ID")
        item = task["checklist"][0]["id"]
        r = self.client.patch(f"/api/tasks/{task['id']}", {"status": "completed", "checklist": {str(item): True}},
                              format="json")
        self.assertEqual(r.data["status"], "completed")
        self.assertTrue(r.data["checklist"][0]["done"])
        self.assertIsNotNone(r.data["completed_at"])
        r = self.client.get("/api/tasks", {"q": "orientation"})
        self.assertEqual(len(r.data["results"]), 2)

    def test_question_round_trip(self):
        self.login("mckenzie.chakiya@usm.edu", "student")
        r = self.client.post("/api/questions", {"title": "Where is the library?", "details": "First week"})
        self.assertEqual(r.status_code, 201)
        qid = r.data["id"]
        self.assertEqual(self.client.get("/api/questions", {"status": "pending"}).data["counts"]["pending"], 2)
        self.login("qayyum.maaz@usm.edu", "mentor")
        r = self.client.post(f"/api/questions/{qid}/reply", {"body": "Next to the quad."})
        self.assertEqual(r.data["status"], "answered")
        self.assertTrue(Question.objects.get(pk=qid).has_unread_reply)

    def test_mentor_views(self):
        self.login("qayyum.maaz@usm.edu", "mentor")
        r = self.client.get("/api/mentor/dashboard")
        self.assertEqual(r.data["stats"], {"students": 1, "questions": 3, "on_track": 1})
        r = self.client.get("/api/mentor/students", {"filter": "checkin"})
        self.assertEqual(r.data["results"], [])  # Sarim has no mentor yet, Chakiya is on track
        chakiya = User.objects.get(email="mckenzie.chakiya@usm.edu")
        r = self.client.get(f"/api/mentor/students/{chakiya.pk}")
        self.assertEqual([t["title"] for t in r.data["todo"]],
                         ["Get student ID", "Complete orientation", "Housing checklist"])
        self.assertEqual(self.client.post(f"/api/mentor/students/{chakiya.pk}/message",
                                          {"body": "Hi Chakiya"}).status_code, 201)

    def test_admin_flows(self):
        self.login("katel.manish@usm.edu", "admin")
        r = self.client.get("/api/admin/overview")
        self.assertEqual((r.data["students"], r.data["mentors"], r.data["unassigned"]), (2, 1, 1))
        sarim = User.objects.get(email="naveed.muhammad@usm.edu")
        maaz = User.objects.get(email="qayyum.maaz@usm.edu")
        self.client.post("/api/admin/assign", {"student": sarim.pk, "mentor": maaz.pk})
        self.assertEqual(len(self.client.get("/api/admin/unassigned").data["results"]), 0)
        r = self.client.post("/api/admin/tasks", {"title": "Buy textbooks", "due_date": "2026-08-25"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(StudentTask.objects.filter(title="Buy textbooks").count(), 2)
        self.client.post(f"/api/admin/people/{sarim.pk}/deactivate")
        sarim.refresh_from_db()
        self.assertFalse(sarim.is_active)
        r = self.client.post("/api/resources", {"title": "Dining", "topic": "academics", "content": "Eat well"})
        self.assertEqual(r.status_code, 201)

    def test_students_cannot_use_admin_api(self):
        self.login("mckenzie.chakiya@usm.edu", "student")
        self.assertEqual(self.client.get("/api/admin/overview").status_code, 403)
