from pathlib import Path
import re
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from academics.models import (
    AcademicResource,
    AcademicResourceFile,
    Course,
    ResourceFile,
    ResourceType,
    Semester,
)


class Command(BaseCommand):
    help = "Import UoN past papers from the NARC directory."

    def add_arguments(self, parser):
        parser.add_argument(
            "source",
            type=str,
            help="Path to the NARC Past papers directory.",
        )

        parser.add_argument(
            "--commit",
            action="store_true",
            help="Actually write records and copy files.",
        )

    def handle(self, *args, **options):
        source = Path(options["source"])
        commit = options["commit"]

        if not source.exists():
            self.stdout.write(
                self.style.ERROR(
                    f"Directory does not exist: {source}"
                )
            )
            return

        if not source.is_dir():
            self.stdout.write(
                self.style.ERROR(
                    f"Path is not a directory: {source}"
                )
            )
            return

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "NASA Actuarial Hub — UoN Past Paper Importer"
            )
        )
        self.stdout.write("=" * 70)
        self.stdout.write(f"Source: {source}")
        self.stdout.write(
            f"Mode: {'IMPORT' if commit else 'DRY RUN'}"
        )
        self.stdout.write("")

        if not commit:
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN — no database records or files will be created."
                )
            )
            self.stdout.write("")

        summary = {
            "courses": 0,
            "files": 0,
            "imported": 0,
            "skipped": 0,
            "unknown_year": 0,
            "invalid_courses": 0,
        }

        operations = []

        for year_dir in sorted(source.iterdir()):
            if not year_dir.is_dir():
                continue

            year_match = re.search(
                r"Year\s+(\d+)",
                year_dir.name,
                re.IGNORECASE,
            )

            if not year_match:
                continue

            year = int(year_match.group(1))

            self.stdout.write(
                self.style.HTTP_INFO(
                    f"YEAR {year}"
                )
            )

            for semester_dir in sorted(year_dir.iterdir()):
                if not semester_dir.is_dir():
                    continue

                semester_match = re.search(
                    r"Sem\s*(\d+)",
                    semester_dir.name,
                    re.IGNORECASE,
                )

                if not semester_match:
                    continue

                semester_number = int(
                    semester_match.group(1)
                )

                self.stdout.write(
                    f"  Semester {semester_number}"
                )

                for course_dir in sorted(
                    semester_dir.iterdir()
                ):
                    if not course_dir.is_dir():
                        continue

                    course_match = re.match(
                        r"([A-Za-z]+\d+)\s+(.+)",
                        course_dir.name,
                    )

                    if not course_match:
                        summary["invalid_courses"] += 1

                        self.stdout.write(
                            self.style.WARNING(
                                f"    Could not parse course folder: "
                                f"{course_dir.name}"
                            )
                        )
                        continue

                    course_code = course_match.group(1).upper()
                    course_name = course_match.group(2).strip()

                    pdf_files = sorted(
                        course_dir.glob("*.pdf")
                    )

                    summary["courses"] += 1
                    summary["files"] += len(pdf_files)

                    self.stdout.write(
                        f"    {course_code} — {course_name}"
                    )

                    if not pdf_files:
                        continue

                    for pdf_file in pdf_files:
                        exam_year = self.extract_year(
                            pdf_file.name
                        )

                        if exam_year is None:
                            summary["unknown_year"] += 1

                            self.stdout.write(
                                self.style.WARNING(
                                    f"      {pdf_file.name} "
                                    f"[exam year: UNKNOWN]"
                                )
                            )
                        else:
                            self.stdout.write(
                                f"      {pdf_file.name} "
                                f"[exam year: {exam_year}]"
                            )

                        operations.append(
                            {
                                "year_of_study": year,
                                "semester_number": semester_number,
                                "course_code": course_code,
                                "course_name": course_name,
                                "pdf_file": pdf_file,
                                "exam_year": exam_year,
                            }
                        )

        self.stdout.write("")
        self.stdout.write("=" * 70)
        self.stdout.write("IMPORT SUMMARY")
        self.stdout.write("=" * 70)

        self.stdout.write(
            f"Courses found:       {summary['courses']}"
        )
        self.stdout.write(
            f"PDF files found:     {summary['files']}"
        )
        self.stdout.write(
            f"Unknown exam years:  {summary['unknown_year']}"
        )
        self.stdout.write(
            f"Invalid folders:     {summary['invalid_courses']}"
        )

        if not commit:
            self.stdout.write("")
            self.stdout.write(
                self.style.SUCCESS(
                    "DRY RUN COMPLETE — no database changes were made."
                )
            )
            return

        self.stdout.write("")
        self.stdout.write(
            self.style.WARNING(
                "Starting database import..."
            )
        )

        with transaction.atomic():
            resource_type, _ = ResourceType.objects.get_or_create(
                name="Past Paper",
                defaults={
                    "description": "University of Nairobi examination past papers."
                },
            )

            for operation in operations:
                semester, _ = Semester.objects.get_or_create(
                    number=operation["semester_number"],
                    defaults={
                        "name": (
                            f"Semester "
                            f"{operation['semester_number']}"
                        )
                    },
                )

                course, created = Course.objects.get_or_create(
                    code=operation["course_code"],
                    defaults={
                        "name": operation["course_name"],
                        "year_of_study": operation[
                            "year_of_study"
                        ],
                        "semester": semester,
                    },
                )

                if not created:
                    changed = False

                    if course.name != operation["course_name"]:
                        course.name = operation["course_name"]
                        changed = True

                    if course.year_of_study != operation[
                        "year_of_study"
                    ]:
                        course.year_of_study = operation[
                            "year_of_study"
                        ]
                        changed = True

                    if course.semester_id != semester.id:
                        course.semester = semester
                        changed = True

                    if changed:
                        course.save()

                title = operation["pdf_file"].stem

                resource, resource_created = (
                    AcademicResource.objects.get_or_create(
                        course=course,
                        title=title,
                        exam_year=operation["exam_year"],
                        resource_type=resource_type,
                        defaults={
                            "description": (
                                f"UoN past paper for "
                                f"{course.name}."
                            )
                        },
                    )
                )

                destination_dir = (
                    Path(settings.MEDIA_ROOT)
                    / "academic_resources"
                    / course.code
                )

                destination_dir.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                destination = (
                    destination_dir
                    / operation["pdf_file"].name
                )

                if not destination.exists():
                    shutil.copy2(
                        operation["pdf_file"],
                        destination,
                    )

                relative_path = destination.relative_to(
                    settings.MEDIA_ROOT
                )

                resource_file, file_created = (
                    ResourceFile.objects.get_or_create(
                        original_name=operation[
                            "pdf_file"
                        ].name,
                        defaults={
                            "file": str(relative_path),
                            "file_type": "pdf",
                            "file_size": destination.stat().st_size,
                        },
                    )
                )

                AcademicResourceFile.objects.get_or_create(
                    resource=resource,
                    file=resource_file,
                    defaults={
                        "label": "Question Paper",
                        "display_order": 0,
                    },
                )

                if resource_created or file_created:
                    summary["imported"] += 1
                else:
                    summary["skipped"] += 1

        self.stdout.write("")
        self.stdout.write("=" * 70)
        self.stdout.write(
            self.style.SUCCESS(
                "IMPORT COMPLETE"
            )
        )
        self.stdout.write("=" * 70)

        self.stdout.write(
            f"Resources created: {summary['imported']}"
        )
        self.stdout.write(
            f"Existing resources skipped: {summary['skipped']}"
        )

    @staticmethod
    def extract_year(filename):
        matches = re.findall(
            r"(19\d{2}|20\d{2})",
            filename,
        )

        if not matches:
            return None

        return int(matches[-1])