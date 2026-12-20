from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import ResumeCheck
from .models import UserProfile, Offer, Resume, Transaction, PromoCode, WorkspaceDocument, TutorialVideo, WorkspaceSettings

admin.site.site_header = 'Ready Candidate Administration'
admin.site.site_title = 'Ready Candidate'
admin.site.index_title = 'Manage your workspace'


@admin.register(WorkspaceSettings)
class WorkspaceSettingsAdmin(admin.ModelAdmin):
    readonly_fields = ('integration_status',)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        for name, field in form.base_fields.items():
            if name.startswith('starter_'):
                field.label = field.label.replace('Starter', 'Basic')
        return form

    @admin.display(description='Server configuration')
    def integration_status(self, obj):
        from django.utils.html import format_html_join
        from .integrations import integration_readiness
        return format_html_join('', '<p><strong>{}</strong> — {}<br><small>{}</small></p>', ((label, 'Configured' if ready else 'Needs setup', detail) for label, ready, detail in integration_readiness()))

    fieldsets = (
        ('Dashboard', {'fields': ('dashboard_title', 'dashboard_description', 'announcement', 'support_email')}),
        ('Workspace services', {'fields': ('resume_enabled', 'resume_check_enabled', 'linkedin_enabled', 'cover_enabled', 'learning_enabled')}),
        ('Plans & Pricing', {'fields': ('starter_price', 'pro_price')}),
        ('Plan limits', {'fields': ('free_ats_limit', 'starter_resume_limit', 'pro_resume_limit', 'starter_ats_limit', 'starter_download_limit')}),
        ('Integrations', {'fields': ('ai_enabled', 'ai_model', 'ai_base_url', 'payments_enabled', 'integration_status'), 'description': 'Keys are configured securely on the server. Enable checkout only after adding Razorpay keys and the signed webhook.'}),
    )

    def has_add_permission(self, request):
        return not WorkspaceSettings.objects.exists() and super().has_add_permission(request)


@admin.register(TutorialVideo)
class TutorialVideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'section', 'position', 'is_active')
    list_editable = ('position', 'is_active')
    list_filter = ('section', 'is_active')
    search_fields = ('title', 'description', 'written_content')


@admin.register(WorkspaceDocument)
class WorkspaceDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'kind', 'updated_at')
    list_filter = ('kind',)
    search_fields = ('title', 'user__email')
    readonly_fields = ('updated_at',)


# ── Inline UserProfile inside User admin ──────────────────────────────────────
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fields = ('plan', 'downloads_used', 'free_checks_used', 'ats_reports_used', 'created_at')
    readonly_fields = ('created_at',)


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('email', 'first_name', 'last_name', 'get_plan', 'get_downloads', 'date_joined', 'is_active')
    list_filter = ('is_active', 'profile__plan')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('-date_joined',)

    @admin.display(description='Plan')
    def get_plan(self, obj):
        return obj.profile.plan if hasattr(obj, 'profile') else '-'

    @admin.display(description='Downloads Used')
    def get_downloads(self, obj):
        return obj.profile.downloads_used if hasattr(obj, 'profile') else 0


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# ── Offer admin ───────────────────────────────────────────────────────────────
@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'free_downloads_allowed', 'ai_optimize_free', 'discount_text', 'created_at')
    list_editable = ('is_active',)
    fields = ('title', 'description', 'discount_text', 'free_downloads_allowed', 'ai_optimize_free', 'is_active')
    readonly_fields = ('created_at',)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

    class Media:
        css = {}


# ── PromoCode admin ───────────────────────────────────────────────────────────
@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percentage', 'is_active', 'times_used', 'max_uses', 'created_at')
    list_filter = ('is_active',)
    list_editable = ('is_active',)
    search_fields = ('code',)
    readonly_fields = ('times_used', 'created_at')



# ── Resume admin ──────────────────────────────────────────────────────────────
@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('title', 'template', 'get_user_email', 'created_at', 'updated_at')
    list_filter = ('created_at',)
    search_fields = ('user__email',)
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)

    @admin.display(description='User Email')
    def get_user_email(self, obj):
        return obj.user.email if obj.user else 'Anonymous'


# ── Transaction admin ─────────────────────────────────────────────────────────
@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_user_email', 'plan', 'amount', 'currency', 'status', 'created_at')
    list_filter = ('plan', 'status', 'currency')
    search_fields = ('user__email', 'razorpay_order_id', 'razorpay_payment_id')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    @admin.display(description='User Email')
    def get_user_email(self, obj):
        return obj.user.email if obj.user else 'Anonymous'


# Retain legacy records in the database; these promotions no longer grant access.
admin.site.unregister(Offer)
admin.site.unregister(PromoCode)


@admin.register(ResumeCheck)
class ResumeCheckAdmin(admin.ModelAdmin):
    list_display=('title','user','created_at')
    search_fields=('title','user__email')
    readonly_fields=('user','digest','created_at','report','resume_text','job_description','requirements')
    fields=('user','title','resume_text','job_description','requirements','report','digest','created_at')

    def has_add_permission(self,request):
        return False
