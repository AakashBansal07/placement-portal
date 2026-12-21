from rest_framework import serializers
from accounts.models import Skill, StudentProfile
from applications.models import Application
from companies.models import Company
from jobs.models import Job


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'name']


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'industry', 'location', 'website', 'is_approved']


class JobSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    required_skills = SkillSerializer(many=True, read_only=True)
    match_score = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            'id', 'company', 'title', 'job_type', 'description', 'location',
            'is_remote', 'salary_min', 'salary_max', 'required_skills',
            'min_cgpa', 'max_backlogs', 'allowed_branches', 'graduation_year',
            'deadline', 'openings', 'status', 'match_score', 'created_at'
        ]

    def get_match_score(self, obj):
        return getattr(obj, '_match_score', None)


class ApplicationSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)

    class Meta:
        model = Application
        fields = ['id', 'job', 'status', 'match_score', 'cover_note', 'remarks', 'applied_at', 'updated_at']


class ApplySerializer(serializers.Serializer):
    cover_note = serializers.CharField(required=False, allow_blank=True, default='')
