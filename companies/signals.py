from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.urls import reverse
from notifications.models import Notification
from .models import Company


@receiver(pre_save, sender=Company)
def track_company_approval(sender, instance, **kwargs):
    if instance.pk:
        old = Company.objects.filter(pk=instance.pk).first()
        instance._was_approved = old.is_approved if old else False
    else:
        instance._was_approved = False


@receiver(post_save, sender=Company)
def notify_company_approved(sender, instance, created, **kwargs):
    if not created and not getattr(instance, '_was_approved', False) and instance.is_approved:
        Notification.objects.create(
            user=instance.owner,
            message=f"Your company '{instance.name}' has been approved! You can now post jobs.",
            link=reverse('job_create'),
        )
