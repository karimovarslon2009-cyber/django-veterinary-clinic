"""Avtomatik testlar: sahifalar, forma, to‘lov cheki va admin boshqaradigan ma’lumotlar."""
import shutil
from io import StringIO
import tempfile
from datetime import timedelta

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import InquiryForm
from .models import BusinessProfile, CatalogItem, FaqItem, Inquiry, SiteText, validate_site_image
from .site_data import SITE

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\x0bIDATx\x9cc`\x00\x02\x00\x00\x05\x00\x01\xa5\xf6E@\x00\x00\x00\x00IEND\xaeB`\x82")
TEMP_DIR = tempfile.mkdtemp(prefix="business-site-tests-")


def sample_value(field):
    """Maydon turiga mos to‘g‘ri namunaviy qiymat."""
    if isinstance(field, forms.ChoiceField):
        return next(value for value, _label in field.choices if value)
    if isinstance(field, forms.DateField):
        return (timezone.localdate() + timedelta(days=3)).isoformat()
    if isinstance(field, forms.TimeField):
        return "10:30"
    if isinstance(field, forms.IntegerField):
        return str(max(field.min_value or 0, 2))
    if isinstance(field, forms.URLField):
        return "https://example.com"
    if isinstance(field, forms.EmailField):
        return "test@example.com"
    return "Sinov qiymati"


def valid_post(**extra):
    data = {"name": "Test User", "phone": "+998 90 123 45 67", "topic": "Sinov mavzusi", "message": "Sinov murojaati"}
    if SITE["payments"]:
        data["payment_method"] = "cash"
    data.update(extra)
    return data


