from django.conf import settings
from django.db import models


class Semester(models.Model):
    number = models.PositiveSmallIntegerField(unique=True)
    name = models.CharField(max_length=50)

    class Meta:
        ordering = ["number"]
        verbose_name = "Semester"
        verbose_name_plural = "Semesters"

    def __str__(self):
        return self.name


class Course(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=255)
    year_of_study = models.PositiveSmallIntegerField()
    semester = models.ForeignKey(
        Semester,
        on_delete=models.PROTECT,
        related_name="courses",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["year_of_study", "semester", "name"]
        verbose_name = "Course"
        verbose_name_plural = "Courses"

    def __str__(self):
        return f"{self.code} — {self.name}"


class ResourceType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Resource Type"
        verbose_name_plural = "Resource Types"

    def __str__(self):
        return self.name


class ResourceFile(models.Model):
    file = models.FileField(upload_to="academic_resources/")
    original_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20)
    file_size = models.PositiveBigIntegerField(default=0)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_academic_files",
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "Resource File"
        verbose_name_plural = "Resource Files"

    def __str__(self):
        return self.original_name


class AcademicResource(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="resources",
    )

    title = models.CharField(max_length=255)

    exam_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    resource_type = models.ForeignKey(
        ResourceType,
        on_delete=models.PROTECT,
        related_name="academic_resources",
    )

    description = models.TextField(blank=True)

    is_verified = models.BooleanField(default=False)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_academic_resources",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Academic Resource"
        verbose_name_plural = "Academic Resources"

        constraints = [
            models.UniqueConstraint(
                fields=["course", "title", "exam_year", "resource_type"],
                name="unique_academic_resource",
            )
        ]

    def __str__(self):
        return self.title

class AcademicResourceFile(models.Model):
    resource = models.ForeignKey(
        AcademicResource,
        on_delete=models.CASCADE,
        related_name="files",
    )

    file = models.ForeignKey(
        ResourceFile,
        on_delete=models.PROTECT,
        related_name="academic_resource_links",
    )

    label = models.CharField(
        max_length=100,
        blank=True,
    )

    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = "Academic Resource File"
        verbose_name_plural = "Academic Resource Files"

        constraints = [
            models.UniqueConstraint(
                fields=["resource", "file"],
                name="unique_academic_resource_file",
            )
        ]

    def __str__(self):
        if self.label:
            return f"{self.resource.title} — {self.label}"

        return f"{self.resource.title} — {self.file.original_name}"