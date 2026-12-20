from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase,SimpleTestCase
from rest_framework.test import APIClient
from .models import WorkspaceSettings,ResumeCheck
from .resume_check import assess,match,extract_requirements

RESUME='Alex Morgan\nalex@example.com\nProfile\nEarly-career developer building accessible products.\nProjects\nBuilt a React dashboard with JavaScript and SQL in 2025.\nSkills\nReact, JavaScript, SQL\nEducation\nBachelor of Design 2024.'
JD='We require React, JavaScript and Python for developing accessible dashboards. Candidates should demonstrate project experience and clear communication.'


class ScoringTests(SimpleTestCase):
    def test_strict_matching_boundaries_aliases_and_negation(self):
        self.assertIsNone(match('JavaScript developer','Java'))
        self.assertIsNone(match('No experience with Python.','Python'))
        self.assertIsNotNone(match('Developed services with NodeJS.','Node.js'))
        self.assertIsNotNone(match('Built C++ applications.','C++'))

    def test_repeated_keywords_do_not_boost_coverage(self):
        first=assess(RESUME,JD,['React','Python'])
        stuffed=assess(RESUME+' React '*30,JD,['React','Python'])
        self.assertEqual(first['job_match'],50)
        self.assertEqual(stuffed['job_match'],50)
        self.assertEqual(first['evidence'][1]['evidence'],'')
        self.assertIn('not an employer ATS score',first['limitations'])

    def test_non_technical_requirements_are_supported(self):
        self.assertIn('Bookkeeping',extract_requirements('Bookkeeping and payroll experience required.'))
        self.assertIn('Teaching',extract_requirements('Teaching and lesson planning skills required.'))


class ResumeCheckTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=User.objects.create_user('candidate',email='candidate@example.com')
        self.other=User.objects.create_user('other',email='other@example.com')
        self.client=APIClient();self.client.force_authenticate(self.user)
        self.body={'title':'Frontend role','resume_text':RESUME,'job_description':JD,'requirements':['React','JavaScript','Python']}

    def test_three_free_checks_cached_reopen_and_upgrade(self):
        response=self.client.post('/api/resume-check/',self.body,format='json')
        self.assertEqual(response.status_code,201)
        self.assertEqual(response.data['usage']['remaining'],2)
        repeat=self.client.post('/api/resume-check/',self.body,format='json')
        self.assertTrue(repeat.data['cached'])
        self.assertEqual(repeat.data['usage']['remaining'],2)
        for i in range(2):
            body={**self.body,'resume_text':RESUME+f'\nAdditional real project detail {i}.'}
            self.assertEqual(self.client.post('/api/resume-check/',body,format='json').status_code,201)
        full=self.client.post('/api/resume-check/',{**self.body,'resume_text':RESUME+' New version.'},format='json')
        self.assertEqual(full.status_code,402)
        self.assertTrue(full.data['upgrade_required'])
        self.user.profile.plan='starter';self.user.profile.save()
        upgraded=self.client.post('/api/resume-check/',{**self.body,'resume_text':RESUME+' New paid version.'},format='json')
        self.assertEqual(upgraded.status_code,201)
        self.assertEqual(upgraded.data['usage']['remaining'],4)

    def test_validation_and_disabled_service_do_not_consume_checks(self):
        for body in [{**self.body,'resume_text':'too short'},{**self.body,'requirements':['Kubernetes']},{**self.body,'requirements':[]}]:
            self.assertEqual(self.client.post('/api/resume-check/',body,format='json').status_code,400)
        self.user.profile.refresh_from_db();self.assertEqual(self.user.profile.free_checks_used,0)
        WorkspaceSettings.objects.create(resume_check_enabled=False)
        self.assertEqual(self.client.post('/api/resume-check/',self.body,format='json').status_code,403)

    def test_reports_are_private_and_delete_does_not_refund_quota(self):
        created=self.client.post('/api/resume-check/',self.body,format='json').data
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get('/api/resume-check/').data['reports'],[])
        for method in ('get','delete'):
            self.assertEqual(getattr(self.client,method)(f'/api/resume-check/{created["id"]}/').status_code,404)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(f'/api/resume-check/{created["id"]}/').data['resume_text'],RESUME)
        self.assertEqual(self.client.delete(f'/api/resume-check/{created["id"]}/').status_code,204)
        self.assertEqual(self.client.get('/api/resume-check/').data['usage']['used'],1)

    def test_basic_limit_pro_access_and_anonymous_sign_in(self):
        self.user.profile.plan='starter';self.user.profile.ats_reports_used=5;self.user.profile.save()
        self.assertEqual(self.client.post('/api/resume-check/',self.body,format='json').status_code,402)
        self.user.profile.plan='pro';self.user.profile.save()
        response=self.client.post('/api/resume-check/',self.body,format='json')
        self.assertEqual(response.status_code,201)
        self.assertIsNone(response.data['usage']['limit'])
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post('/api/resume-check/',self.body,format='json').status_code,401)

    def test_requirements_detection_needs_no_ai_or_credit(self):
        response=self.client.post('/api/resume-check/requirements/',{'job_description':JD},format='json')
        self.assertEqual(response.status_code,200)
        self.assertIn('Python',response.data['requirements'])
        self.user.profile.refresh_from_db();self.assertEqual(self.user.profile.free_checks_used,0)
