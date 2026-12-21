from datetime import timedelta
from django.conf import settings
from django.db import models
from applications.models import Application


class Interview(models.Model):
    class Mode(models.TextChoices):
        ONLINE = 'ONLINE', 'Online'
        OFFLINE = 'OFFLINE', 'Offline / On-Campus'

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='interviews')
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=45)
    mode = models.CharField(max_length=15, choices=Mode.choices, default=Mode.ONLINE)
    link_or_venue = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='scheduled_interviews'
    )

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return f"Interview: {self.application.student.full_name} - {self.application.job.title}"

    @property
    def end_time(self):
        return self.scheduled_at + timedelta(minutes=self.duration_minutes)
