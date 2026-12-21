from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


def validate_pdf_resume(file):
    if not file.name.lower().endswith('.pdf'):
        raise ValidationError('Only PDF files are allowed for resumes.')
    if file.size > 5 * 1024 * 1024:
        raise ValidationError('Resume file size cannot exceed 5 MB.')


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = 'STUDENT', 'Student'
        RECRUITER = 'RECRUITER', 'Recruiter'
        ADMIN = 'ADMIN', 'Placement Admin'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_recruiter(self):
        return self.role == self.Role.RECRUITER

    @property
    def is_placement_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser


class Skill(models.Model):
    name = models.CharField(max_length=64, unique=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        self.name = self.name.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    BRANCH_CHOICES = [
        ('CSE', 'Computer Science & Engineering'),
        ('IT', 'Information Technology'),
        ('ECE', 'Electronics & Communication'),
        ('EEE', 'Electrical & Electronics'),
        ('ME', 'Mechanical Engineering'),
        ('CE', 'Civil Engineering'),
        ('Other', 'Other'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    full_name = models.CharField(max_length=150)
    roll_number = models.CharField(max_length=32, unique=True)
    branch = models.CharField(max_length=20, choices=BRANCH_CHOICES, default='CSE')
    graduation_year = models.PositiveIntegerField(default=2027)
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    backlogs = models.PositiveIntegerField(default=0)
    skills = models.ManyToManyField(Skill, blank=True, related_name='students')
    resume = models.FileField(
        upload_to='resumes/',
        blank=True,
        null=True,
        validators=[validate_pdf_resume],
    )
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    bio = models.TextField(blank=True)
    projects = models.JSONField(default=list, blank=True)
    is_placed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.full_name} ({self.roll_number})"

    @property
    def completeness(self):
        checks = [
            bool(self.full_name),
            bool(self.roll_number),
            bool(self.branch),
            bool(self.graduation_year),
            self.cgpa is not None and float(self.cgpa) > 0,
            self.skills.exists(),
            bool(self.resume),
            bool(self.bio),
            bool(self.linkedin_url or self.github_url),
            bool(self.projects),
        ]
        return int(round((sum(checks) / len(checks)) * 100))
