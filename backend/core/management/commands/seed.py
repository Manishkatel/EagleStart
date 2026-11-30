"""Seed command - loads the demo data we use in class.

I made the names and tasks match our Figma screens so the demo looks the same as the design.
    python manage.py seed          # only adds data if the db is empty
    python manage.py seed --reset  # wipes everything and starts over (use before demo!)

Every demo account uses SEED_PASSWORD (it's also in the README).
"""
from datetime import date, datetime

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import (
    Question, QuestionMessage, Resource, StudentTask, TaskTemplate,
    TemplateChecklistItem, University, User,
)

SEED_PASSWORD = "Eagle2026!"

TASKS = [
    # (title, due date, checklist items)
    ("Join orientation group", date(2026, 8, 4), ["Pick your group"]),
    ("Pay enrollment deposit", date(2026, 8, 6), ["Confirm your payment"]),
    ("Submit immunization form", date(2026, 8, 8), ["Upload your records"]),
    ("Activate student email", date(2026, 8, 9), ["Sign in to your inbox"]),
    ("Set up university account", date(2026, 8, 10), ["Create your login"]),
    ("Get student ID", date(2026, 8, 18), ["Upload your photo"]),
    ("Complete orientation", date(2026, 8, 20),
     ["Review the welcome guide", "Finish orientation modules", "Submit your reflection"]),
    ("Housing checklist", date(2026, 8, 22), ["Review your lease"]),
]

RESOURCES = [
    {
        "title": "Move-in checklist", "topic": "housing", "icon": "check",
        "sections": [
            {"heading": "Before you pack",
             "body": "Confirm room details and arrival instructions. Check what’s provided and "
                     "coordinate shared items with your roommate."},
            {"box_title": "Pack the essentials",
             "bullets": ["Photo ID & housing documents", "Bedding, towels & toiletries",
                         "Chargers & study supplies"]},
            {"heading": "On arrival",
             "body": "Label boxes. Keep an overnight bag handy. Photograph the room and report "
                     "existing damage."},
        ],
    },
    {
        "title": "Getting around campus", "topic": "transport", "icon": "bus",
        "sections": [
            {"heading": "Campus shuttle",
             "body": "Shuttles stop at every residence hall and run on a loop from early morning "
                     "until late evening. Check the live map in the campus app."},
            {"heading": "Parking and bikes",
             "body": "Register your bike or car with campus safety before the first week of "
                     "classes, and use marked racks and lots only."},
        ],
    },
    {
        "title": "First class schedule", "topic": "academics", "icon": "cap",
        "sections": [
            {"heading": "Choose your classes",
             "body": "Start with required courses, then fill in electives that fit your interests "
                     "and leave time between classes to get across campus."},
            {"heading": "Before registration",
             "body": "Check your registration time and meet your advisor so your plan is "
                     "approved before your window opens."},
        ],
    },
    {
        "title": "Housing lease", "topic": "housing", "icon": "home",
        "sections": [
            {"heading": "What to check",
             "body": "Review your move-in date, deposit, utilities and who to contact for "
                     "repairs before you sign."},
            {"heading": "Before you sign",
             "body": "Ask for anything unclear in writing, and keep a copy of the signed lease "
                     "for your records."},
        ],
    },
]


def aware(y, m, d, h=10):
    return timezone.make_aware(datetime(y, m, d, h, 0))


class Command(BaseCommand):
    help = "Load the sample university, people, tasks, questions and guides from the wireframes."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing app data first.")

    @transaction.atomic
    def handle(self, *args, reset=False, **opts):
        if reset:
            User.objects.all().delete()
            University.objects.all().delete()
        elif University.objects.exists():
            self.stdout.write("Data already present; use --reset to reload.")
            return

        uni = University.objects.create(name="University of Southern Mississippi")

        def make(name, email, role, mentor=None):
            return User.objects.create_user(email=email, password=SEED_PASSWORD, full_name=name,
                                            role=role, university=uni, mentor=mentor)

        admin = make("Manish Katel", "katel.manish@usm.edu", User.Role.ADMIN)
        admin.is_staff = admin.is_superuser = True  # can also use /django-admin/
        admin.save()
        maaz = make("Maaz Qayyum", "qayyum.maaz@usm.edu", User.Role.MENTOR)

        chakiya = make("Chakiya McKenzie", "mckenzie.chakiya@usm.edu", User.Role.STUDENT, maaz)
        # Sarim starts with no mentor on purpose so we can show "Assign mentors" in the admin demo
        sarim = make("Muhammad Sarim Naveed", "naveed.muhammad@usm.edu", User.Role.STUDENT)

        templates = {}
        for title, due, checklist in TASKS:
            t = TaskTemplate.objects.create(university=uni, title=title, due_date=due)
            for i, text in enumerate(checklist):
                TemplateChecklistItem.objects.create(template=t, text=text, order=i)
            templates[title] = t

        for student in [chakiya, sarim]:
            for t in templates.values():
                StudentTask.copy_from_template(t, student)

        def complete(student, titles):
            for task in student.tasks.filter(title__in=titles):
                task.status = StudentTask.Status.COMPLETED
                task.completed_at = task.due_date
                task.checklist.update(done=True)
                task.save()

        # Chakiya: 5 of 8 done, orientation is in progress with the first item checked (same as the mockup)
        complete(chakiya, ["Join orientation group", "Pay enrollment deposit", "Submit immunization form",
                        "Activate student email", "Set up university account"])
        orient = chakiya.tasks.get(title="Complete orientation")
        orient.status = StudentTask.Status.IN_PROGRESS
        orient.save()
        first = orient.checklist.first()
        first.done = True
        first.save()
        # Sarim is behind (2 of 8) so he shows up under "Check in" once he has a mentor
        complete(sarim, [t[0] for t in TASKS[:2]])

        def ask(student, title, body, when, reply=None, reply_when=None, task=None, unread=False):
            q = Question.objects.create(student=student, mentor=student.mentor, title=title,
                                        created_at=when, has_unread_reply=unread,
                                        related_task=student.tasks.get(title=task) if task else None)
            QuestionMessage.objects.create(question=q, author=student, body=body, created_at=when)
            if reply:
                QuestionMessage.objects.create(question=q, author=student.mentor, body=reply,
                                               created_at=reply_when or when)
            return q

        ask(chakiya, "Where do I activate my account?", "Where do I activate my university account?",
            aware(2026, 8, 10),
            reply="Go to the university portal and choose Activate account, then follow the steps.",
            reply_when=aware(2026, 8, 10, 14), task="Set up university account")
        ask(chakiya, "What should I check in my lease?", "What should I check in my lease before signing?",
            aware(2026, 8, 11), task="Housing checklist")
        ask(chakiya, "Can I get my ID before move-in?", "Can I request my student ID before move-in?",
            aware(2026, 8, 12),
            reply="Yes. Open “Get your student ID” in your checklist and follow the photo instructions.",
            reply_when=aware(2026, 8, 12, 15), task="Get student ID", unread=True)
        ask(sarim, "How do I plan my first schedule?", "How do I plan my first class schedule?",
            aware(2026, 8, 12, 11))

        for r in RESOURCES:
            Resource.objects.create(university=uni, **r)
        chakiya.saved_resources.add(*Resource.objects.filter(title__in=["Move-in checklist", "First class schedule"]))

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {User.objects.count()} accounts (password: {SEED_PASSWORD}), "
            f"{TaskTemplate.objects.count()} tasks, {Question.objects.count()} questions, "
            f"{Resource.objects.count()} guides."))
