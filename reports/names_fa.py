"""Short Persian names used in the report."""

JOB = {
    "Finance and accounting": "مالی و حسابداری", "Sales and marketing (professional)": "فروش و بازاریابی تخصصی",
    "Sellers, visitors and cashiers": "فروشنده، ویزیتور و صندوقدار", "Office and admin": "امور دفتری و اداری",
    "Industrial eng. and operations": "مهندسی صنایع و تولید", "Software development": "توسعهٔ نرم‌افزار",
    "Labour and service staff": "کارگر ساده و خدمات", "Network, DevOps and IT support": "شبکه و پشتیبانی فناوری اطلاعات",
    "Digital marketing and SEO": "دیجیتال مارکتینگ و سئو", "Technicians and skilled workers": "تکنسین و کارگر ماهر",
    "Human resources": "منابع انسانی", "Trade and commerce": "بازرگانی و تجارت", "Customer support": "پشتیبانی مشتریان",
    "Mechanical engineering": "مهندسی مکانیک", "Electrical engineering": "مهندسی برق", "Logistics and warehouse": "انبار و لجستیک",
    "Graphic and motion design": "طراحی گرافیک و موشن", "Business analysis and strategy": "تحلیل کسب‌وکار و استراتژی",
    "Civil engineering": "مهندسی عمران", "Insurance management": "مدیریت بیمه", "Translation and content": "ترجمه و تولید محتوا",
    "Drivers and couriers": "راننده و پیک", "Purchasing": "خرید و تدارکات", "Teaching": "آموزش و تدریس",
    "Medical representative": "نمایندهٔ علمی (مدرپ)", "HSE": "ایمنی، بهداشت و محیط زیست", "Pharmacy and chemistry": "داروسازی و شیمی",
    "Security guard": "نگهبان", "Executive / internal manager": "مدیر اجرایی و داخلی", "Architecture and urban planning": "معماری و شهرسازی",
    "Legal": "حقوقی", "UI/UX design": "طراحی رابط و تجربهٔ کاربری", "Collection and errands": "تحصیل‌دار و کارپرداز",
    "Industrial design and drafting": "طراحی و نقشه‌کشی صنعتی", "Chemical and petroleum eng.": "مهندسی شیمی و نفت",
    "Product management": "مدیر محصول", "Nurses and medical assistants": "پرستار و کادر درمان",
    "Store / restaurant manager": "مدیر فروشگاه و رستوران", "Food engineering": "مهندسی صنایع غذایی", "Public relations": "روابط عمومی",
    "Data science and AI": "علم داده و هوش مصنوعی", "Software testing": "تست نرم‌افزار", "Research": "پژوهش",
    "Baristas and waiters": "باریستا و گارسون", "Biology and lab sciences": "زیست‌شناسی و آزمایشگاه", "Mining and geology": "معدن و زمین‌شناسی",
    "Cook": "آشپز", "Film and video": "فیلم و سینما", "Materials engineering": "مهندسی مواد", "Photography": "عکاسی",
    "Traders and market analysts": "معامله‌گر و تحلیلگر بازار", "CEO / factory manager": "مدیرعامل و مدیر کارخانه",
    "Polymer engineering": "مهندسی پلیمر", "Agricultural engineering": "مهندسی کشاورزی",
    "Psychology and social sciences": "روان‌شناسی و علوم اجتماعی", "Doctors, dentists and vets": "پزشک، دندان‌پزشک و دامپزشک",
    "Medical engineering": "مهندسی پزشکی", "Other (rare categories)": "سایر",
}

# only the industries that appear in the disclosure chart
INDUSTRY = {
    "Banking": "بانکداری", "Telecom": "مخابرات", "Pharmaceutical": "داروسازی", "IT / Software / Hardware": "فناوری اطلاعات و نرم‌افزار",
    "Oil & Gas / Petrochemical": "نفت، گاز و پتروشیمی", "Airline / Aviation": "هواپیمایی", "Healthcare / Medical Services": "خدمات درمانی",
    "Property & Real Estate": "املاک", "Design / Arts": "طراحی و هنر", "Sports / Entertainment": "ورزش و سرگرمی",
    "Fashion / Luxury Goods": "مد و پوشاک", "Catering / Restaurant / Food and Beverage": "رستوران و پذیرایی",
}

