from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.urls import reverse
from notifications.models import Notification
from .models import Application, ApplicationStatusLog


@receiver(pre_save, sender=Application)
def capture_old_application_status(sender, instance, **kwargs):
    if instance.pk:
        old = Application.objects.filter(pk=instance.pk).first()
        instance._old_status = old.status if old else None
    else:
        instance._old_status = None


@receiver(post_save, sender=Application)
def handle_application_post_save(sender, instance, created, **kwargs):
    changed_by = getattr(instance, '_changed_by', None)

    if created:
        ApplicationStatusLog.objects.create(
            application=instance,
            old_status='',
            new_status=instance.status,
            changed_by=instance.student.user,
        )
        Notification.objects.create(
            user=instance.job.company.owner,
            message=f"New application from {instance.student.full_name} for {instance.job.title} ({instance.match_score}% match).",
            link=reverse('job_applicants', kwargs={'pk': instance.job.pk}),
        )
    else:
        old_status = getattr(instance, '_old_status', None)
        if old_status and old_status != instance.status:
            ApplicationStatusLog.objects.create(
                application=instance,
                old_status=old_status,
                new_status=instance.status,
                changed_by=changed_by,
            )
            msg = f"Your application to {instance.job.title} at {instance.job.company.name} is now {instance.get_status_display()}."
            Notification.objects.create(
                user=instance.student.user,
                message=msg,
                link=reverse('my_applications'),
            )
            if instance.status == Application.Status.SELECTED:
                instance.student.is_placed = True
                instance.student.save(update_fields=['is_placed'])

            if instance.student.user.email:
                send_mail(
                    subject=f"Application Update: {instance.job.title}",
                    message=msg,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[instance.student.user.email],
                    fail_silently=True,
                )
