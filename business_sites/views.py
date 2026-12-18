"""Sahifalarni ko‘rsatish va formadan kelgan murojaatlarni saqlash."""
from pathlib import Path
from xml.sax.saxutils import escape

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import InquiryForm
from .models import BusinessProfile, CatalogItem, FaqItem, Inquiry, SiteText
from .site_data import SITE

ITEM_FIELDS = ("name", "description", "price", "section", "meta")


def text_on(color):
    """Berilgan fon rangida yaxshi o‘qiladigan matn rangini (oq yoki qora) tanlaydi."""
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(int(color[i:i + 2], 16)) for i in (1, 3, 5))
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    return "#ffffff" if 1.05 / (luminance + 0.05) >= (luminance + 0.05) / 0.06 else "#14181d"


def group_items(items):
    """Katalogni bo‘limlar bo‘yicha, birinchi uchragan tartibda guruhlaydi."""
    groups = {}
    for item in items:
        groups.setdefault(item["section"], []).append(item)
    return [{"name": name, "items_list": rows} for name, rows in groups.items()]


def get_site():
    """Sayt ma’lumotini yig‘adi: admindagi yozuvlar demo ma’lumotdan ustun turadi."""
    site = {**SITE, "payment_instructions": "", "telegram": "", "instagram": ""}
    profile = BusinessProfile.objects.first()
    if profile:
        site.update({
            "title": profile.title,
            "category": profile.category,
            "hero": profile.hero,
            "description": profile.description,
            "phone": profile.phone,
            "address": profile.address,
            "hours": profile.working_hours,
            "telegram": profile.telegram,
            "instagram": profile.instagram,
            "color": profile.accent_color,
            "payment_instructions": profile.payment_instructions,
            "logo_image_url": profile.logo_image.url if profile.logo_image else "",
            "cover_image_url": profile.cover_image.url if profile.cover_image else "",
        })

    if CatalogItem.objects.exists():
        catalog_items = [
            {**{field: getattr(item, field) for field in ITEM_FIELDS}, "image_url": item.image.url if item.image else ""}
            for item in CatalogItem.objects.filter(is_active=True)
        ]
    else:
        catalog_items = [dict(zip(ITEM_FIELDS, row), image_url="") for row in SITE["items"]]
    site["items_list"] = catalog_items
    site["groups"] = group_items(catalog_items)

    if FaqItem.objects.exists():
        site["faq"] = list(FaqItem.objects.filter(is_active=True).values("question", "answer"))
    else:
        site["faq"] = [{"question": question, "answer": answer} for question, answer in SITE["faq"]]

    site["labels"] = {**SITE["labels"], **{row.key: row.text for row in SiteText.objects.all()}}
    site["phone_link"] = "".join(char for char in site["phone"] if char.isdigit() or char == "+")
    site["on_color"] = text_on(site["color"])
    return site


def site_home(request):
    return render(request, "business_sites/home.html", {"site": get_site()})


def catalog(request):
    return render(request, "business_sites/catalog.html", {"site": get_site()})


def contact(request):
    site = get_site()
    if request.method == "POST":
        form = InquiryForm(request.POST, request.FILES)
        if form.is_valid():
            inquiry = form.save(commit=False)
            inquiry.site_slug = site["slug"]
            inquiry.site_name = site["title"][:120]
            inquiry.save()
            if inquiry.payment_method == Inquiry.PaymentMethod.CARD:
                text = "Murojaatingiz va to‘lov cheki qabul qilindi. Chek tekshirilgach, siz bilan bog‘lanamiz."
            else:
                text = "Murojaatingiz qabul qilindi. Ko‘rsatilgan raqam orqali siz bilan bog‘lanamiz."
            messages.success(request, text)
            return redirect("contact")
    else:
        # Bosh sahifadagi tanlovlar (?topic=...&check_in=...) formaga tayyor tushadi.
        allowed = ("topic", "message", *InquiryForm.EXTRA_FIELDS)
        form = InquiryForm(initial={key: request.GET[key][:300] for key in allowed if request.GET.get(key)})
    return render(request, "business_sites/contact.html", {"site": site, "form": form})


def legacy_redirect(request, slug, target):
    if slug != SITE["slug"]:
        raise Http404("Sayt topilmadi")
    query = request.META.get("QUERY_STRING", "")
    return redirect(reverse(target) + (f"?{query}" if query else ""), permanent=True)


def robots(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    return HttpResponse(
        f"User-agent: *\nDisallow: /admin/\nDisallow: /staff/\nSitemap: {sitemap_url}\n",
        content_type="text/plain; charset=utf-8",
    )


def sitemap(request):
    urls = "".join(
        f"<url><loc>{escape(request.build_absolute_uri(reverse(name)))}</loc></url>"
        for name in ("site_home", "catalog", "contact")
    )
    return HttpResponse(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
        content_type="application/xml",
    )


@staff_member_required
def payment_proof(request, inquiry_id):
    """Chek faylini faqat autentifikatsiyadan o‘tgan staff ko‘ra oladi."""
    inquiry = get_object_or_404(Inquiry, pk=inquiry_id)
    if not inquiry.payment_proof:
        raise Http404("To‘lov cheki topilmadi")
    try:
        handle = inquiry.payment_proof.open("rb")
    except (OSError, ValueError):
        raise Http404("To‘lov cheki topilmadi")
    return FileResponse(handle, as_attachment=True, filename=Path(inquiry.payment_proof.name).name)
