"""Veterinariya klinikasi: boshlang‘ich matn, katalog va savol-javoblar.

Admin panelda profil, katalog yoki savollar kiritilsa, saytda o‘shalar ko‘rinadi.
Narxlar namuna sifatida berilgan: ishga tushirishdan oldin haqiqiysiga almashtiring.
"""

# items: (nomi, tavsifi, narxi, bo‘limi, qisqa ma’lumot)   faq: (savol, javob)
SITE = {'slug': 'veterinary-clinic',
 'title': 'Veterinariya klinikasi',
 'category': 'It, mushuk va mayda hayvonlar shifoxonasi',
 'color': '#00796b',
 'hero': 'Qanchalik shoshilinch? Alomatga qarab yo‘l ko‘rsatamiz',
 'description': 'Ko‘rik, emlash, laboratoriya, UZI va jarrohlik. Navbatchi shifokor har kuni 21:00 gacha, shoshilinch holatda oldindan qo‘ng‘iroq '
                'qiling.',
 'phone': '+998 90 000 00 00',
 'address': 'Toshkent shahri',
 'hours': 'Har kuni, 08:00–21:00',
 'fonts': 'family=Bree+Serif&family=Lato:wght@400;700',
 'payments': True,
 'has_script': False,
 'labels': {'catalog': 'Xizmatlar va narxlar',
            'cta': 'Qabulga yozilish',
            'item': 'Yozilish',
            'contact': 'Qabulga yozilish',
            'contact_text': 'Hayvon turi, alomatlar va qulay vaqtni yozing. Shoshilinch holatda formani kutmay qo‘ng‘iroq qiling.',
            'catalog_text': 'Narxlar taxminiy. Aniq narx ko‘rikdan keyin.',
            'details': 'Bemor haqida',
            'submit': 'Yozilish',
            'faq': 'Ko‘p so‘raladigan savollar',
            'visit': 'Hayvoningizni xavfsiz olib keling',
            'visit_text': 'Mushukni yopiq tashuvchida, itni bog‘ichda. Emlash pasportini unutmang.',
            'search': 'Emlash, UZI, ko‘rik...',
            'note': ''},
 'items': [('Ko‘rik', 'Shifokor ko‘rigi va maslahat.', '120 000 so‘m', 'Qabul', '30 daqiqa'),
           ('Emlash', 'Kompleks vaksina, pasportga yozish.', '180 000 so‘m', 'Profilaktika', '20 daqiqa'),
           ('Chip qo‘yish', 'Ro‘yxatga olish bilan.', '150 000 so‘m', 'Profilaktika', '10 daqiqa'),
           ('Qon tahlili', 'Umumiy va biokimyo.', '220 000 so‘m', 'Diagnostika', 'natija 1 kunda'),
           ('UZI', 'Qorin bo‘shlig‘i.', '250 000 so‘m', 'Diagnostika', '30 daqiqa'),
           ('Sterilizatsiya', 'Mushuk uchun, narkoz bilan.', '600 000 so‘mdan', 'Jarrohlik', '1 kun')],
 'faq': [('Uyga chiqasizmi?', 'Ha, emlash va oddiy ko‘rik uchun. Jiddiy holatda klinikaga olib kelgan ma’qul.'),
         ('Navbat bormi?', 'Yozilganlar vaqtida qabul qilinadi. Shoshilinch bemorlar navbatsiz.'),
         ('Operatsiyadan keyin qarab turasizmi?', 'Ha, statsionarda kuzatuv va kunlik muolajalar bor.')]}
