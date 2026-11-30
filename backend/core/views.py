"""API views for the Kivy app (Django REST Framework).

Everything lives under /api/. I'm using DRF token auth - the app logs in through
/auth/login (or /auth/signup), gets a token back and sends it as
`Authorization: Token <key>` on every request after that.
"""
from datetime import date

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import (
    DirectMessage, Question, QuestionMessage, Resource,
    StudentTask, SupportRequest, TaskTemplate, TemplateChecklistItem,
    University, User,
)
from .serializers import (
    PersonSerializer, QuestionDetailSerializer, QuestionSerializer,
    ResourceSerializer, StudentTaskSerializer, TaskTemplateSerializer,
    UserSerializer, task_progress,
)


# ===== helpers =====

def require_role(user, *roles):
    if user.role not in roles:
        raise PermissionDenied("Your account can't do that.")


def parse_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({"due_date": "Use the format YYYY-MM-DD."})


def required_text(data, field, label):
    value = (data.get(field) or "").strip()
    if not value:
        raise ValidationError({field: f"{label} is required."})
    return value


def send_reset_email(user):
    send_mail(
        "Reset your EagleStart password",
        f"Hi {user.first_name_display},\n\nUse this link to reset your password: "
        f"http://127.0.0.1:8000/reset/{user.pk}/\n",
        None, [user.email], fail_silently=True,
    )


# ===== auth =====

@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    email = (request.data.get("email") or "").strip().lower()
    password = request.data.get("password") or ""
    role = request.data.get("role")
    user = authenticate(request, username=email, password=password)
    if not user:
        # authenticate() also gives None for deactivated users, so I check that to show a better message
        inactive = User.objects.filter(email=email, is_active=False).exists()
        msg = "This account has been deactivated." if inactive else "Email or password is incorrect."
        return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)
    if role and user.role != role:
        return Response({"detail": f"This account is a {user.get_role_display().lower()} account. "
                                   f"Choose {user.get_role_display()} above."},
                        status=status.HTTP_400_BAD_REQUEST)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
@permission_classes([AllowAny])
def signup(request):
    data = request.data
    full_name = required_text(data, "full_name", "Full name")
    email = required_text(data, "email", "University email").lower()
    password = data.get("password") or ""
    role = data.get("role") or User.Role.STUDENT
    if role not in (User.Role.STUDENT, User.Role.MENTOR):
        raise ValidationError({"role": "Choose Student or Mentor."})
    if not data.get("agree_terms"):
        raise ValidationError({"agree_terms": "Agree to Terms & Privacy to create your account."})
    if User.objects.filter(email=email).exists():
        raise ValidationError({"email": "An account with this email already exists."})
    try:
        validate_password(password)
    except DjangoValidationError as e:
        raise ValidationError({"password": " ".join(e.messages)})
    university = University.objects.first() or University.objects.create(name="University of Southern Mississippi")
    user = User.objects.create_user(email=email, password=password, full_name=full_name,
                                    role=role, university=university)
    if role == User.Role.STUDENT:
        for template in university.task_templates.all():
            StudentTask.copy_from_template(template, user)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset(request):
    email = required_text(request.data, "email", "University email").lower()
    user = User.objects.filter(email=email, is_active=True).first()
    if user:
        send_reset_email(user)
    # always say the same thing so nobody can use this to check which emails have accounts
    return Response({"detail": f"We sent a reset link to {email}."})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def change_password(request):
    user = request.user
    current = request.data.get("current_password") or ""
    new = request.data.get("new_password") or ""
    confirm = request.data.get("confirm_password") or ""
    if not user.check_password(current):
        raise ValidationError({"current_password": "Current password is incorrect."})
    if new != confirm:
        raise ValidationError({"confirm_password": "New passwords don't match."})
    try:
        validate_password(new, user)
    except DjangoValidationError as e:
        raise ValidationError({"new_password": " ".join(e.messages)})
    user.set_password(new)
    user.save()
    return Response({"detail": "Password updated"})