@override_settings(MEDIA_ROOT=f"{TEMP_DIR}/media", PRIVATE_MEDIA_ROOT=f"{TEMP_DIR}/private")
class BusinessSiteTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_DIR, ignore_errors=True)

    def test_pages_load_with_default_catalog(self):
        for name in ("site_home", "catalog", "contact"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, SITE["title"])
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        catalog = self.client.get(reverse("catalog"))
        for row in SITE["items"]:
            self.assertContains(catalog, row[0])

    def test_home_links_and_prefills_contact(self):
        home = self.client.get(reverse("site_home"))
        self.assertContains(home, reverse("contact"))
        field_name = InquiryForm.EXTRA_FIELDS[0]
        value = sample_value(InquiryForm.base_fields[field_name])
        response = self.client.get(reverse("contact"), {"topic": "Tanlangan xizmat", field_name: value})
        self.assertContains(response, 'value="Tanlangan xizmat"')

    def test_old_urls_redirect(self):
        response = self.client.get(f"/s/{SITE['slug']}/catalog/")
        self.assertRedirects(response, reverse("catalog"), status_code=301)
        self.assertEqual(self.client.get("/s/boshqa-sayt/").status_code, 404)

    def test_robots_and_sitemap(self):
        self.assertContains(self.client.get("/robots.txt"), "Sitemap:")
        self.assertContains(self.client.get("/sitemap.xml"), "<loc>")

    def test_contact_form_saves_inquiry_and_business_details(self):
        extra = {name: sample_value(InquiryForm.base_fields[name]) for name in InquiryForm.EXTRA_FIELDS}
        if InquiryForm.DATE_RANGE:
            start, end = InquiryForm.DATE_RANGE
            extra[end] = (timezone.localdate() + timedelta(days=5)).isoformat()
        response = self.client.post(reverse("contact"), valid_post(**extra), follow=True)
        self.assertRedirects(response, reverse("contact"))
        self.assertContains(response, "qabul qilindi")
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.site_slug, SITE["slug"])
        for value in extra.values():
            self.assertIn(str(value), inquiry.message)

    def test_message_is_optional(self):
        response = self.client.post(reverse("contact"), valid_post(message=""))
        self.assertRedirects(response, reverse("contact"))

    def test_invalid_phone_past_date_and_bots_are_rejected(self):
        self.client.post(reverse("contact"), valid_post(phone="123"))
        self.client.post(reverse("contact"), valid_post(website="http://spam.example"))
        date_fields = [n for n in InquiryForm.EXTRA_FIELDS if isinstance(InquiryForm.base_fields[n], forms.DateField)]
        for name in date_fields:
            yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
            response = self.client.post(reverse("contact"), valid_post(**{name: yesterday}))
            self.assertContains(response, "O‘tib ketgan sana")
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_date_range_order(self):
        if not InquiryForm.DATE_RANGE:
            self.skipTest("Bu saytda sana oralig‘i yo‘q")
        start, end = InquiryForm.DATE_RANGE
        day = (timezone.localdate() + timedelta(days=4)).isoformat()
        response = self.client.post(reverse("contact"), valid_post(**{start: day, end: day}))
        self.assertContains(response, "boshlanish sanasidan keyin")
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_admin_content_overrides_demo_data(self):
        BusinessProfile.objects.create(
            title="O‘zgartirilgan sayt", category="Sinov", hero="Yangi sarlavha", description="Admin paneldan tahrirlandi.",
            phone="+998 90 111 22 33", address="Yangi manzil", working_hours="Har kuni 09:00–18:00", accent_color="#123456",
        )
        CatalogItem.objects.create(name="Yangi mahsulot", description="Admin qo‘shdi", price="50 000 so‘m", section="Yangi bo‘lim")
        FaqItem.objects.create(question="Admin savoli?", answer="Admin javobi.")
        home = self.client.get(reverse("site_home"))
        catalog = self.client.get(reverse("catalog"))
        self.assertContains(home, "O‘zgartirilgan sayt")
        self.assertContains(home, "Har kuni 09:00–18:00")
        self.assertContains(home, "--accent:#123456")
        self.assertContains(catalog, "Yangi mahsulot")
        self.assertContains(catalog, "Yangi bo‘lim")
        self.assertNotContains(catalog, SITE["items"][0][0])
        faq_home = self.client.get(reverse("site_home"))
        if "Ko‘p so‘raladigan" in SITE["labels"]["faq"] or "faq" in faq_home.content.decode():
            self.assertContains(faq_home, "Admin savoli?")

    def test_hidden_catalog_items_are_not_shown(self):
        CatalogItem.objects.create(name="Ko‘rinadigan", price="1")
        CatalogItem.objects.create(name="Yashirin taklif", price="1", is_active=False)
        catalog = self.client.get(reverse("catalog"))
        self.assertContains(catalog, "Ko‘rinadigan")
        self.assertNotContains(catalog, "Yashirin taklif")

    def test_seed_command_is_idempotent(self):
        from django.core.management import call_command
        call_command("seed_site", stdout=StringIO())
        call_command("seed_site", stdout=StringIO())
        self.assertEqual(BusinessProfile.objects.count(), 1)
        self.assertEqual(CatalogItem.objects.count(), len(SITE["items"]))
        self.assertEqual(FaqItem.objects.count(), len(SITE["faq"]))
        self.assertEqual(SiteText.objects.count(), len(SiteText.KEYS))

    def test_site_texts_are_editable_in_admin(self):
        SiteText.objects.create(key="cta", text="Hoziroq yozilish")
        SiteText.objects.create(key="submit", text="Jo‘natish")
        self.assertContains(self.client.get(reverse("site_home")), "Hoziroq yozilish")
        self.assertContains(self.client.get(reverse("contact")), "Jo‘natish")

    def test_business_specific_fields_are_available(self):
        self.assertTrue(InquiryForm.EXTRA_FIELDS)
        page = self.client.get(reverse("contact")).content.decode()
        for field_name in InquiryForm.EXTRA_FIELDS:
            self.assertIn(f'name="{field_name}"', page)

    def test_card_payment_requires_valid_screenshot_and_is_private(self):
        if not SITE["payments"]:
            self.assertNotIn("payment_method", InquiryForm().fields)
            return
        response = self.client.post(reverse("contact"), valid_post(payment_method="card"))
        self.assertEqual(response.status_code, 200)
        fake = SimpleUploadedFile("receipt.png", b"not an image", content_type="image/png")
        self.client.post(reverse("contact"), valid_post(payment_method="card", payment_proof=fake))
        self.assertEqual(Inquiry.objects.count(), 0)
        proof = SimpleUploadedFile("receipt.png", PNG, content_type="image/png")
        response = self.client.post(reverse("contact"), valid_post(payment_method="card", payment_proof=proof))
        self.assertRedirects(response, reverse("contact"))
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.payment_status, Inquiry.PaymentStatus.PENDING)
        self.assertIn("private", inquiry.payment_proof.path)
        self.assertEqual(self.client.get(f"/media/{inquiry.payment_proof.name}").status_code, 404)

        url = reverse("payment_proof", args=[inquiry.pk])
        self.assertIn(self.client.get(url).status_code, (302, 403))
        staff = get_user_model().objects.create_superuser(username="reviewer", email="reviewer@example.com", password="Safe-test-password-987!")
        self.client.force_login(staff)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Disposition"].split(";")[0], "attachment")
        response.close()
        change = self.client.get(reverse("admin:business_sites_inquiry_change", args=[inquiry.pk]))
        self.assertContains(change, "Chekni xavfsiz yuklab olish")

    def test_payment_choices(self):
        if not SITE["payments"]:
            self.skipTest("Bu saytda to‘lov so‘ralmaydi")
        self.client.post(reverse("contact"), valid_post(payment_method="later"))
        self.client.post(reverse("contact"), valid_post(payment_method="cash"))
        statuses = sorted(Inquiry.objects.values_list("payment_method", "payment_status"))
        self.assertEqual(statuses, [("cash", "pending"), ("later", "none")])

    def test_admin_pages_open(self):
        staff = get_user_model().objects.create_superuser(username="boss", email="boss@example.com", password="Safe-test-password-987!")
        self.client.force_login(staff)
        for model in ("businessprofile", "sitetext", "catalogitem", "faqitem", "inquiry"):
            self.assertEqual(self.client.get(reverse(f"admin:business_sites_{model}_changelist")).status_code, 200)
            self.assertEqual(self.client.get(reverse(f"admin:business_sites_{model}_add")).status_code, 200)

    def test_owner_images_render(self):
        BusinessProfile.objects.create(
            title="Rasmli biznes", category="Sinov", hero="Sinov sarlavhasi", description="Rasm test",
            phone="+998 90 111 22 33", address="Toshkent", accent_color="#123456",
            logo_image=SimpleUploadedFile("logo.png", PNG, content_type="image/png"),
            cover_image=SimpleUploadedFile("cover.png", PNG, content_type="image/png"),
        )
        CatalogItem.objects.create(name="Rasmli taklif", price="30 000 so‘m", image=SimpleUploadedFile("item.png", PNG, content_type="image/png"))
        home = self.client.get(reverse("site_home"))
        self.assertContains(home, "/media/brand/logo/")
        self.assertContains(self.client.get(reverse("catalog")), "/media/catalog/")

    def test_image_validator_rejects_fake_image(self):
        with self.assertRaises(ValidationError):
            validate_site_image(SimpleUploadedFile("not-image.png", b"this is not png"))

    def test_not_found_page(self):
        response = self.client.get("/bunday-sahifa-yoq/")
        self.assertEqual(response.status_code, 404)
