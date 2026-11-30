"""Models for EagleStart.

I worked these out from our wireframes. There are 3 kinds of users:
- students: go through the pre-arrival checklist, ask their mentor stuff, read guides
- mentors: answer questions and keep an eye on their students' progress
- admins: manage the tasks, guides, people and who is mentoring who
"""
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class University(models.Model):
    name = models.CharField(max_length=200)

    class Meta:
        verbose_name_plural = "universities"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("An email is required")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        MENTOR = "mentor", "Mentor"
        ADMIN = "admin", "Admin"

    username = None
    email = models.EmailField("university email", unique=True)
    full_name = models.CharField(max_length=150)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)
    university = models.ForeignKey(University, null=True, blank=True, on_delete=models.SET_NULL, related_name="users")
    # only used for students - this is their mentor
    mentor = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="mentees", limit_choices_to={"role": "mentor"},
    )
    saved_resources = models.ManyToManyField("Resource", blank=True, related_name="saved_by")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    @property
    def initials(self):
        parts = [p for p in self.full_name.split() if p]
        return "".join(p[0] for p in parts[:2]).upper() or self.email[:2].upper()

    @property
    def first_name_display(self):
        return self.full_name.split()[0] if self.full_name else ""


class TaskTemplate(models.Model):
    """A task the admin gives to all students (like "Get student ID")."""

    class Audience(models.TextChoices):
        ALL_STUDENTS = "all", "All students"

    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name="task_templates")
    title = models.CharField(max_length=200)
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    assigned_to = models.CharField(max_length=10, choices=Audience.choices, default=Audience.ALL_STUDENTS)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "id"]

    def __str__(self):
        return self.title


class TemplateChecklistItem(models.Model):
    template = models.ForeignKey(TaskTemplate, on_delete=models.CASCADE, related_name="checklist")
    text = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]


class StudentTask(models.Model):
    """One task on one student's list - either copied from an admin task or one they added themselves."""

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    template = models.ForeignKey(TaskTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name="student_tasks")
    title = models.CharField(max_length=200)
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    completed_at = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["due_date", "id"]

    def __str__(self):
        return f"{self.title} ({self.student.full_name})"

    def set_status(self, status):
        self.status = status
        if status == self.Status.COMPLETED:
            self.completed_at = self.completed_at or timezone.localdate()
        else:
            self.completed_at = None

    @classmethod
    def copy_from_template(cls, template, student):
        task = cls.objects.create(
            student=student, template=template, title=template.title,
            due_date=template.due_date, notes=template.notes,
        )
        ChecklistItem.objects.bulk_create(
            ChecklistItem(task=task, text=i.text, order=i.order) for i in template.checklist.all()
        )
        return task


class ChecklistItem(models.Model):
    task = models.ForeignKey(StudentTask, on_delete=models.CASCADE, related_name="checklist")
    text = models.CharField(max_length=200)
    done = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]


class Question(models.Model):
    """A question a student asks their mentor (Ask a Mentor)."""

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="questions")
    mentor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="questions_received")
    title = models.CharField(max_length=200)
    related_task = models.ForeignKey(StudentTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="questions")
    created_at = models.DateTimeField(default=timezone.now)
    # turns on when the mentor replies and the student hasn't opened it yet (shows "New reply")
    has_unread_reply = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_answered(self):
        return self.messages.filter(author__role=User.Role.MENTOR).exists()

    @property
    def status(self):
        return "answered" if self.is_answered else "pending"


class QuestionMessage(models.Model):
    """The first message of a question plus every reply after it."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="question_messages")
    body = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at", "id"]


class DirectMessage(models.Model):
    """Message from a mentor to one of their students (the "Message Chakiya" screen)."""

    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class Resource(models.Model):
    """A campus guide in the Resource Center."""

    class Topic(models.TextChoices):
        HOUSING = "housing", "Housing"
        TRANSPORT = "transport", "Transport"
        ACADEMICS = "academics", "Academics"

    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=200)
    topic = models.CharField(max_length=20, choices=Topic.choices)
    # which icon the app shows for it: check, bus, cap or home
    icon = models.CharField(max_length=20, default="check")
    # plain text an admin types in on the "New guide" screen
    content = models.TextField(blank=True)
    # the seeded guides use sections instead, like this:
    # [{"heading": str, "body": str} | {"box_title": str, "bullets": [str]}]
    sections = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.title


class SupportRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="support_requests")
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
