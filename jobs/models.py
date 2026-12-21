from django.conf import settings
from django.db import models
from django.utils import timezone
from accounts.models import Skill, StudentProfile
from companies.models import Company


class JobQuerySet(models.QuerySet):
    def active(self):
        today = timezone.localdate()
        return self.filter(
            status=Job.Status.OPEN,
            deadline__gte=today,
            company__is_approved=True,
        )

    def eligible_for(self, student: StudentProfile):
        qs = self.active().filter(
            min_cgpa__lte=student.cgpa,
            max_backlogs__gte=student.backlogs,
            graduation_year=student.graduation_year,
        )
        if getattr(settings, 'BLOCK_PLACED_STUDENTS', False) and student.is_placed:
            return qs.none()
        eligible_ids = []
        for job in qs:
            branches = job.allowed_branches or []
            if not branches or 'ALL' in branches or student.branch in branches:
                eligible_ids.append(job.id)
        return qs.filter(id__in=eligible_ids)


class Job(models.Model):
    class JobType(models.TextChoices):
        FULL_TIME = 'FULL_TIME', 'Full-Time'
        INTERNSHIP = 'INTERNSHIP', 'Internship'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        CLOSED = 'CLOSED', 'Closed'

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=200)
    job_type = models.CharField(max_length=20, choices=JobType.choices, default=JobType.FULL_TIME)
    description = models.TextField()
    location = models.CharField(max_length=120)
    is_remote = models.BooleanField(default=False)
    salary_min = models.DecimalField(max_digits=8, decimal_places=2, help_text="LPA for Full-Time, Monthly Stipend (INR) for Internship")
    salary_max = models.DecimalField(max_digits=8, decimal_places=2)
    required_skills = models.ManyToManyField(Skill, blank=True, related_name='jobs')
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=6.00)
    max_backlogs = models.PositiveIntegerField(default=0)
    allowed_branches = models.JSONField(default=list, blank=True)
    graduation_year = models.PositiveIntegerField(default=2027)
    deadline = models.DateField()
    openings = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = JobQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.company.name}"

    @property
    def is_active(self):
        return (
            self.status == self.Status.OPEN
            and self.deadline >= timezone.localdate()
            and self.company.is_approved
        )

    def check_eligibility(self, student: StudentProfile):
        reasons = []
        if not self.is_active:
            reasons.append("This job is closed or the application deadline has passed.")
        if getattr(settings, 'BLOCK_PLACED_STUDENTS', False) and student.is_placed:
            reasons.append("You are already marked as placed.")
        if student.cgpa < self.min_cgpa:
            reasons.append(f"Requires CGPA {self.min_cgpa}+ (yours is {student.cgpa}).")
        if student.backlogs > self.max_backlogs:
            reasons.append(f"Max {self.max_backlogs} backlogs allowed (yours: {student.backlogs}).")
        branches = self.allowed_branches or []
        if branches and 'ALL' not in branches and student.branch not in branches:
            reasons.append(f"Allowed branches: {', '.join(branches)} (yours: {student.branch}).")
        if student.graduation_year != self.graduation_year:
            reasons.append(f"For {self.graduation_year} batch only (yours: {student.graduation_year}).")
        return (len(reasons) == 0, reasons)
