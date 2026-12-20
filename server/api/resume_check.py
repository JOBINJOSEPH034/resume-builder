"""Deterministic, explainable resume/JD assessment. No hiring probability claims."""
import hashlib
import json
import re
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view,permission_classes,throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from .models import ResumeCheck,UserProfile
from .workspace import config

TERMS = ['Python','JavaScript','TypeScript','Java','React','Angular','Vue','Node.js','Django','Flask','SQL','PostgreSQL','MySQL','MongoDB','AWS','Azure','GCP','Docker','Kubernetes','Git','HTML','CSS','C++','C#','.NET','REST APIs','GraphQL','Linux','Excel','Power BI','Tableau','Figma','Photoshop','AutoCAD','Salesforce','SAP','Tally','Accounting','Bookkeeping','Financial reporting','Budgeting','Forecasting','Auditing','GST','Payroll','Recruitment','Onboarding','Employee relations','Project management','Agile','Scrum','Stakeholder management','Customer service','Sales','Lead generation','Negotiation','Digital marketing','SEO','Content writing','Social media','Market research','Data analysis','Machine learning','Statistics','User research','UX design','UI design','Prototyping','Accessibility','Quality assurance','Testing','Supply chain','Inventory management','Procurement','Logistics','Teaching','Lesson planning','Curriculum development','Patient care','Clinical assessment','Risk management','Compliance','Technical writing','Communication','Leadership','Problem solving']
ALIASES = {'node.js':['nodejs','node js'],'rest apis':['rest api','restful api','restful apis'],'postgresql':['postgres'],'c#':['c sharp'],'c++':['cpp'],'power bi':['powerbi'],'ux design':['user experience design'],'ui design':['user interface design']}


class CheckThrottle(UserRateThrottle):
    rate='15/minute'
    scope='resume_check'


def match(text,term):
    for phrase in [term,*ALIASES.get(term.lower(),[])]:
        pattern=r'(?<![\w])'+re.escape(phrase).replace(r'\ ',r'\s+')+r'(?![\w])'
        for found in re.finditer(pattern,text,re.I):
            preceding=text[max(0,found.start()-65):found.start()]
            if re.search(r'\b(no|not|without|lack|lacking)(?:\s+[\w-]+){0,4}\s*$',preceding,re.I) and not re.search(r'not\s+only\s*$',preceding,re.I):
                continue
            return text[max(0,found.start()-60):min(len(text),found.end()+100)].replace('\n',' ').strip()
    return None


def extract_requirements(jd):
    requirements = []
    for term in TERMS:
        if match(jd, term):
            requirements.append(term)
            if len(requirements) == 30:
                break
    return requirements


