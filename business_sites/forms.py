"""Veterinariya klinikasi sayti uchun murojaat formasi va yo‘nalishga mos qo‘shimcha maydonlar."""
from pathlib import Path

from django import forms
from django.utils import timezone

from .models import Inquiry
from .site_data import SITE


class InquiryForm(forms.ModelForm):
    """Mijoz murojaatini va shu biznesga kerakli ma’lumotlarni qabul qiladi."""
    pet_type = forms.ChoiceField(label='Hayvon turi', required=False, choices=[('', 'Tanlang'), ('It', 'It'), ('Mushuk', 'Mushuk'), ('Boshqa', 'Boshqa')])
    symptoms = forms.CharField(label='Alomatlar', required=False)
    appointment_date = forms.DateField(label='Qulay qabul sanasi', required=False, widget=forms.DateInput(attrs={"type": "date"}))
    urgency = forms.ChoiceField(label='Holat qanchalik shoshilinch?', required=False, choices=[('', 'Tanlang'), ('Shoshilinch', 'Shoshilinch'), ('Bugun/ertaga', 'Bugun/ertaga'), ('Rejali ko‘rik', 'Rejali ko‘rik')])

    payment_method = forms.ChoiceField(
        label="To‘lov usuli",
        choices=Inquiry.PaymentMethod.choices,
        initial=Inquiry.PaymentMethod.LATER,
        widget=forms.RadioSelect,
    )
    payment_proof = forms.FileField(
        label="Karta to‘lovi cheki yoki skrinshoti",
        required=False,
        help_text="PNG, JPG yoki WEBP rasm, 5 MB gacha.",
        widget=forms.FileInput(attrs={"accept": ".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"}),
    )
    # Botlar uchun tuzoq: odam bu maydonni ko‘rmaydi va to‘ldirmaydi.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))

    EXTRA_FIELDS = ('pet_type', 'symptoms', 'appointment_date', 'urgency')
    # (boshlanish, tugash) sanalari: tugash sanasi keyin bo‘lishi shart.
    DATE_RANGE = ()

    class Meta:
        model = Inquiry
        fields = ["name", "phone", "topic", "message"]
        labels = {
            "name": "Ismingiz",
            "phone": "Telefon raqamingiz",
            "topic": "Mavzu",
            "message": "Izoh (ixtiyoriy)",
        }
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone": forms.TextInput(attrs={"type": "tel", "inputmode": "tel", "placeholder": "+998 90 123 45 67", "autocomplete": "tel"}),
            "topic": forms.TextInput(attrs={"autocomplete": "off", "list": "topic-list"}),
            "message": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["message"].required = False
        today = timezone.localdate().isoformat()
        for field in self.fields.values():
            if isinstance(field, forms.DateField):
                field.widget.format = "%Y-%m-%d"
                field.widget.attrs["min"] = today
        if not SITE["payments"]:
            del self.fields["payment_method"]
            del self.fields["payment_proof"]

    # Shablonda maydonlarni guruhlab chiqarish uchun.
    def detail_fields(self):
        return [self[name] for name in ("topic", *self.EXTRA_FIELDS)]

    def person_fields(self):
        return [self[name] for name in ("name", "phone", "message")]

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("So‘rov qabul qilinmadi.")
        return ""

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        digits = "".join(character for character in phone if character.isdigit())
        if not 9 <= len(digits) <= 15:
            raise forms.ValidationError("Telefon raqamini to‘liq kiriting. Masalan: +998 90 123 45 67")
        return phone

    def clean_payment_proof(self):
        upload = self.cleaned_data.get("payment_proof")
        if not upload:
            return upload
        if upload.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Rasm hajmi 5 MB dan oshmasin.")
        ext = Path(upload.name).suffix.lower()
        if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise forms.ValidationError("Faqat PNG, JPG yoki WEBP skrinshot yuklang.")
        head = upload.read(16)
        upload.seek(0)
        valid = (
            (ext == ".png" and head.startswith(b"\x89PNG\r\n\x1a\n"))
            or (ext in {".jpg", ".jpeg"} and head.startswith(b"\xff\xd8\xff"))
            or (ext == ".webp" and head.startswith(b"RIFF") and head[8:12] == b"WEBP")
        )
        if not valid:
            raise forms.ValidationError("Fayl haqiqiy PNG, JPG yoki WEBP rasm emas.")
        return upload

    def clean(self):
        cleaned = super().clean()
        today = timezone.localdate()
        for name in self.EXTRA_FIELDS:
            if isinstance(self.fields[name], forms.DateField) and cleaned.get(name) and cleaned[name] < today:
                self.add_error(name, "O‘tib ketgan sana tanlandi. Bugungi yoki keyingi sanani tanlang.")
        if self.DATE_RANGE:
            start, end = (cleaned.get(name) for name in self.DATE_RANGE)
            if start and end and end <= start:
                self.add_error(self.DATE_RANGE[1], "Bu sana boshlanish sanasidan keyin bo‘lishi kerak.")
        if cleaned.get("payment_method") == Inquiry.PaymentMethod.CARD:
            if not cleaned.get("payment_proof") and "payment_proof" not in self.errors:
                self.add_error("payment_proof", "Karta orqali to‘lov uchun chek yoki skrinshot yuklang.")
        else:
            cleaned["payment_proof"] = None
        return cleaned

    def save(self, commit=True):
        """Biznesga xos maydonlarni murojaat matniga qo‘shib saqlaydi."""
        inquiry = super().save(commit=False)
        method = self.cleaned_data.get("payment_method") or Inquiry.PaymentMethod.LATER
        inquiry.payment_method = method
        inquiry.payment_proof = self.cleaned_data.get("payment_proof")
        inquiry.payment_status = (
            Inquiry.PaymentStatus.NOT_REQUIRED if method == Inquiry.PaymentMethod.LATER else Inquiry.PaymentStatus.PENDING
        )
        details = []
        for field_name in self.EXTRA_FIELDS:
            value = self.cleaned_data.get(field_name)
            if value not in (None, ""):
                details.append(f"{self.fields[field_name].label}: {value}")
        if details:
            inquiry.message = "\n\n".join(filter(None, [inquiry.message, "Qo‘shimcha ma’lumot:\n" + "\n".join(details)]))
        if commit:
            inquiry.save()
        return inquiry
