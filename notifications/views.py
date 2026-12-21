from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .models import Notification


@login_required
def notification_list_view(request):
    notifications = Notification.objects.filter(user=request.user)
    if request.headers.get('HX-Request') and request.GET.get('dropdown') == '1':
        return render(request, 'notifications/partials/dropdown.html', {
            'recent_notifications': notifications[:6],
            'unread_notifications_count': notifications.filter(is_read=False).count(),
        })
    return render(request, 'notifications/list.html', {'notifications': notifications})


@login_required
@require_POST
def mark_all_read_view(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    if request.headers.get('HX-Request'):
        return render(request, 'notifications/partials/dropdown.html', {
            'recent_notifications': Notification.objects.filter(user=request.user)[:6],
            'unread_notifications_count': 0,
        })
    return redirect('notification_list')
