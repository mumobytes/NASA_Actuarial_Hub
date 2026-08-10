from django.contrib import admin

from .models import (
    AcademicResource,
    AcademicResourceFile,
    Course,
    ResourceFile,
    ResourceType,
    Semester,
)


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("name", "number")
    ordering = ("number",)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "year_of_study",
        "semester",
        "is_active",
    )

    list_filter = (
        "year_of_study",
        "semester",
        "is_active",
    )

    search_fields = (
        "code",
        "name",
    )

    ordering = (
        "year_of_study",
        "semester",
        "name",
    )


@admin.register(ResourceType)
class ResourceTypeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "description",
    )

    search_fields = ("name",)


@admin.register(ResourceFile)
class ResourceFileAdmin(admin.ModelAdmin):
    list_display = (
        "original_name",
        "file_type",
        "file_size",
        "uploaded_by",
        "uploaded_at",
    )

    search_fields = ("original_name",)

    list_filter = (
        "file_type",
        "uploaded_at",
    )


@admin.register(AcademicResource)
class AcademicResourceAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "course",
        "resource_type",
        "exam_year",
        "is_verified",
        "uploaded_by",
        "created_at",
    )

    list_filter = (
        "resource_type",
        "is_verified",
        "course__year_of_study",
    )

    search_fields = (
        "title",
        "course__name",
        "course__code",
    )

    ordering = ("-created_at",)


@admin.register(AcademicResourceFile)
class AcademicResourceFileAdmin(admin.ModelAdmin):
    list_display = (
        "resource",
        "label",
        "file",
        "display_order",
    )

    list_filter = ("label",)

    search_fields = (
        "resource__title",
        "file__original_name",
    )

    ordering = (
        "resource",
        "display_order",
    )