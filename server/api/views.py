from rest_framework.decorators import api_view, permission_classes, authentication_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django_ratelimit.decorators import ratelimit
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
import hmac
import logging
import os
from .models import Transaction, Offer, UserProfile, PromoCode
from .workspace import config, download_limit, WritingThrottle


# ──────────────────────────────────────────────────────────────────────────────
# AUTH ENDPOINTS
# ──────────────────────────────────────────────────────────────────────────────

@ratelimit(key='ip', rate='5/m', block=True)
@api_view(['POST'])
def register(request):
    """Register a new user with name, email, password."""
    data = request.data
    if any(not isinstance(data.get(key,''),str) for key in ('first_name','last_name','email','password')):
        return Response({'error':'Please enter valid text for your account details.'},status=400)
    first_name = data.get('first_name', '').strip()
    last_name = data.get('last_name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return Response({'error': 'Email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        validate_email(email)
    except ValidationError:
        return Response({'error':'Enter a valid email address.'},status=400)
    if len(email)>254 or len(first_name)>150 or len(last_name)>150 or len(password)>128:
        return Response({'error':'Account details exceed the allowed length.'},status=400)
    if User.objects.filter(Q(username=email)|Q(email__iexact=email)).exists():
        return Response({'error': 'An account with this email already exists.'}, status=status.HTTP_400_BAD_REQUEST)

    if len(password) < 8 or not any(char.isdigit() for char in password) or not any(char.isalpha() for char in password):
        return Response({'error': 'Password must be at least 8 characters and contain both letters and numbers.'}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )

    token, _ = Token.objects.get_or_create(user=user)

    response = Response({
        'token': token.key,
        'user': {
            'id': user.id,
            'email': user.email,
            'name': f"{user.first_name} {user.last_name}".strip() or user.email,
            'plan': user.profile.plan,
            'downloads_used': user.profile.downloads_used,
        }
    }, status=status.HTTP_201_CREATED)
    response.set_cookie(
        'rf_session', token.key,
        max_age=86400,     # expires in exactly 24 hours
        httponly=True,
        secure=not settings.DEBUG,       # always secure (required for SameSite=None)
        samesite='Lax' if settings.DEBUG else 'None',   # must be None for cross-origin cookie sending
    )
    return response


@ratelimit(key='ip', rate='10/m', block=True)
@api_view(['POST'])
def login_view(request):
    """Login with email + password, returns token."""
    data = request.data
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    matches = list(User.objects.filter(email__iexact=email)[:2])
    user = authenticate(username=matches[0].username, password=password) if len(matches)==1 else None
    if not user:
        return Response({'error': 'Invalid email or password.'}, status=status.HTTP_401_UNAUTHORIZED)

    # Rotate token on every login to prevent session fixation attacks.
    # Old tokens from previous sessions are invalidated immediately.
    Token.objects.filter(user=user).delete()
    token = Token.objects.create(user=user)

    response = Response({
        'token': token.key,
        'user': {
            'id': user.id,
            'email': user.email,
            'name': f"{user.first_name} {user.last_name}".strip() or user.email,
            'plan': user.profile.plan if hasattr(user, 'profile') else 'free',
            'downloads_used': user.profile.downloads_used if hasattr(user, 'profile') else 0,
        }
    })
    response.set_cookie(
        'rf_session', token.key,
        max_age=86400,     # expires in exactly 24 hours
        httponly=True,
        secure=not settings.DEBUG,       # always secure (required for SameSite=None)
        samesite='Lax' if settings.DEBUG else 'None',   # must be None for cross-origin cookie sending
    )
    return response


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Delete auth token (logout)."""
    try:
        request.user.auth_token.delete()
    except Exception:
        pass
    response = Response({'message': 'Logged out successfully.'})
    response.delete_cookie('rf_session', samesite='Lax' if settings.DEBUG else 'None')
    return response


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    """Get current user info."""
    user = request.user
    profile = getattr(user, 'profile', None)
    plan = profile.plan if profile else 'free'
    cfg = config()
    dl_limit = None if plan == 'pro' else (cfg.starter_download_limit if plan == 'starter' else 0)
    ats_limit = None if plan == 'pro' else (cfg.starter_ats_limit if plan == 'starter' else cfg.free_ats_limit)
    return Response({
        'id': user.id,
        'email': user.email,
        'name': f"{user.first_name} {user.last_name}".strip() or user.email,
        'plan': plan,
        'downloads_used': profile.downloads_used if profile else 0,
        'download_limit': dl_limit,
        'ats_reports_used': (profile.ats_reports_used if plan in ('starter','pro') else profile.free_checks_used) if profile else 0,
        'ats_report_limit': ats_limit,
        'can_use_linkedin': plan == 'pro',
        'can_use_ai': plan == 'pro',
    })


@ratelimit(key='user_or_ip', rate='20/m', block=True)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def track_download(request):
    """
    Called when a user downloads their resume as PDF.
    Checks the plan limit for starter/free users, increments counter, and returns
    the updated usage so the frontend can keep the UI in sync.
    """
    user = request.user
    profile = UserProfile.objects.select_for_update().filter(user=user).first()
    if not profile:
        return Response({'error': 'Profile not found.'}, status=status.HTTP_400_BAD_REQUEST)

    # Pro users have unlimited downloads — just acknowledge
    if profile.plan == 'pro':
        return Response({
            'allowed': True,
            'downloads_used': profile.downloads_used,
            'download_limit': None,  # unlimited
        })

    cfg = config()
    if profile.plan not in ('starter', 'pro'):
        return Response({'allowed': False, 'error': 'Choose Basic or Pro to download your resume.'}, status=402)
    user_limit = cfg.starter_download_limit if profile.plan == 'starter' else download_limit()

    # Enforce limit for non-pro
    if profile.downloads_used >= user_limit:
        return Response({
            'allowed': False,
            'downloads_used': profile.downloads_used,
            'download_limit': user_limit,
            'error': f'You have used all {user_limit} PDF downloads on your {profile.plan.title()} plan. Upgrade to Pro for unlimited PDF downloads.',
        }, status=status.HTTP_402_PAYMENT_REQUIRED)

    # Increment and save
    profile.downloads_used += 1
    profile.save()

    return Response({
        'allowed': True,
        'downloads_used': profile.downloads_used,
        'download_limit': user_limit,
    })


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_account(request):
    """
    Permanently deletes the authenticated user's account and associated data.
    The user must confirm by sending { "confirm": true } in the request body.
    """
    confirm = request.data.get('confirm', False)
    if confirm is not True:
        return Response(
            {'error': 'Confirmation required. Send { "confirm": true } to permanently delete your account.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = request.user

    # Delete the auth token first so the cookie becomes invalid immediately
    try:
        user.auth_token.delete()
    except Exception:
        pass

    # Deleting the User cascades to UserProfile, Resume, and Transaction
    # because all those models use on_delete=models.CASCADE
    user.delete()

    response = Response({'message': 'Account permanently deleted.'}, status=status.HTTP_200_OK)
    response.delete_cookie('rf_session', samesite='Lax' if settings.DEBUG else 'None')
    return response


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upgrade_plan(request):
    """Endpoint to upgrade a user to the 'pro' plan by verifying a transaction."""
    user = request.user
    transaction_id = request.data.get('transaction_id')
    
    if not transaction_id:
        return Response({'error': 'No transaction ID provided. Upgrades require valid payment verification.'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        txn = Transaction.objects.get(id=transaction_id, user=user)
        if txn.status != 'captured':
            return Response({'error': 'Payment not completed.'}, status=status.HTTP_402_PAYMENT_REQUIRED)
            
        if hasattr(user, 'profile'):
            if user.profile.plan != 'pro':
                user.profile.plan = txn.plan
            user.profile.save()
            return Response({
                'message': f'Successfully upgraded to {user.profile.plan.title()}',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'name': f"{user.first_name} {user.last_name}".strip() or user.email,
                    'plan': user.profile.plan,
                    'downloads_used': user.profile.downloads_used,
                }
            })
    except Transaction.DoesNotExist:
        return Response({'error': 'Invalid transaction.'}, status=status.HTTP_404_NOT_FOUND)
        
    return Response({'error': 'Profile not found.'}, status=status.HTTP_400_BAD_REQUEST)


# ──────────────────────────────────────────────────────────────────────────────
# OFFER ENDPOINT
# ──────────────────────────────────────────────────────────────────────────────

@api_view(['GET'])
def get_active_offer(request):
    return Response({'is_active': False})


llm_api_key = os.getenv("LLM_API_KEY", "")
# Default to Groq Llama 3 endpoint if not provided
llm_base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
llm_model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")


@ratelimit(key='user_or_ip', rate='10/m', block=True)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([WritingThrottle])
def optimize_resume(request):
    """
    Takes the user's resume and JD, checks if user is on Pro plan,
    then rewrites bullet points using LLM.
    """
    cfg = config()
    if not cfg.ai_enabled:
        return Response({'error': 'AI assistance is disabled by the administrator.'}, status=403)
    if not (hasattr(request.user, 'profile') and request.user.profile.plan == 'pro'):
        return Response({'error': 'AI Resume Optimization is exclusively available on the ₹499 Pro plan.'}, status=status.HTTP_403_FORBIDDEN)
    from .ai import client_config
    connection = client_config(cfg)
    llm_api_key, llm_base_url, llm_model = connection['api_key'], connection['base_url'], connection['model']
    try:
        data = request.data
        job_desc = data.get('jobDesc', '')
        bullets = data.get('experienceBullets')
        if bullets is None:
            resume_data = data.get('resumeData', {})
            experience = resume_data.get('experience', []) if isinstance(resume_data, dict) else None
            if not isinstance(experience, list) or len(experience) > 100 or not all(isinstance(row, dict) for row in experience):
                return Response({'error': 'Provide up to 100 experience entries.'}, status=400)
            bullets = [row.get('bullets', '') for row in experience]
        if not isinstance(job_desc, str) or len(job_desc) > 20000:
            return Response({'error': 'Job description must be text under 20,000 characters.'}, status=400)
        if (not isinstance(bullets, list) or len(bullets) > 100
                or not all(isinstance(value, str) for value in bullets)
                or sum(map(len, bullets)) > 20000):
            return Response({'error': 'Provide experience bullets under 20,000 characters total.'}, status=400)

        if not llm_api_key and not llm_base_url.startswith("http://localhost"):
            return Response({'error': 'LLM API not configured on server.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        from openai import OpenAI
        client = OpenAI(
            api_key=llm_api_key or "local",
            base_url=llm_base_url, timeout=45, max_retries=1
        )

        prompt = f"""
        You are an expert ATS Optimization tool.
        Here is the job description:
        {job_desc}

        Here is the user's current experience bullet points:
        {bullets}

        Rewrite these bullet points to better match the job description's keywords without making up false experience. Make them sound professional, action-oriented, and highlight the matching skills.
        Return the exact rewritten bullets in plain text, do NOT wrap in markdown or json. Use simple dashes or bullet points.
        """

        response = client.chat.completions.create(
            model=llm_model,
            messages=[{"role": "user", "content": prompt}]
        )

        optimized_bullets = response.choices[0].message.content
        return Response({'optimizedBullets': optimized_bullets}, status=status.HTTP_200_OK)

    except Exception as e:
        logging.error(f"optimize_resume error: {e}", exc_info=True)
        return Response({'error': 'An internal error occurred while optimizing. Please try again.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@ratelimit(key='user_or_ip', rate='10/m', block=True)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([WritingThrottle])
def parse_resume(request):
    """
    Takes extracted resume text and uses LLM to parse it into a structured JSON
    format that matches the frontend's initData schema.
    """
    cfg = config()
    if not cfg.ai_enabled:
        return Response({'error': 'AI assistance is disabled by the administrator.'}, status=403)
    if not (hasattr(request.user, 'profile') and request.user.profile.plan == 'pro'):
        return Response({'error': 'AI Resume Parsing is exclusively available on the ₹499 Pro plan.'}, status=status.HTTP_403_FORBIDDEN)
    from .ai import client_config
    connection = client_config(cfg)
    llm_api_key, llm_base_url, llm_model = connection['api_key'], connection['base_url'], connection['model']
    try:
        data = request.data
        resume_text = data.get('text', '')

        if not isinstance(resume_text, str) or len(resume_text.strip()) < 50:
            return Response({'error': 'Resume text is too short or empty.'}, status=status.HTTP_400_BAD_REQUEST)
            
        if len(resume_text) > 20000:
            return Response({'error': 'Resume text is too large to process. Please reduce the size.'}, status=status.HTTP_400_BAD_REQUEST)

        if not llm_api_key and not llm_base_url.startswith("http://localhost"):
            return Response({'error': 'LLM API not configured on server.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        from openai import OpenAI
        client = OpenAI(
            api_key=llm_api_key or "local",
            base_url=llm_base_url, timeout=45, max_retries=1
        )

        prompt = f"""
        You are an expert resume parser. I will provide you with the raw text extracted from a resume.
        Your task is to parse this information into a highly structured JSON format.
        
        Extract as much information as possible.
        If a field is not found in the resume, leave it as an empty string (or empty array).
        Do not make up information.
        
        The JSON MUST perfectly match this exact schema:
        {{
          "personal": {{ "firstName": "", "lastName": "", "title": "", "email": "", "phone": "", "location": "", "linkedin": "", "website": "", "github": "" }},
          "summary": "",
          "experience": [{{ "id": 1, "jobTitle": "", "company": "", "location": "", "startDate": "", "endDate": "", "current": false, "bullets": "" }}],
          "education": [{{ "id": 1, "degree": "", "field": "", "school": "", "location": "", "startDate": "", "endDate": "", "gpa": "", "honors": "" }}],
          "skills": [{{ "id": 1, "category": "Technical Skills", "skills": [] }}],
          "projects": [{{ "id": 1, "name": "", "tech": "", "link": "", "desc": "" }}],
          "certifications": [{{ "id": 1, "name": "", "issuer": "", "date": "", "expiry": "" }}],
          "languages": [{{ "id": 1, "language": "", "proficiency": "Fluent" }}]
        }}
        
        Important formatting rules for the JSON:
        - "experience.bullets" should be a single string containing the job description/bullets. If there are multiple bullets, join them with a newline block or space.
        - Date formats can be kept as they are found (e.g. "Jan 2020", "2021").
        - For "skills", you can group them under different categories if applicable, or just put them all under "Technical Skills". "skills" array must be an array of strings.
        - Ensure IDs are unique sequential integers starting from 1 for each array.
        - Return ONLY the valid JSON object, without markdown formatting or code blocks.
        
        Here is the raw resume text:
        ---
        {resume_text}
        """

        response = client.chat.completions.create(
            model=llm_model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )

        parsed_json_str = response.choices[0].message.content
        # Clean up if Gemini returns markdown block
        if parsed_json_str.startswith('```json'):
            parsed_json_str = parsed_json_str[7:]
        if parsed_json_str.startswith('```'):
            parsed_json_str = parsed_json_str[3:]
        if parsed_json_str.endswith('```'):
            parsed_json_str = parsed_json_str[:-3]
            
        import json
        parsed_data = json.loads(parsed_json_str.strip())

        return Response(parsed_data, status=status.HTTP_200_OK)

    except Exception as e:
        logging.error(f"parse_resume error: {e}", exc_info=True)
        return Response({'error': 'An internal error occurred while parsing. Please try again.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




@api_view(['POST'])
@permission_classes([IsAuthenticated])
def apply_promo_code(request):
    return Response({'error': 'Discount codes are not enabled. Choose Basic or Pro.'}, status=400)


@api_view(['POST'])
def run_migrations(request):
    """
    Runs pending Django migrations against the configured database.
    Requires MIGRATE_SECRET to be set in the environment and supplied via the
    X-Migrate-Secret header or JSON body {"secret": "..."} (never via URL query
    parameters, which can leak into server logs and browser history).

    REMOVE or leave MIGRATE_SECRET unset after running migrations in production.
    """
    migrate_secret = os.environ.get('MIGRATE_SECRET', '')
    if not migrate_secret:
        return Response(
            {'error': 'MIGRATE_SECRET environment variable is not set on the server.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    provided_secret = request.headers.get('X-Migrate-Secret') or request.data.get('secret', '')
    if not isinstance(provided_secret, str) or not hmac.compare_digest(provided_secret, migrate_secret):
        return Response({'error': 'Invalid secret.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        from django.core.management import call_command
        from io import StringIO
        out = StringIO()
        call_command('migrate', '--no-input', stdout=out, stderr=out)
        output = out.getvalue()
        return Response({
            'status': 'success',
            'message': 'Migrations completed.',
            'output': output,
        })
    except Exception:
        logging.error("run_migrations error", exc_info=True)
        return Response(
            {'error': 'Migration failed. Check server logs for details.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@ratelimit(key='user_or_ip', rate='20/m', block=True)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def track_ats(request):
    """
    Called when a user views their ATS report.
    Free users get 3 views.
    """
    user = request.user
    profile = UserProfile.objects.select_for_update().filter(user=user).first()
    if not profile:
        return Response({'error': 'Profile not found.'}, status=status.HTTP_400_BAD_REQUEST)

    cfg = config()
    if profile.plan not in ('starter', 'pro'):
        return Response({'allowed': False, 'error': 'Choose a paid plan to access ATS reports.'}, status=402)
    user_limit = cfg.starter_ats_limit if profile.plan == 'starter' else cfg.free_ats_limit

    if profile.plan == 'pro':
        return Response({
            'allowed': True,
            'ats_reports_used': profile.ats_reports_used,
            'ats_report_limit': None
        })

    if profile.ats_reports_used >= user_limit:
        return Response({
            'allowed': False,
            'ats_reports_used': profile.ats_reports_used,
            'ats_report_limit': user_limit,
            'error': f'You have used all {user_limit} ATS reports on your {profile.plan.title()} plan. Upgrade to Pro for unlimited reports.',
        }, status=status.HTTP_402_PAYMENT_REQUIRED)

    profile.ats_reports_used += 1
    profile.save()

    return Response({
        'allowed': True,
        'ats_reports_used': profile.ats_reports_used,
        'ats_report_limit': user_limit,
    })