@api_view(["GET", "PATCH"])
def me(request):
    user = request.user
    if request.method == "PATCH":
        if "full_name" in request.data:
            user.full_name = required_text(request.data, "full_name", "Full name")
        if "email" in request.data:
            email = required_text(request.data, "email", "University email").lower()
            if User.objects.filter(email=email).exclude(pk=user.pk).exists():
                raise ValidationError({"email": "That email is already in use."})
            user.email = email
        user.save()
    data = UserSerializer(user).data
    if user.role == User.Role.ADMIN and user.university:
        uni = user.university
        data["stats"] = {
            "students": uni.users.filter(role=User.Role.STUDENT, is_active=True).count(),
            "mentors": uni.users.filter(role=User.Role.MENTOR, is_active=True).count(),
        }
    return Response(data)


@api_view(["POST"])
def help_request(request):
    message = required_text(request.data, "message", "Message")
    SupportRequest.objects.create(user=request.user, message=message)
    send_mail("EagleStart support request", f"From {request.user.email}:\n\n{message}",
              None, ["support@eaglestart.local"], fail_silently=True)
    return Response({"detail": "Support will reply to your university email."}, status=status.HTTP_201_CREATED)


# ===== student =====

@api_view(["GET"])
def student_dashboard(request):
    user = request.user
    require_role(user, User.Role.STUDENT)
    upcoming = user.tasks.exclude(status=StudentTask.Status.COMPLETED).order_by("due_date", "id")
    latest_reply = (QuestionMessage.objects
                    .filter(question__student=user, author__role=User.Role.MENTOR)
                    .order_by("-created_at").first())
    unread = user.questions.filter(has_unread_reply=True).count()
    return Response({
        "user": UserSerializer(user).data,
        "progress": task_progress(user),
        "next_tasks": StudentTaskSerializer(upcoming[:2], many=True).data,
        "next_count": upcoming.count(),
        "mentor_card": {
            "mentor": UserSerializer(user.mentor).data if user.mentor_id else None,
            "unread_replies": unread,
            "latest_reply": latest_reply.body if latest_reply else "",
            "latest_question_id": latest_reply.question_id if latest_reply else None,
        },
    })


@api_view(["GET", "POST"])
def tasks(request):
    user = request.user
    require_role(user, User.Role.STUDENT)
    if request.method == "POST":
        title = required_text(request.data, "title", "Task name")
        task = StudentTask.objects.create(student=user, title=title,
                                          due_date=parse_date(request.data.get("due_date")),
                                          notes=request.data.get("notes") or "")
        return Response(StudentTaskSerializer(task).data, status=status.HTTP_201_CREATED)

    qs = user.tasks.all()
    flt = request.query_params.get("filter", "all")
    if flt == "todo":
        qs = qs.exclude(status=StudentTask.Status.COMPLETED)
    elif flt == "done":
        qs = qs.filter(status=StudentTask.Status.COMPLETED)
    q = request.query_params.get("q")
    if q:
        qs = qs.filter(title__icontains=q)
    sort = request.query_params.get("sort", "due")
    qs = qs.order_by("title", "id") if sort == "name" else qs.order_by("due_date", "id")
    all_tasks = user.tasks.all()
    return Response({
        "progress": task_progress(user),
        "counts": {
            "all": all_tasks.count(),
            "todo": all_tasks.exclude(status=StudentTask.Status.COMPLETED).count(),
            "done": all_tasks.filter(status=StudentTask.Status.COMPLETED).count(),
        },
        "results": StudentTaskSerializer(qs, many=True).data,
    })


@api_view(["GET", "PATCH", "DELETE"])
def task_detail(request, pk):
    user = request.user
    require_role(user, User.Role.STUDENT)
    task = get_object_or_404(StudentTask, pk=pk, student=user)
    if request.method == "DELETE":
        task.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        data = request.data
        if "title" in data:
            task.title = required_text(data, "title", "Task name")
        if "due_date" in data:
            task.due_date = parse_date(data["due_date"])
        if "notes" in data:
            task.notes = data.get("notes") or ""
        if "checklist" in data:
            # comes in like {"<item id>": true/false, ...}
            for item in task.checklist.all():
                key = str(item.id)
                if key in data["checklist"]:
                    item.done = bool(data["checklist"][key])
                    item.save(update_fields=["done"])
        if "status" in data:
            if data["status"] not in StudentTask.Status.values:
                raise ValidationError({"status": "Unknown status."})
            task.set_status(data["status"])
        task.save()
    return Response(StudentTaskSerializer(task).data)


