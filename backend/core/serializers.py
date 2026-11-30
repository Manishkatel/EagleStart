from rest_framework import serializers

from .models import (
    ChecklistItem, Question, QuestionMessage, Resource, StudentTask,
    TaskTemplate, TemplateChecklistItem, User,
)


def task_progress(student):
    tasks = list(student.tasks.all())
    total = len(tasks)
    done = sum(1 for t in tasks if t.status == StudentTask.Status.COMPLETED)
    percent = int(done * 100 / total + 0.5) if total else 0  # round half up: 5/8 -> 63%
    return {"done": done, "total": total, "left": total - done, "percent": percent,
            "on_track": total == 0 or done * 2 >= total}


class UserSerializer(serializers.ModelSerializer):
    initials = serializers.CharField(read_only=True)
    university = serializers.CharField(source="university.name", default="", read_only=True)
    mentor = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "initials", "university", "mentor", "is_active"]
        read_only_fields = ["id", "role", "initials", "university", "mentor", "is_active"]

    def get_mentor(self, obj):
        if obj.mentor_id:
            return {"id": obj.mentor_id, "full_name": obj.mentor.full_name, "initials": obj.mentor.initials}
        return None


class PersonSerializer(UserSerializer):
    """Same as UserSerializer plus the extra stuff the admin/mentor lists need."""

    subtitle = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ["subtitle", "progress"]

    def get_subtitle(self, obj):
        if obj.role == User.Role.STUDENT:
            mentor = f"Mentor: {obj.mentor.full_name}" if obj.mentor_id else "No mentor yet"
            return f"Student · {mentor}"
        if obj.role == User.Role.MENTOR:
            n = obj.mentees.filter(is_active=True).count()
            return f"Mentor · {n} student{'s' if n != 1 else ''}"
        return "Admin"

    def get_progress(self, obj):
        return task_progress(obj) if obj.role == User.Role.STUDENT else None


class ChecklistItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChecklistItem
        fields = ["id", "text", "done"]


class StudentTaskSerializer(serializers.ModelSerializer):
    checklist = ChecklistItemSerializer(many=True, read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = StudentTask
        fields = ["id", "title", "due_date", "notes", "status", "status_label", "completed_at", "checklist"]
        read_only_fields = ["completed_at"]


class TemplateChecklistItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = TemplateChecklistItem
        fields = ["id", "text"]


class TaskTemplateSerializer(serializers.ModelSerializer):
    checklist = TemplateChecklistItemSerializer(many=True, read_only=True)
    assigned_to_label = serializers.CharField(source="get_assigned_to_display", read_only=True)

    class Meta:
        model = TaskTemplate
        fields = ["id", "title", "due_date", "notes", "assigned_to", "assigned_to_label", "checklist"]


class QuestionMessageSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()

    class Meta:
        model = QuestionMessage
        fields = ["id", "author", "body", "created_at"]

    def get_author(self, obj):
        return {"id": obj.author_id, "full_name": obj.author.full_name,
                "initials": obj.author.initials, "role": obj.author.role}


class QuestionSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)
    student = serializers.SerializerMethodField()
    related_task = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = ["id", "title", "status", "created_at", "has_unread_reply", "student", "related_task"]

    def get_student(self, obj):
        return {"id": obj.student_id, "full_name": obj.student.full_name, "initials": obj.student.initials}

    def get_related_task(self, obj):
        t = obj.related_task
        if not t:
            return None
        return {"id": t.id, "title": t.title, "due_date": t.due_date}


class QuestionDetailSerializer(QuestionSerializer):
    messages = QuestionMessageSerializer(many=True, read_only=True)

    class Meta(QuestionSerializer.Meta):
        fields = QuestionSerializer.Meta.fields + ["messages"]


class ResourceSerializer(serializers.ModelSerializer):
    topic_label = serializers.CharField(source="get_topic_display", read_only=True)
    saved = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ["id", "title", "topic", "topic_label", "icon", "content", "sections", "saved"]

    def get_saved(self, obj):
        user = self.context.get("request").user if self.context.get("request") else None
        return bool(user and user.is_authenticated and user.saved_resources.filter(pk=obj.pk).exists())