PROVINCE = {"Tehran": "تهران", "Isfahan": "اصفهان", "Alborz": "البرز", "Khorasan Razavi": "خراسان رضوی", "Mazandaran": "مازندران", "Fars": "فارس",
            "Ghazvin": "قزوین", "Azarbayjan Sharghi": "آذربایجان شرقی", "Gilan": "گیلان", "Khoozestan": "خوزستان", "Markazi": "مرکزی", "Ghom": "قم"}

MONTHS = {"Farvardin": "فروردین", "Ordibehesht": "اردیبهشت", "Khordad": "خرداد", "Tir": "تیر", "Mordad": "مرداد", "Shahrivar": "شهریور",
          "Mehr": "مهر", "Aban": "آبان", "Azar": "آذر", "Dey": "دی", "Bahman": "بهمن", "Esfand": "اسفند"}

FACTOR = {"Job category": "دستهٔ شغلی", "Experience": "سابقهٔ کار", "Industry": "صنعت", "Benefits": "مزایا", "Province": "استان",
          "Skills and English": "مهارت‌ها و زبان انگلیسی", "Company": "اندازه و عمر شرکت", "Age": "سن درخواستی", "Education": "مدرک تحصیلی",
          "Work type and hours": "نوع همکاری و ساعت کار"}

SKILL = {"linux": "سیستم‌عامل <bdi>Linux</bdi>", "git": "ابزار <bdi>Git</bdi>", "server_virtualization_esx_vmware_and": "مجازی‌سازی <bdi>VMware</bdi>",
         "altium_designer": "نرم‌افزار <bdi>Altium</bdi>", "google_tag_manager": "ابزار <bdi>Google Tag Manager</bdi>", "python": "زبان <bdi>Python</bdi>",
         "primavera": "نرم‌افزار <bdi>Primavera</bdi>", "autocad_civil_3d": "نرم‌افزار <bdi>Civil 3D</bdi>", "solidworks": "نرم‌افزار <bdi>SolidWorks</bdi>",
         "google_analytics": "ابزار <bdi>Google Analytics</bdi>", "catia": "نرم‌افزار <bdi>CATIA</bdi>", "hamkaran_system": "نرم‌افزار همکاران سیستم",
         "microsoft_project": "نرم‌افزار <bdi>Microsoft Project</bdi>", "rahkaran": "نرم‌افزار راهکاران", "microsoft_outlook": "نرم‌افزار <bdi>Outlook</bdi>",
         "adobe_photoshop": "نرم‌افزار <bdi>Photoshop</bdi>", "microsoft_excel": "نرم‌افزار <bdi>Excel</bdi>", "networkplus": "دورهٔ <bdi>Network+</bdi>",
         "holoo": "نرم‌افزار هلو", "microsoft_word": "نرم‌افزار <bdi>Word</bdi>"}

AGE = {"up to 22": "تا ۲۲", "23-25": "۲۳ تا ۲۵", "26-27": "۲۶ و ۲۷", "28-30": "۲۸ تا ۳۰", "31-32": "۳۱ و ۳۲", "33-35": "۳۳ تا ۳۵",
       "36-37": "۳۶ و ۳۷", "38-40": "۳۸ تا ۴۰", "41-45": "۴۱ تا ۴۵"}

CLUSTER = {"Sales and office work": "فروش و کارهای دفتری", "Accounting": "حسابداری", "Specialist office jobs": "کارشناسی اداری",
           "Planning and project control": "برنامه‌ریزی و کنترل پروژه", "Digital marketing and websites": "دیجیتال مارکتینگ و وب‌سایت",
           "Design and social media": "طراحی و شبکه‌های اجتماعی", "Programming": "برنامه‌نویسی", "Civil engineering and construction": "عمران و ساختمان",
           "Mechanical design": "طراحی مکانیک", "Network and IT support": "شبکه و پشتیبانی", "Data and software support": "داده و پشتیبانی نرم‌افزار",
           "Electronics": "الکترونیک"}
