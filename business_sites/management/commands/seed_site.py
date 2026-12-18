"""Sayt profili, demo katalog va savol-javoblarni bazaga boshlang‘ich marta kiritish.

Ishlatish: python manage.py seed_site
Qayta ishga tushirilsa, admin panelda o‘zgartirilgan yozuvlarga tegmaydi.
"""
from django.core.management.base import BaseCommand

from business_sites.models import BusinessProfile, CatalogItem, FaqItem, SiteText
from business_sites.site_data import SITE


class Command(BaseCommand):
    help = "Sayt profili, boshlang‘ich katalog va savol-javoblarni bazaga kiritadi"

    def handle(self, *args, **options):
        _, created = BusinessProfile.objects.get_or_create(
            pk=1,
            defaults={
                "title": SITE["title"],
                "category": SITE["category"],
                "hero": SITE["hero"],
                "description": SITE["description"],
                "phone": SITE["phone"],
                "address": SITE["address"],
                "working_hours": SITE["hours"],
                "accent_color": SITE["color"],
            },
        )
        items = faq = 0
        if not CatalogItem.objects.exists():
            for position, (name, description, price, section, meta) in enumerate(SITE["items"]):
                CatalogItem.objects.create(
                    name=name, description=description, price=price,
                    section=section, meta=meta, position=position,
                )
                items += 1
        if not FaqItem.objects.exists():
            for position, (question, answer) in enumerate(SITE["faq"]):
                FaqItem.objects.create(question=question, answer=answer, position=position)
                faq += 1

        if not SiteText.objects.exists():
            SiteText.objects.bulk_create(
                SiteText(key=key, text=SITE["labels"].get(key, "")) for key, _ in SiteText.KEYS
            )

        profile_status = "yaratildi" if created else "oldindan mavjud"
        self.stdout.write(self.style.SUCCESS(
            f"Profil {profile_status}; {items} ta katalog yozuvi va {faq} ta savol-javob qo‘shildi."
        ))
