from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from accounts.models import User, StudentProfile, Skill
from companies.models import Company
from jobs.models import Job
from applications.models import Application
from applications.utils import compute_match_score


class PlacementCoreTests(TestCase):
    def setUp(self):
        self.rec = User.objects.create_user(username='rec', password='Password123!', role=User.Role.RECRUITER)
        self.comp = Company.objects.create(
            owner=self.rec, name='Acme Corp', industry='Tech', location='Delhi', description='Desc', is_approved=True
        )
        self.s1 = Skill.objects.create(name='python')
        self.s2 = Skill.objects.create(name='django')
        self.s3 = Skill.objects.create(name='react')

        self.job = Job.objects.create(
            company=self.comp,
            title='Python Dev',
            job_type=Job.JobType.FULL_TIME,
            description='Build APIs',
            location='Delhi',
            salary_min=Decimal('10.00'),
            salary_max=Decimal('12.00'),
            min_cgpa=Decimal('7.50'),
            max_backlogs=0,
            allowed_branches=['CSE', 'IT'],
            graduation_year=2027,
            deadline=timezone.localdate() + timedelta(days=5),
            openings=2,
        )
        self.job.required_skills.set([self.s1, self.s2])

        self.stud_user = User.objects.create_user(username='stud', password='Password123!', role=User.Role.STUDENT)
        self.student = StudentProfile.objects.create(
            user=self.stud_user,
            full_name='Test Student',
            roll_number='2023CSE001',
            branch='CSE',
            graduation_year=2027,
            cgpa=Decimal('8.75'),
            backlogs=0,
            projects=[{'title': 'App', 'tech': 'python, django', 'description': 'Web app'}],
        )
        self.student.skills.set([self.s1, self.s2])

    def test_eligibility_check(self):
        eligible, reasons = self.job.check_eligibility(self.student)
        self.assertTrue(eligible)
        self.assertEqual(reasons, [])
        self.assertIn(self.job, Job.objects.eligible_for(self.student))

        self.student.cgpa = Decimal('6.50')
        self.student.save()
        eligible, reasons = self.job.check_eligibility(self.student)
        self.assertFalse(eligible)
        self.assertNotIn(self.job, Job.objects.eligible_for(self.student))

    def test_match_score_computation(self):
        # 100% skills (70) + 50% cgpa bonus (10) + project bonus (10) = 90
        score = compute_match_score(self.student, self.job)
        self.assertEqual(score, 90)

    def test_valid_application_transitions(self):
        app = Application.objects.create(student=self.student, job=self.job)
        self.assertTrue(app.can_transition_to(Application.Status.SHORTLISTED))
        self.assertFalse(app.can_transition_to(Application.Status.SELECTED))
