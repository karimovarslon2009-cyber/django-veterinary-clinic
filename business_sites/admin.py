"""Admin panelda sayt ma’lumoti, katalog va mijoz murojaatlarini boshqarish."""
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from django.urls import reverse

from .models import BusinessProfile, CatalogItem, FaqItem, Inquiry, SiteText
from .site_data import SITE

admin.site.site_header = f"{SITE['title']} — boshqaruv paneli"
admin.site.site_title = SITE["title"]
admin.site.index_title = "Sayt va murojaatlarni boshqarish"


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    """Sayt nomi, aloqa ma’lumotlari va asosiy rangni tahrirlash."""
    list_display = ("title", "category", "phone", "address")
    fieldsets = (
        ("Sayt matnlari", {"fields": ("title", "category", "hero", "description")}),
        ("Brend rasmlari", {"fields": ("logo_image", "cover_image")}),
        ("Aloqa", {"fields": ("phone", "address", "working_hours", "telegram", "instagram", "payment_instructions")}),
        ("Ko‘rinish", {"fields": ("accent_color",)}),
    )

    def has_add_permission(self, request):
        return not BusinessProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CatalogItem)
class CatalogItemAdmin(admin.ModelAdmin):
    """Saytdagi mahsulot yoki xizmatlarni qo‘shish va tahrirlash."""
    list_display = ("name", "section", "price", "meta", "is_active", "position")
    list_editable = ("price", "is_active", "position")
    list_filter = ("is_active", "section")
    search_fields = ("name", "description")
    ordering = ("position", "name")


@admin.register(SiteText)
class SiteTextAdmin(admin.ModelAdmin):
    list_display = ("key", "text")
    list_editable = ("text",)
    list_display_links = ("key",)


@admin.register(FaqItem)
class FaqItemAdmin(admin.ModelAdmin):
    """Bosh sahifadagi savol-javoblarni tahrirlash."""
    list_display = ("question", "is_active", "position")
    list_editable = ("is_active", "position")
    search_fields = ("question", "answer")


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    """Murojaat, to‘lov cheki va qo‘lda tasdiqlash jarayonini boshqarish."""
    list_display = ("created_at", "site_name", "name", "phone", "topic", "payment_method", "payment_status", "status")
    list_editable = ("status",)
    date_hierarchy = "created_at"
    list_filter = ("status", "payment_method", "payment_status", "site_slug", "created_at")
    search_fields = ("name", "phone", "topic", "message", "site_name")
    readonly_fields = ("created_at", "payment_reviewed_at", "payment_proof_link")
    fields = ("site_name", "site_slug", "name", "phone", "topic", "message", "status", "payment_method", "payment_status", "payment_proof_link", "payment_review_note", "payment_reviewed_at", "created_at")
    actions = ("confirm_payment", "reject_payment")
    ordering = ("-created_at",)
    list_per_page = 50

    @admin.display(description="Chek / skrinshot")
    def payment_proof_link(self, obj):
        if not obj or not obj.payment_proof:
            return "Chek yuklanmagan (naqd to‘lov yoki yangi murojaat)"
        url = reverse("payment_proof", args=[obj.pk])
        return format_html('<a href="{}">Chekni xavfsiz yuklab olish</a>', url)

    @admin.action(description="Tanlangan karta/naqd to‘lovlarni tasdiqlash")
    def confirm_payment(self, request, queryset):
        count = queryset.update(payment_status=Inquiry.PaymentStatus.CONFIRMED, payment_reviewed_at=timezone.now())
        self.message_user(request, f"{count} ta to‘lov tasdiqlandi.")

    @admin.action(description="Tanlangan to‘lovlarni rad etish / qayta tekshirish")
    def reject_payment(self, request, queryset):
        count = queryset.update(payment_status=Inquiry.PaymentStatus.REJECTED, payment_reviewed_at=timezone.now())
        self.message_user(request, f"{count} ta to‘lov qayta tekshiruvga belgilandi.")
