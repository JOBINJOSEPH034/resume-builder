from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from .models import GoogleIdentity,GoogleSignInAttempt


@patch.dict('os.environ',{'GOOGLE_CLIENT_ID':'test-client.apps.googleusercontent.com'})
class GoogleAuthTests(TestCase):
    def setUp(self):
        cache.clear();self.client=APIClient()

    def claims(self):
        response=self.client.get('/api/auth/google/challenge/')
        self.assertEqual(response.status_code,200)
        return {'iss':'https://accounts.google.com','aud':'test-client.apps.googleusercontent.com','email_verified':True,'email':'candidate@gmail.com','sub':'google-subject','nonce':response.data['nonce'],'given_name':'Test','family_name':'Candidate'}

    @patch('api.google_auth.verify_google_token')
    def test_registration_signed_cookie_and_replay_protection(self,verify):
        verify.return_value=self.claims()
        response=self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json')
        self.assertEqual(response.status_code,200)
        user=GoogleIdentity.objects.get(subject='google-subject').user
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.profile.plan,'free')
        self.assertTrue(response.cookies['rf_session']['httponly'])
        self.assertNotIn('token',response.data)
        self.client.cookies['rc_google_nonce']=verify.return_value['nonce']
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,400)

    @patch('api.google_auth.verify_google_token')
    def test_existing_email_requires_password_before_linking(self,verify):
        user=User.objects.create_user('candidate@gmail.com',email='candidate@gmail.com',password='TestPassword!2026')
        user.profile.plan='pro';user.profile.save()
        verify.return_value=self.claims()
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,409)
        self.assertFalse(GoogleIdentity.objects.exists())
        self.client.force_authenticate(user)
        verify.return_value=self.claims()
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,200)
        user.profile.refresh_from_db();self.assertEqual(user.profile.plan,'pro')
        self.assertEqual(GoogleIdentity.objects.get().user,user)

    @patch('api.google_auth.verify_google_token')
    def test_wrong_nonce_unverified_email_wrong_audience_and_invalid_token(self,verify):
        valid=self.claims()
        for field,value in [('nonce','wrong'),('email_verified',False),('aud','another-client')]:
            verify.return_value={**valid,field:value}
            self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,401)
        verify.side_effect=ValueError('Invalid signature')
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'bad'},format='json').status_code,401)

    @patch('api.google_auth.verify_google_token')
    def test_inactive_account_and_expired_challenge(self,verify):
        user=User.objects.create_user('disabled',email='candidate@gmail.com',is_active=False)
        GoogleIdentity.objects.create(user=user,subject='google-subject')
        verify.return_value=self.claims()
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,403)
        verify.return_value=self.claims()
        GoogleSignInAttempt.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,400)

    def test_missing_cookie_and_untrusted_origin(self):
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json').status_code,400)
        self.assertEqual(self.client.post('/api/auth/google/',{'credential':'signed-token'},format='json',HTTP_ORIGIN='https://evil.example').status_code,401)

    @patch.dict('os.environ',{'GOOGLE_CLIENT_ID':''})
    def test_disabled_without_oauth_client_id(self):
        self.assertFalse(self.client.get('/api/auth/google/config/').data['enabled'])
        self.assertEqual(self.client.get('/api/auth/google/challenge/').status_code,503)

    def test_email_registration_rejects_google_email_duplicate(self):
        User.objects.create_user('google_existing',email='candidate@gmail.com')
        result=self.client.post('/api/auth/register/',{'email':'candidate@gmail.com','password':'StrongPassword!2026'},format='json')
        self.assertEqual(result.status_code,400)
        self.assertEqual(User.objects.filter(email='candidate@gmail.com').count(),1)

    def test_email_login_supports_google_accounts_after_password_recovery(self):
        user=User.objects.create_user('google_existing',email='candidate@gmail.com',password='StrongPassword!2026')
        response=self.client.post('/api/auth/login/',{'email':user.email,'password':'StrongPassword!2026'},format='json')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['user']['id'],user.pk)
