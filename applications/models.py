from django.conf import settings
from django.db import models
from accounts.models import StudentProfile
from jobs.models import Job
from .utils import compute_match_score


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = 'APPLIED', 'Applied'
        SHORTLISTED = 'SHORTLISTED', 'Shortlisted'
        INTERVIEW = 'INTERVIEW', 'Interview'
        SELECTED = 'SELECTED', 'Selected'
        REJECTED = 'REJECTED', 'Rejected'

    VALID_TRANSITIONS = {
        Status.APPLIED: [Status.SHORTLISTED, Status.REJECTED],
        Status.SHORTLISTED: [Status.INTERVIEW, Status.REJECTED],
        Status.INTERVIEW: [Status.SELECTED, Status.REJECTED],
        Status.SELECTED: [],
        Status.REJECTED: [],
    }

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='applications')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.APPLIED)
    match_score = models.PositiveIntegerField(default=0)
    cover_note = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ['-match_score', '-applied_at']
        constraints = [
            models.UniqueConstraint(fields=['student', 'job'], name='unique_student_job_application')
        ]

    def __str__(self):
        return f"{self.student.full_name} -> {self.job.title} ({self.status})"

    def can_transition_to(self, new_status: str) -> bool:
        return new_status in self.VALID_TRANSITIONS.get(self.status, [])

    def save(self, *args, **kwargs):
        if not self.pk and not self.match_score:
            self.match_score = compute_match_score(self.student, self.job)
        super().save(*args, **kwargs)


class ApplicationStatusLog(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='status_logs')
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['changed_at']