# ===== questions =====

def visible_questions(user):
    if user.role == User.Role.STUDENT:
        return Question.objects.filter(student=user)
    if user.role == User.Role.MENTOR:
        return Question.objects.filter(mentor=user)
    return Question.objects.filter(student__university=user.university)


def filter_questions(qs, status_filter):
    answered_ids = QuestionMessage.objects.filter(author__role=User.Role.MENTOR).values("question_id")
    if status_filter == "pending":
        return qs.exclude(id__in=answered_ids)
    if status_filter == "answered":
        return qs.filter(id__in=answered_ids)
    return qs


@api_view(["GET", "POST"])
def questions(request):
    user = request.user
    if request.method == "POST":
        require_role(user, User.Role.STUDENT)
        title = required_text(request.data, "title", "Your question")
        details = (request.data.get("details") or "").strip()
        related = None
        if request.data.get("related_task"):
            related = user.tasks.filter(pk=request.data["related_task"]).first()
        question = Question.objects.create(student=user, mentor=user.mentor, title=title, related_task=related)
        QuestionMessage.objects.create(question=question, author=user, body=details or title)
        return Response(QuestionDetailSerializer(question).data, status=status.HTTP_201_CREATED)

    qs = visible_questions(user).select_related("student", "related_task")
    base = list(qs)
    pending = sum(1 for q in base if q.status == "pending")
    results = filter_questions(qs, request.query_params.get("status", "all"))
    payload = {
        "counts": {"all": len(base), "pending": pending, "answered": len(base) - pending},
        "results": QuestionSerializer(results, many=True).data,
    }
    if user.role == User.Role.STUDENT:
        payload["mentor"] = UserSerializer(user.mentor).data if user.mentor_id else None
    return Response(payload)


@api_view(["GET"])
def question_detail(request, pk):
    question = get_object_or_404(visible_questions(request.user), pk=pk)
    if request.user.role == User.Role.STUDENT and question.has_unread_reply:
        question.has_unread_reply = False
        question.save(update_fields=["has_unread_reply"])
    return Response(QuestionDetailSerializer(question).data)


@api_view(["POST"])
def question_reply(request, pk):
    user = request.user
    question = get_object_or_404(visible_questions(user), pk=pk)
    require_role(user, User.Role.STUDENT, User.Role.MENTOR)
    body = required_text(request.data, "body", "Reply")
    QuestionMessage.objects.create(question=question, author=user, body=body)
    if user.role == User.Role.MENTOR:
        question.has_unread_reply = True
        question.save(update_fields=["has_unread_reply"])
    return Response(QuestionDetailSerializer(question).data, status=status.HTTP_201_CREATED)


# ===== resources =====

def university_resources(user):
    return Resource.objects.filter(university=user.university)


@api_view(["GET", "POST"])
def resources(request):
    user = request.user
    if request.method == "POST":
        require_role(user, User.Role.ADMIN)
        title = required_text(request.data, "title", "Title")
        topic = request.data.get("topic") or Resource.Topic.HOUSING
        if topic not in Resource.Topic.values:
            raise ValidationError({"topic": "Choose Housing, Transport or Academics."})
        content = required_text(request.data, "content", "Content")
        icon = {"housing": "home", "transport": "bus", "academics": "cap"}[topic]
        res = Resource.objects.create(university=user.university, title=title, topic=topic,
                                      icon=icon, content=content)
        return Response(ResourceSerializer(res, context={"request": request}).data, status=status.HTTP_201_CREATED)

    qs = university_resources(user)
    topic = request.query_params.get("topic")
    if topic and topic != "all":
        qs = qs.filter(topic=topic)
    q = request.query_params.get("q")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(topic__icontains=q) | Q(content__icontains=q))
    if request.query_params.get("saved"):
        qs = qs.filter(saved_by=user)
    return Response({
        "total": university_resources(user).count(),
        "results": ResourceSerializer(qs, many=True, context={"request": request}).data,
    })


