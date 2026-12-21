from .models import Notification


def unread_notifications(request):
    if request.user.is_authenticated:
        qs = Notification.objects.filter(user=request.user)
        return {
            'unread_notifications_count': qs.filter(is_read=False).count(),
            'recent_notifications': qs[:6],
        }
    return {
        'unread_notifications_count': 0,
        'recent_notifications': [],
    }
