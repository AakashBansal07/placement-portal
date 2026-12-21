import random
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User, StudentProfile, Skill
from applications.models import Application
from companies.models import Company
from interviews.models import Interview
from jobs.models import Job


class Command(BaseCommand):
    help = 'Seeds demo data: 1 admin, 2 recruiters with companies, 15 students, 30 skills, 12 jobs.'

    def handle(self, *args, **options):
        self.stdout.write("Seeding Smart Placement & Internship Portal demo data...")

        # 1. Admin
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@campusportal.edu', 'role': User.Role.ADMIN, 'is_staff': True, 'is_superuser': True},
        )
        admin_user.set_password('Admin@123')
        admin_user.save()

        # 2. 30 Skills
        skill_names = [
            'python', 'django', 'flask', 'fastapi', 'javascript', 'typescript',
            'react', 'nextjs', 'nodejs', 'express', 'java', 'spring boot',
            'c++', 'sql', 'postgresql', 'mongodb', 'redis', 'docker',
            'kubernetes', 'aws', 'git', 'linux', 'html', 'css',
            'tailwind css', 'machine learning', 'pandas', 'numpy', 'rest api', 'graphql'
        ]
        skills = [Skill.objects.get_or_create(name=s)[0] for s in skill_names]

        # 3. 2 Recruiters + Companies (+ 1 pending company)
        rec1, _ = User.objects.get_or_create(
            username='recruiter1',
            defaults={'email': 'hr@technova.io', 'role': User.Role.RECRUITER, 'phone': '+91-9876543210'},
        )
        rec1.set_password('Recruit@123')
        rec1.save()
        comp1, _ = Company.objects.get_or_create(
            owner=rec1,
            defaults={
                'name': 'TechNova Systems',
                'website': 'https://technova.example.com',
                'industry': 'Cloud & Enterprise SaaS',
                'location': 'Bengaluru',
                'description': 'TechNova builds cloud-native developer infrastructure and AI workflow platforms.',
                'is_approved': True,
            },
        )

        rec2, _ = User.objects.get_or_create(
            username='recruiter2',
            defaults={'email': 'talent@finpulse.in', 'role': User.Role.RECRUITER, 'phone': '+91-9876543211'},
        )
        rec2.set_password('Recruit@123')
        rec2.save()
        comp2, _ = Company.objects.get_or_create(
            owner=rec2,
            defaults={
                'name': 'FinPulse Analytics',
                'website': 'https://finpulse.example.com',
                'industry': 'FinTech & Data Science',
                'location': 'Noida / Hybrid',
                'description': 'Next-generation digital payments and real-time credit risk scoring platform.',
                'is_approved': True,
            },
        )

        rec3, _ = User.objects.get_or_create(
            username='recruiter3',
            defaults={'email': 'careers@greengrid.co', 'role': User.Role.RECRUITER},
        )
        rec3.set_password('Recruit@123')
        rec3.save()
        Company.objects.get_or_create(
            owner=rec3,
            defaults={
                'name': 'GreenGrid Energy',
                'website': 'https://greengrid.example.com',
                'industry': 'CleanTech & IoT',
                'location': 'Pune',
                'description': 'Smart grid telemetry and renewable energy forecasting.',
                'is_approved': False,
            },
        )

        # 4. 15 Students
        branches = ['CSE', 'IT', 'ECE', 'EEE', 'ME']
        first_names = [
            'Aarav', 'Ananya', 'Rohan', 'Priya', 'Vikram',
            'Sneha', 'Karthik', 'Meera', 'Aditya', 'Divya',
            'Siddharth', 'Neha', 'Rahul', 'Kavya', 'Arjun'
        ]
        last_names = [
            'Sharma', 'Verma', 'Patel', 'Nair', 'Gupta',
            'Reddy', 'Iyer', 'Joshi', 'Kulkarni', 'Singh',
            'Menon', 'Das', 'Chopra', 'Malhotra', 'Bhat'
        ]
        students = []
        for idx in range(1, 16):
            uname = f'student{idx}'
            u, _ = User.objects.get_or_create(
                username=uname,
                defaults={'email': f'{uname}@college.edu', 'role': User.Role.STUDENT, 'phone': f'+91-90000000{idx:02d}'},
            )
            u.set_password('Student@123')
            u.save()
            sp, _ = StudentProfile.objects.get_or_create(
                user=u,
                defaults={
                    'full_name': f"{first_names[idx-1]} {last_names[idx-1]}",
                    'roll_number': f"2023{branches[idx % len(branches)]}{idx:03d}",
                    'branch': branches[idx % len(branches)],
                    'graduation_year': 2027,
                    'cgpa': Decimal(str(round(6.8 + (idx % 4) * 0.75, 2))),
                    'backlogs': 0 if idx % 5 != 0 else 1,
                    'linkedin_url': f"https://linkedin.com/in/{uname}",
                    'github_url': f"https://github.com/{uname}",
                    'bio': f"3rd-year {branches[idx % len(branches)]} undergrad passionate about scalable software and problem solving.",
                    'projects': [
                        {
                            'title': 'Smart Campus Tracker',
                            'tech': 'Python, Django, React, PostgreSQL',
                            'description': 'Built a real-time campus event and attendance management portal.',
                        }
                    ],
                },
            )
            chosen_skills = random.sample(skills, k=6)
            if idx == 1:
                chosen_skills = [Skill.objects.get(name=s) for s in ['python', 'django', 'postgresql', 'react', 'docker', 'git', 'rest api']]
            sp.skills.set(chosen_skills)
            students.append(sp)

        # 5. 12 Jobs
        job_specs = [
            (comp1, 'Backend Software Engineer (Python/Django)', Job.JobType.FULL_TIME, 'Bengaluru', False, '12.00', '16.50', '7.00', 0, ['CSE', 'IT'], ['python', 'django', 'postgresql', 'rest api', 'docker']),
            (comp1, 'Frontend React Developer', Job.JobType.FULL_TIME, 'Bengaluru', True, '10.00', '14.00', '6.50', 0, ['CSE', 'IT', 'ECE'], ['javascript', 'typescript', 'react', 'tailwind css', 'git']),
            (comp1, 'Cloud & DevOps Intern', Job.JobType.INTERNSHIP, 'Remote', True, '35000', '45000', '7.00', 0, ['CSE', 'IT', 'ECE'], ['linux', 'docker', 'kubernetes', 'aws', 'python']),
            (comp1, 'Full Stack Engineer', Job.JobType.FULL_TIME, 'Hyderabad', False, '11.50', '15.00', '7.50', 0, ['CSE', 'IT'], ['python', 'django', 'react', 'sql', 'git']),
            (comp1, 'Site Reliability Intern', Job.JobType.INTERNSHIP, 'Bengaluru', False, '30000', '40000', '6.50', 1, [], ['linux', 'python', 'docker', 'git']),
            (comp1, 'Graduate Engineer Trainee', Job.JobType.FULL_TIME, 'Pune', False, '8.50', '10.50', '6.00', 1, [], ['python', 'java', 'sql', 'git']),
            (comp2, 'Data Science & ML Intern', Job.JobType.INTERNSHIP, 'Noida', True, '40000', '55000', '7.50', 0, ['CSE', 'IT', 'ECE'], ['python', 'machine learning', 'pandas', 'numpy', 'sql']),
            (comp2, 'SDE-1 (FinTech Core)', Job.JobType.FULL_TIME, 'Noida', False, '14.00', '18.00', '7.50', 0, ['CSE', 'IT'], ['java', 'spring boot', 'postgresql', 'redis', 'docker']),
            (comp2, 'Backend API Developer', Job.JobType.FULL_TIME, 'Gurugram', False, '11.00', '14.50', '7.00', 0, ['CSE', 'IT', 'ECE'], ['nodejs', 'express', 'mongodb', 'javascript', 'rest api']),
            (comp2, 'Product Engineering Intern', Job.JobType.INTERNSHIP, 'Remote', True, '25000', '35000', '6.50', 0, [], ['react', 'nextjs', 'typescript', 'css']),
            (comp2, 'Quantitative Analyst Trainee', Job.JobType.FULL_TIME, 'Mumbai', False, '15.00', '20.00', '8.20', 0, ['CSE', 'IT', 'ECE', 'EEE'], ['python', 'pandas', 'sql', 'c++']),
            (comp2, 'QA Automation Engineer', Job.JobType.FULL_TIME, 'Noida', False, '7.50', '9.50', '6.00', 1, [], ['python', 'javascript', 'git', 'linux']),
        ]

        created_jobs = []
        for idx, (comp, title, jtype, loc, remote, smin, smax, mcgpa, mback, branches_list, req_names) in enumerate(job_specs, start=1):
            job, _ = Job.objects.get_or_create(
                company=comp,
                title=title,
                defaults={
                    'job_type': jtype,
                    'description': f"We are hiring a {title} to join {comp.name}. You will collaborate with product and engineering teams to ship high-impact features, write clean maintainable code, and participate in code reviews.",
                    'location': loc,
                    'is_remote': remote,
                    'salary_min': Decimal(smin),
                    'salary_max': Decimal(smax),
                    'min_cgpa': Decimal(mcgpa),
                    'max_backlogs': mback,
                    'allowed_branches': branches_list,
                    'graduation_year': 2027,
                    'deadline': timezone.localdate() + timedelta(days=10 + idx * 2),
                    'openings': 3,
                    'status': Job.Status.OPEN,
                },
            )
            job.required_skills.set([Skill.objects.get_or_create(name=n)[0] for n in req_names])
            created_jobs.append(job)

        # 6. Sample Applications & Interviews so dashboards look rich immediately
        sample_pairs = [
            (students[1], created_jobs[0], Application.Status.SELECTED),
            (students[2], created_jobs[1], Application.Status.INTERVIEW),
            (students[3], created_jobs[6], Application.Status.SHORTLISTED),
            (students[4], created_jobs[7], Application.Status.SELECTED),
            (students[5], created_jobs[5], Application.Status.APPLIED),
            (students[6], created_jobs[8], Application.Status.SHORTLISTED),
            (students[7], created_jobs[2], Application.Status.INTERVIEW),
        ]
        for stud, jb, st in sample_pairs:
            app, app_created = Application.objects.get_or_create(
                student=stud,
                job=jb,
                defaults={'cover_note': 'Excited to contribute to your engineering team!'},
            )
            if app.status != st:
                app.status = st
                app._changed_by = jb.company.owner
                app.save()
            if st == Application.Status.INTERVIEW and not app.interviews.exists():
                Interview.objects.create(
                    application=app,
                    scheduled_at=timezone.now() + timedelta(days=2, hours=3),
                    duration_minutes=45,
                    mode=Interview.Mode.ONLINE,
                    link_or_venue='https://meet.google.com/abc-defg-hij',
                    notes='Technical Round 1: DSA + System Design basics.',
                    created_by=jb.company.owner,
                )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully!"))