@api_view(["GET", "DELETE"])
def resource_detail(request, pk):
    res = get_object_or_404(university_resources(request.user), pk=pk)
    if request.method == "DELETE":
        require_role(request.user, User.Role.ADMIN)
        res.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(ResourceSerializer(res, context={"request": request}).data)


@api_view(["POST"])
def resource_save(request, pk):
    res = get_object_or_404(university_resources(request.user), pk=pk)
    if request.user.saved_resources.filter(pk=pk).exists():
        request.user.saved_resources.remove(res)
    else:
        request.user.saved_resources.add(res)
    return Response(ResourceSerializer(res, context={"request": request}).data)


# ===== mentor =====

def mentor_students(mentor):
    return mentor.mentees.filter(is_active=True, role=User.Role.STUDENT).order_by("full_name")


@api_view(["GET"])
def mentor_dashboard(request):
    user = request.user
    require_role(user, User.Role.MENTOR)
    students = list(mentor_students(user))
    on_track = sum(1 for s in students if task_progress(s)["on_track"])
    pending = filter_questions(Question.objects.filter(mentor=user), "pending")
    return Response({
        "user": UserSerializer(user).data,
        "stats": {"students": len(students), "questions": Question.objects.filter(mentor=user).count(),
                  "on_track": on_track},
        "pending_questions": QuestionSerializer(pending[:3], many=True).data,
        "students": PersonSerializer(students[:3], many=True).data,
    })


@api_view(["GET"])
def mentor_student_list(request):
    user = request.user
    require_role(user, User.Role.MENTOR)
    students = mentor_students(user)
    q = request.query_params.get("q")
    if q:
        students = students.filter(Q(full_name__icontains=q) | Q(email__icontains=q))
    data = PersonSerializer(students, many=True).data
    on_track = [s for s in data if s["progress"]["on_track"]]
    check_in = [s for s in data if not s["progress"]["on_track"]]
    flt = request.query_params.get("filter", "all")
    results = on_track if flt == "track" else check_in if flt == "checkin" else data
    return Response({"counts": {"all": len(data), "track": len(on_track), "checkin": len(check_in)},
                     "results": results})


@api_view(["GET"])
def mentor_student_detail(request, pk):
    user = request.user
    require_role(user, User.Role.MENTOR)
    student = get_object_or_404(mentor_students(user), pk=pk)
    todo = student.tasks.exclude(status=StudentTask.Status.COMPLETED)
    data = PersonSerializer(student).data
    data["todo"] = StudentTaskSerializer(todo, many=True).data
    return Response(data)


@api_view(["POST"])
def mentor_message_student(request, pk):
    user = request.user
    require_role(user, User.Role.MENTOR)
    student = get_object_or_404(mentor_students(user), pk=pk)
    body = required_text(request.data, "body", "Message")
    DirectMessage.objects.create(sender=user, recipient=student, body=body)
    return Response({"detail": f"{student.first_name_display} will see it in their inbox."},
                    status=status.HTTP_201_CREATED)


# ===== admin =====

def university_people(admin):
    return User.objects.filter(university=admin.university).exclude(role=User.Role.ADMIN)


@api_view(["GET"])
def admin_overview(request):
    user = request.user
    require_role(user, User.Role.ADMIN)
    people = university_people(user)
    students = people.filter(role=User.Role.STUDENT, is_active=True)
    total = done = 0
    for s in students:
        p = task_progress(s)
        total += p["total"]
        done += p["done"]
    return Response({
        "university": user.university.name if user.university else "",
        "students": students.count(),
        "mentors": people.filter(role=User.Role.MENTOR, is_active=True).count(),
        "progress": int(done * 100 / total + 0.5) if total else 0,
        "unassigned": students.filter(mentor__isnull=True).count(),
        "tasks": TaskTemplate.objects.filter(university=user.university).count(),
        "resources": university_resources(user).count(),
        "accounts": User.objects.filter(university=user.university).count(),
    })


