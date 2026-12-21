from django.db.models import Avg
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import StudentProfile
from applications.models import Application
from applications.utils import compute_match_score
from companies.models import Company
from jobs.models import Job
from .permissions import IsStudentRole, IsAdminRole
from .serializers import JobSerializer, ApplicationSerializer, ApplySerializer


class JobViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = JobSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['job_type', 'is_remote', 'graduation_year']
    search_fields = ['title', 'company__name', 'location', 'required_skills__name']
    ordering_fields = ['created_at', 'deadline', 'salary_max']

    def get_queryset(self):
        return Job.objects.active().select_related('company').prefetch_related('required_skills')

    @action(detail=False, methods=['get'], permission_classes=[IsStudentRole])
    def recommended(self, request):
        student = get_object_or_404(StudentProfile, user=request.user)
        jobs = list(Job.objects.eligible_for(student).select_related('company').prefetch_related('required_skills'))
        for j in jobs:
            j._match_score = compute_match_score(student, j)
        jobs.sort(key=lambda j: j._match_score, reverse=True)
        serializer = self.get_serializer(jobs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsStudentRole], serializer_class=ApplySerializer)
    def apply(self, request, pk=None):
        student = get_object_or_404(StudentProfile, user=request.user)
        job = self.get_object()
        if student.completeness < 80:
            return Response(
                {'detail': f'Profile completeness is {student.completeness}%. Minimum 80% required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        eligible, reasons = job.check_eligibility(student)
        if not eligible:
            return Response({'detail': 'Not eligible.', 'reasons': reasons}, status=status.HTTP_400_BAD_REQUEST)
        if Application.objects.filter(student=student, job=job).exists():
            return Response({'detail': 'Already applied to this job.'}, status=status.HTTP_400_BAD_REQUEST)

        ser = ApplySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        app = Application.objects.create(
            student=student,
            job=job,
            cover_note=ser.validated_data.get('cover_note', ''),
        )
        return Response(ApplicationSerializer(app).data, status=status.HTTP_201_CREATED)


class MyApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ApplicationSerializer
    permission_classes = [IsStudentRole]

    def get_queryset(self):
        return Application.objects.filter(student__user=self.request.user).select_related(
            'job', 'job__company'
        ).prefetch_related('job__required_skills')


@api_view(['GET'])
@permission_classes([IsAdminRole])
def placement_stats_view(request):
    total_students = StudentProfile.objects.count()
    placed_students = StudentProfile.objects.filter(is_placed=True).count()
    avg_pkg = Application.objects.filter(
        status=Application.Status.SELECTED,
        job__job_type=Job.JobType.FULL_TIME,
    ).aggregate(avg=Avg('job__salary_max'))['avg'] or 0
    return Response({
        'total_students': total_students,
        'placed_students': placed_students,
        'placement_percentage': round((placed_students / total_students) * 100, 1) if total_students else 0,
        'active_jobs': Job.objects.active().count(),
        'approved_companies': Company.objects.filter(is_approved=True).count(),
        'average_package_lpa': round(float(avg_pkg), 2),
    })
