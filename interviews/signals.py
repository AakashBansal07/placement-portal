from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from notifications.models import Notification
from .models import Interview


@receiver(post_save, sender=Interview)
def notify_interview_scheduled(sender, instance, created, **kwargs):
    if created:
        app = instance.application
        when = instance.scheduled_at.strftime('%d %b %Y, %I:%M %p')
        msg = (
            f"Interview scheduled for {app.job.title} at {app.job.company.name} "
            f"on {when} ({instance.get_mode_display()}): {instance.link_or_venue}"
        )
        Notification.objects.create(
            user=app.student.user,
            message=msg,
            link=reverse('interview_calendar'),
        )
        if app.student.user.email:
            send_mail(
                subject=f"Interview Scheduled: {app.job.title} ({app.job.company.name})",
                message=msg,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[app.student.user.email],
                fail_silently=True,
            )