def assess(text,jd,requirements):
    evidence = []
    for term in requirements:
        excerpt = match(text, term)
        evidence.append({'requirement': term, 'matched': bool(excerpt), 'evidence': excerpt or ''})
    matched=sum(item['matched'] for item in evidence)
    job_score=round(matched/len(requirements)*100)
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    words=len(text.split())
    checks=[
        ('Contact email',bool(re.search(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',text)),'Add a professional contact email.'),
        ('Clear profile section',bool(re.search(r'\b(summary|profile|objective)\b',text,re.I)),'Add a concise profile summary grounded in your background.'),
        ('Experience or projects',bool(re.search(r'\b(experience|projects|internships|employment)\b',text,re.I)),'Use an Experience or Projects heading. Early-career candidates can use real projects.'),
        ('Clear skills section',bool(re.search(r'\b(skills|competencies|technologies)\b',text,re.I)),'Group your actual skills under a clear heading.'),
        ('Dates provided',bool(re.search(r'\b(?:19|20)\d{2}\b',text)),'Check that education, projects and roles include accurate dates.'),
        ('Specific action language',bool(re.search(r'\b(built|developed|led|managed|created|improved|designed|analyzed|delivered|supported|taught|coordinated|resolved|organized)\b',text,re.I)),'Describe what you actually did using specific action language.'),
    ]
    quality=round(sum(ok for _,ok,_ in checks)/len(checks)*100)
    readability_checks=[('Enough extracted text',words>=80),('Recognizable text',len(re.findall(r'[A-Za-z]',text))/max(len(text),1)>.35),('Manageable document length',words<=1800),('Line structure preserved',len(lines)>=5)]
    readability=round(sum(ok for _,ok in readability_checks)/len(readability_checks)*100)
    overall=round(.7*job_score+.2*quality+.1*readability)
    suggestions=[message for _,ok,message in checks if not ok]
    missing=[item['requirement'] for item in evidence if not item['matched']]
    if missing:
        suggestions.insert(0,'Review missing requirements: '+', '.join(missing)+'. Add only skills and experience you can substantiate; otherwise treat these as gaps or learning goals.')
    repeated=[term for term in requirements if len(re.findall(re.escape(term),text,re.I))>8]
    if repeated:
        suggestions.append('Check repeated keywords for natural language and useful evidence. Repetition does not earn extra match points.')
    return {'version':'rc-assessment-1','overall':overall,'job_match':job_score,'content_quality':quality,'text_readability':readability,'word_count':words,'matched_count':matched,'requirement_count':len(requirements),'evidence':evidence,'checks':[{'label':label,'passed':ok} for label,ok,_ in checks],'readability_checks':[{'label':label,'passed':ok} for label,ok in readability_checks],'suggestions':suggestions,'method':'Overall = 70% exact requirement coverage + 20% content checklist + 10% extracted-text readability. Each requirement counts once.','limitations':'This is a rule-based assessment, not an employer ATS score or a hiring prediction. Keyword presence does not verify proficiency. Original PDF layout, reading order, experience seniority and contextual meaning require human review.'}


def usage(user, *, profile=None, cfg=None):
    profile = profile if profile is not None else UserProfile.objects.get(user=user)
    cfg = cfg if cfg is not None else config()
    limit=None if profile.plan=='pro' else cfg.starter_ats_limit if profile.plan=='starter' else cfg.free_ats_limit
    used=profile.ats_reports_used if profile.plan in ('starter','pro') else profile.free_checks_used
    return {'used':used,'limit':limit,'remaining':None if limit is None else max(0,limit-used)}


def validate_text(value,min_length,label):
    if not isinstance(value,str) or not min_length<=len(value.strip())<=20000:
        raise ValueError(f'{label} must contain {min_length}–20,000 characters.')
    return value.strip()


@api_view(['POST'])
@throttle_classes([CheckThrottle])
def requirements(request):
    try:
        jd=validate_text(request.data.get('job_description'),60,'Job description')
    except ValueError as exc:
        return Response({'error':str(exc)},status=400)
    return Response({'requirements':extract_requirements(jd)})


@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([CheckThrottle])
def reports(request):
    if request.method=='GET':
        rows = ResumeCheck.objects.filter(user=request.user).order_by('-created_at').values(
            'id', 'title', 'created_at', 'report__overall', 'report__job_match'
        )[:100]
        return Response({'usage': usage(request.user), 'reports': [
            {'id': row['id'], 'title': row['title'], 'created_at': row['created_at'],
             'overall': row['report__overall'], 'job_match': row['report__job_match']}
            for row in rows
        ]})
    cfg = config()
    if not cfg.resume_check_enabled:
        return Response({'error':'Resume checks are temporarily disabled.'},status=403)
    try:
        text=validate_text(request.data.get('resume_text'),100,'Resume text')
        jd=validate_text(request.data.get('job_description'),60,'Job description')
        title=request.data.get('title','Resume review')
        if not isinstance(title,str) or not 1<=len(title.strip())<=160:
            raise ValueError('Enter a report title under 160 characters.')
        terms=request.data.get('requirements')
        if terms is None:
            terms=extract_requirements(jd)
        if not isinstance(terms,list) or not 1<=len(terms)<=30 or not all(isinstance(term,str) and 2<=len(term.strip())<=100 for term in terms):
            raise ValueError('Add 1–30 specific job requirements, one per line. Review them against the job description.')
        terms=list(dict.fromkeys(term.strip() for term in terms))
        if any(not match(jd,term) for term in terms):
            raise ValueError('Each scored requirement must appear in the job description. Use the employer’s wording.')
    except ValueError as exc:
        return Response({'error':str(exc)},status=400)
    digest=hashlib.sha256(json.dumps([text,jd,sorted(terms),'rc-assessment-1']).encode()).hexdigest()
    with transaction.atomic():
        profile=UserProfile.objects.select_for_update().get(user=request.user)
        row=ResumeCheck.objects.filter(user=request.user,digest=digest).first()
        if row:
            if row.title!=title.strip():
                row.title=title.strip();row.save(update_fields=['title'])
            return Response({'id':row.pk,'report':row.report,'usage':usage(request.user, profile=profile, cfg=cfg),'cached':True})
        current_usage=usage(request.user, profile=profile, cfg=cfg)
        if current_usage['remaining']==0:
            return Response({'error':'Your included resume checks are used. Choose Basic or Pro to run more checks. You can still view your saved reports.','upgrade_required':True,'usage':current_usage},status=402)
        if ResumeCheck.objects.filter(user=request.user).order_by()[99:100].exists():
            return Response({'error':'Your report library is full. Delete an older report before creating another.'},status=409)
        result=assess(text,jd,terms)
        row=ResumeCheck.objects.create(user=request.user,title=title.strip(),digest=digest,resume_text=text,job_description=jd,requirements=terms,report=result)
        counter='ats_reports_used' if profile.plan in ('starter','pro') else 'free_checks_used'
        setattr(profile,counter,getattr(profile,counter)+1);profile.save(update_fields=[counter])
    return Response({'id':row.pk,'report':result,'usage':usage(request.user, profile=profile, cfg=cfg),'cached':False},status=201)


@api_view(['GET','DELETE'])
@permission_classes([IsAuthenticated])
def detail(request,pk):
    row=get_object_or_404(ResumeCheck,user=request.user,pk=pk)
    if request.method=='DELETE':
        row.delete()
        return Response(status=204)
    return Response({'id':row.pk,'title':row.title,'resume_text':row.resume_text,'job_description':row.job_description,'requirements':row.requirements,'report':row.report,'usage':usage(request.user)})
