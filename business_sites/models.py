"""Django modellari: sayt sozlamalari, katalog va mijoz murojaatlari."""
import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.validators import RegexValidator
from django.db import models

hex_color_validator = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message="Rang #RRGGBB formatida bo‘lishi kerak. Masalan: #2563EB",
)


class PrivateStorage(FileSystemStorage):
    """To‘lov cheklari uchun yopiq omborxona: fayllar PRIVATE_MEDIA_ROOT da, ommaviy URL yo‘q."""

    @property
    def base_location(self):
        return self._value_or_setting(self._location, settings.PRIVATE_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("To‘lov chekining ommaviy manzili yo‘q.")


def private_storage():
    return PrivateStorage()


def validate_site_image(upload):
    """Only small, real raster image files are allowed for public business imagery."""
    from pathlib import Path
    from django.core.exceptions import ValidationError
    if upload.size > 8 * 1024 * 1024:
        raise ValidationError("Rasm 8 MB dan kichik bo‘lishi kerak.")
    ext = Path(upload.name).suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise ValidationError("Faqat JPG, PNG yoki WEBP rasm yuklang.")
    opened_here = False
    try:
        if hasattr(upload, "closed") and upload.closed:
            upload.open("rb")
            opened_here = True
        header = upload.read(16)
        if hasattr(upload, "seek"):
            upload.seek(0)
    except (OSError, ValueError):
        raise ValidationError("Rasm faylini o‘qib bo‘lmadi.")
    finally:
        if opened_here:
            upload.close()
    valid = (
        (ext == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n"))
        or (ext in {".jpg", ".jpeg"} and header.startswith(b"\xff\xd8\xff"))
        or (ext == ".webp" and header.startswith(b"RIFF") and header[8:12] == b"WEBP")
    )
    if not valid:
        raise ValidationError("Yuklangan fayl JPG, PNG yoki WEBP rasm bo‘lishi kerak.")


class BusinessProfile(models.Model):
    """Admin paneldan tahrirlanadigan bitta biznes sayt profili."""
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    title = models.CharField("Sayt nomi", max_length=120)
    category = models.CharField("Yo‘nalish", max_length=80)
    hero = models.CharField("Bosh sahifa sarlavhasi", max_length=180)
    description = models.TextField("Qisqa tavsif")
    phone = models.CharField("Telefon", max_length=40)
    address = models.CharField("Manzil", max_length=180)
    working_hours = models.CharField("Ish vaqti", max_length=120, blank=True, help_text="Masalan: Dushanba–shanba, 09:00–19:00")
    telegram = models.URLField("Telegram havolasi", blank=True, help_text="Masalan: https://t.me/biznes_nomi")
    instagram = models.URLField("Instagram havolasi", blank=True)
    logo_image = models.FileField("Logo rasmi", upload_to="brand/logo/", blank=True, validators=[validate_site_image], help_text="JPG/PNG/WEBP, 8 MB gacha.")
    cover_image = models.FileField("Hero muqova rasmi", upload_to="brand/cover/", blank=True, validators=[validate_site_image], help_text="Hero yonidagi rasm. JPG/PNG/WEBP, 8 MB gacha.")
    payment_instructions = models.TextField("Karta orqali to‘lov ma’lumoti", blank=True, help_text="Karta raqami yoki to‘lov bo‘yicha ko‘rsatma. Saytda karta to‘lovi tanlanganda ko‘rsatiladi.")
    accent_color = models.CharField(
        "Asosiy rang", max_length=7, default="#2563EB", validators=[hex_color_validator]
    )

    class Meta:
        verbose_name = "Biznes sayt ma’lumoti"
        verbose_name_plural = "Biznes sayt ma’lumoti"

    def __str__(self):
        return self.title


class SiteText(models.Model):
    """Tugma, bo‘lim sarlavhasi va izohlar. Yozuv bo‘lmasa, demo matn ko‘rsatiladi."""
    KEYS = [
        ("cta", "Asosiy tugma"),
        ("catalog", "Katalog sarlavhasi"),
        ("catalog_text", "Katalog izohi"),
        ("item", "Katalogdagi har bir yozuv tugmasi"),
        ("search", "Qidiruv maydonidagi yozuv"),
        ("contact", "Aloqa sahifasi sarlavhasi"),
        ("contact_text", "Aloqa sahifasi izohi"),
        ("details", "Formadagi qo‘shimcha bo‘lim sarlavhasi"),
        ("submit", "Forma yuborish tugmasi"),
        ("faq", "Savol-javob sarlavhasi"),
        ("visit", "Pastki bo‘lim sarlavhasi"),
        ("visit_text", "Pastki bo‘lim izohi"),
        ("note", "Qo‘shimcha eslatma"),
    ]
    key = models.CharField("Joyi", max_length=20, choices=KEYS, unique=True)
    text = models.TextField("Matn", max_length=400, blank=True)

    class Meta:
        verbose_name = "Sayt yozuvi"
        verbose_name_plural = "Sayt yozuvlari (tugmalar va sarlavhalar)"
        ordering = ["key"]

    def __str__(self):
        return self.get_key_display()


class CatalogItem(models.Model):
    """Saytda ko‘rsatiladigan mahsulot yoki xizmat. Admin paneldan qo‘shiladi."""
    name = models.CharField("Nomi", max_length=140)
    description = models.TextField("Tavsifi", blank=True)
    price = models.CharField("Narxi", max_length=80, blank=True)
    section = models.CharField("Bo‘lim", max_length=80, blank=True, help_text="Bir xil bo‘limdagi yozuvlar saytda birga chiqadi va filtr bo‘lib ko‘rinadi.")
    meta = models.CharField("Qisqa ma’lumot", max_length=80, blank=True, help_text="Masalan: 45 daqiqa, 2 kishilik, 1 kg")
    image = models.FileField("Mahsulot/xizmat rasmi", upload_to="catalog/", blank=True, validators=[validate_site_image], help_text="JPG/PNG/WEBP, 8 MB gacha.")
    is_active = models.BooleanField("Saytda ko‘rsatish", default=True)
    position = models.PositiveIntegerField("Tartib raqami", default=0)
    created_at = models.DateTimeField("Qo‘shilgan vaqt", auto_now_add=True)

    class Meta:
        ordering = ["position", "name"]
        verbose_name = "Mahsulot yoki xizmat"
        verbose_name_plural = "Mahsulotlar va xizmatlar"

    def __str__(self):
        return self.name


class FaqItem(models.Model):
    """Bosh sahifadagi “Ko‘p so‘raladigan savollar” bo‘limi."""
    question = models.CharField("Savol", max_length=200)
    answer = models.TextField("Javob")
    is_active = models.BooleanField("Saytda ko‘rsatish", default=True)
    position = models.PositiveIntegerField("Tartib raqami", default=0)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "Savol va javob"
        verbose_name_plural = "Savol va javoblar"

    def __str__(self):
        return self.question


class Inquiry(models.Model):
    """Sayt orqali yuborilgan buyurtma yoki aloqa so‘rovi."""
    class Status(models.TextChoices):
        NEW = "new", "Yangi"
        IN_PROGRESS = "in_progress", "Jarayonda"
        DONE = "done", "Yakunlandi"

    site_slug = models.SlugField("Sayt identifikatori", max_length=80, db_index=True)
    site_name = models.CharField("Sayt nomi", max_length=120)
    name = models.CharField("Mijoz ismi", max_length=120)
    phone = models.CharField("Telefon", max_length=40)
    topic = models.CharField("Mavzu", max_length=160, blank=True)
    message = models.TextField("Murojaat", blank=True)
    status = models.CharField("Holat", max_length=20, choices=Status.choices, default=Status.NEW)
    class PaymentMethod(models.TextChoices):
        LATER = "later", "Hozircha to‘lovsiz, avval kelishamiz"
        CASH = "cash", "Naqd"
        CARD = "card", "Karta o‘tkazmasi (chek/skrinshot bilan)"

    class PaymentStatus(models.TextChoices):
        NOT_REQUIRED = "none", "To‘lov tanlanmagan"
        PENDING = "pending", "Tasdiq kutilmoqda"
        CONFIRMED = "confirmed", "Admin tasdiqladi"
        REJECTED = "rejected", "Rad etildi / tekshirish kerak"

    payment_method = models.CharField("To‘lov usuli", max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.LATER)
    payment_status = models.CharField("To‘lov holati", max_length=12, choices=PaymentStatus.choices, default=PaymentStatus.NOT_REQUIRED)
    payment_proof = models.FileField("To‘lov cheki / skrinshoti", upload_to="payment_proofs/%Y/%m/", storage=private_storage, blank=True)
    payment_reviewed_at = models.DateTimeField("To‘lov ko‘rib chiqilgan vaqt", null=True, blank=True)
    payment_review_note = models.CharField("Admin izohi (to‘lov)", max_length=300, blank=True)
    created_at = models.DateTimeField("Yaratilgan vaqt", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Murojaat"
        verbose_name_plural = "Murojaatlar"

    def __str__(self):
        return f"{self.site_name}: {self.name} ({self.phone})"