@api_view(["GET"])
def admin_people(request):
    user = request.user
    require_role(user, User.Role.ADMIN)
    people = university_people(user).select_related("mentor")
    q = request.query_params.get("q")
    if q:
        people = people.filter(Q(full_name__icontains=q) | Q(email__icontains=q))
    counts = {"all": people.count(),
              "students": people.filter(role=User.Role.STUDENT).count(),
              "mentors": people.filter(role=User.Role.MENTOR).count()}
    role = request.query_params.get("role")
    if role in ("student", "mentor"):
        people = people.filter(role=role)
    people = people.order_by("-role", "full_name")  # students first, then mentors
    return Response({"counts": counts, "results": PersonSerializer(people, many=True).data})


@api_view(["GET"])
def admin_person(request, pk):
    require_role(request.user, User.Role.ADMIN)
    person = get_object_or_404(university_people(request.user), pk=pk)
    return Response(PersonSerializer(person).data)


@api_view(["POST"])
def admin_person_reset(request, pk):
    require_role(request.user, User.Role.ADMIN)
    person = get_object_or_404(university_people(request.user), pk=pk)
    send_reset_email(person)
    return Response({"detail": f"{person.full_name} will get an email with a link."})


@api_view(["POST"])
def admin_person_deactivate(request, pk):
    require_role(request.user, User.Role.ADMIN)
    person = get_object_or_404(university_people(request.user), pk=pk)
    person.is_active = request.data.get("active", False) in (True, "true", "1")
    person.save(update_fields=["is_active"])
    Token.objects.filter(user=person).delete()
    return Response(PersonSerializer(person).data)


@api_view(["GET"])
def admin_unassigned(request):
    require_role(request.user, User.Role.ADMIN)
    students = university_people(request.user).filter(role=User.Role.STUDENT, is_active=True,
                                                      mentor__isnull=True).order_by("id")
    return Response({"results": PersonSerializer(students, many=True).data})


@api_view(["GET"])
def admin_mentors(request):
    require_role(request.user, User.Role.ADMIN)
    mentors = university_people(request.user).filter(role=User.Role.MENTOR, is_active=True).order_by("full_name")
    return Response({"results": PersonSerializer(mentors, many=True).data})


@api_view(["POST"])
def admin_assign(request):
    require_role(request.user, User.Role.ADMIN)
    people = university_people(request.user)
    student = get_object_or_404(people, pk=request.data.get("student"), role=User.Role.STUDENT)
    mentor = get_object_or_404(people, pk=request.data.get("mentor"), role=User.Role.MENTOR)
    student.mentor = mentor
    student.save(update_fields=["mentor"])
    # if the student asked anything before they had a mentor, give those questions to the new mentor
    student.questions.filter(mentor__isnull=True).update(mentor=mentor)
    return Response({"detail": f"{student.full_name} can now message their mentor."})


@api_view(["GET", "POST"])
def admin_tasks(request):
    user = request.user
    require_role(user, User.Role.ADMIN)
    if request.method == "POST":
        title = required_text(request.data, "title", "Task name")
        template = TaskTemplate.objects.create(
            university=user.university, title=title, due_date=parse_date(request.data.get("due_date")),
            notes=request.data.get("notes") or "",
        )
        for i, text in enumerate(request.data.get("checklist") or []):
            TemplateChecklistItem.objects.create(template=template, text=text, order=i)
        for student in university_people(user).filter(role=User.Role.STUDENT):
            StudentTask.copy_from_template(template, student)
        return Response(TaskTemplateSerializer(template).data, status=status.HTTP_201_CREATED)
    templates = TaskTemplate.objects.filter(university=user.university).order_by("-due_date", "id")
    return Response({"results": TaskTemplateSerializer(templates, many=True).data})


@api_view(["GET", "PATCH", "DELETE"])
def admin_task_detail(request, pk):
    user = request.user
    require_role(user, User.Role.ADMIN)
    template = get_object_or_404(TaskTemplate, pk=pk, university=user.university)
    if request.method == "DELETE":
        template.student_tasks.all().delete()
        template.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PATCH":
        data = request.data
        if "title" in data:
            template.title = required_text(data, "title", "Task name")
        if "due_date" in data:
            template.due_date = parse_date(data["due_date"])
        if "notes" in data:
            template.notes = data.get("notes") or ""
        template.save()
        # update every student's copy too so they see the admin's change
        template.student_tasks.update(title=template.title, due_date=template.due_date)
    return Response(TaskTemplateSerializer(template).data)
