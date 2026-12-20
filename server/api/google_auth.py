import hashlib
import os
import secrets
import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction, IntegrityError
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from .models import GoogleIdentity,GoogleSignInAttempt


class GoogleThrottle(AnonRateThrottle):
    rate='20/hour'
    scope='google_login'
    def get_cache_key(self,request,view):
        return self.cache_format % {'scope':self.scope,'ident':self.get_ident(request)}


@api_view(['GET'])
def configuration(request):
    client_id=os.getenv('GOOGLE_CLIENT_ID','')
    return Response({'enabled':bool(client_id),'client_id':client_id})


@api_view(['GET'])
@throttle_classes([GoogleThrottle])
def challenge(request):
    if not os.getenv('GOOGLE_CLIENT_ID'):
        return Response({'error':'Google sign-in is not available yet. Please use email registration.'},status=503)
    nonce=secrets.token_urlsafe(32)
    GoogleSignInAttempt.objects.create(nonce_hash=hashlib.sha256(nonce.encode()).hexdigest(),expires_at=timezone.now()+timedelta(minutes=10))
    response=Response({'nonce':nonce})
    response['Cache-Control']='no-store'
    response.set_cookie('rc_google_nonce',nonce,max_age=600,httponly=True,secure=not settings.DEBUG,samesite='Lax' if settings.DEBUG else 'None')
    return response


def verify_google_token(credential,client_id):
    from google.oauth2.id_token import verify_oauth2_token
    from google.auth.transport.requests import Request
    class TimedRequest(Request):
        def __call__(self,*args,**kwargs):
            kwargs['timeout']=10
            return super().__call__(*args,**kwargs)
    return verify_oauth2_token(credential,TimedRequest(),client_id)


@api_view(['POST'])
@throttle_classes([GoogleThrottle])
def sign_in(request):
    client_id=os.getenv('GOOGLE_CLIENT_ID','')
    if not client_id:
        return Response({'error':'Google sign-in is not available yet. Please use email registration.'},status=503)
    credential=request.data.get('credential')
    nonce=request.COOKIES.get('rc_google_nonce','')
    if not isinstance(credential,str) or not 1<=len(credential)<=12000 or not 20<=len(nonce)<=100:
        return Response({'error':'Please restart Google sign-in.'},status=400)
    try:
        claims=verify_google_token(credential,client_id)
        if claims.get('iss') not in ('accounts.google.com','https://accounts.google.com') or claims.get('aud')!=client_id or claims.get('email_verified') is not True:
            raise ValueError('Invalid identity')
        if not isinstance(claims.get('nonce'),str) or not secrets.compare_digest(claims['nonce'],nonce):
            raise ValueError('Invalid nonce')
        email=claims.get('email','').strip().lower()
        validate_email(email)
        subject=claims.get('sub')
        if not isinstance(subject,str) or not 1<=len(subject)<=255:
            raise ValueError('Invalid subject')
    except (ValueError,ValidationError,TypeError,AttributeError):
        return Response({'error':'Google could not verify your account. Please try again.'},status=401)
    except Exception:
        return Response({'error':'Google verification is temporarily unavailable. Please try again.'},status=503)
    try:
        with transaction.atomic():
            attempt=GoogleSignInAttempt.objects.select_for_update().filter(nonce_hash=hashlib.sha256(nonce.encode()).hexdigest(),consumed=False,expires_at__gt=timezone.now()).first()
            if not attempt:
                return Response({'error':'Google sign-in expired. Please try again.'},status=400)
            attempt.consumed=True;attempt.save(update_fields=['consumed'])
            identity=GoogleIdentity.objects.select_related('user').filter(subject=subject).first()
            if request.user.is_authenticated:
                if request.user.email.lower()!=email or (identity and identity.user_id!=request.user.pk) or GoogleIdentity.objects.filter(user=request.user).exclude(subject=subject).exists():
                    return Response({'error':'Choose the Google account matching your signed-in email address.'},status=409)
                user=request.user
                GoogleIdentity.objects.get_or_create(user=user,defaults={'subject':subject})
            elif identity:
                user=identity.user
            elif User.objects.filter(email__iexact=email).exists():
                return Response({'error':'This email already has an account. Sign in with your password, then connect Google in My account.'},status=409)
            else:
                user=User.objects.create_user(username='google_'+uuid.uuid4().hex,email=email,first_name=str(claims.get('given_name',''))[:150],last_name=str(claims.get('family_name',''))[:150])
                user.set_unusable_password();user.save(update_fields=['password'])
                GoogleIdentity.objects.create(user=user,subject=subject)
            if not user.is_active:
                return Response({'error':'This account is unavailable. Please contact support.'},status=403)
            Token.objects.filter(user=user).delete()
            token=Token.objects.create(user=user)
            response=Response({'user':{'id':user.pk,'name':user.get_full_name() or user.email,'email':user.email,'plan':user.profile.plan},'message':'Google account connected.' if request.user.is_authenticated else 'Signed in with Google.'})
            response.set_cookie('rf_session',token.key,max_age=86400,httponly=True,secure=not settings.DEBUG,samesite='Lax' if settings.DEBUG else 'None')
            response.delete_cookie('rc_google_nonce')
            return response
    except IntegrityError:
        return Response({'error':'An account connection changed. Please sign in again.'},status=409)
