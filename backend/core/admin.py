from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from . import models


@admin.register(models.User)
class UserAdmin(BaseUserAdmin):
    ordering = ["email"]
    list_display = ["email", "full_name", "role", "mentor", "is_active"]
    list_filter = ["role", "is_active"]
    search_fields = ["email", "full_name"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "role", "university", "mentor")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "full_name", "role", "password1", "password2")}),)


class TemplateChecklistInline(admin.TabularInline):
    model = models.TemplateChecklistItem


@admin.register(models.TaskTemplate)
class TaskTemplateAdmin(admin.ModelAdmin):
    list_display = ["title", "due_date", "university"]
    inlines = [TemplateChecklistInline]


class ChecklistInline(admin.TabularInline):
    model = models.ChecklistItem


@admin.register(models.StudentTask)
class StudentTaskAdmin(admin.ModelAdmin):
    list_display = ["title", "student", "status", "due_date"]
    list_filter = ["status"]
    inlines = [ChecklistInline]


class MessageInline(admin.TabularInline):
    model = models.QuestionMessage


@admin.register(models.Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["title", "student", "mentor", "created_at"]
    inlines = [MessageInline]


admin.site.register(models.University)
admin.site.register(models.Resource)
admin.site.register(models.DirectMessage)
admin.site.register(models.SupportRequest)
