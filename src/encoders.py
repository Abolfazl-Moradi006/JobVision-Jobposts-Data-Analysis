import numpy as np


DEGREE_ORDER = {
    "کاردانی": 1,         # associate
    "کارشناسی": 2,        # bachelor
    "کارشناسی ارشد": 3,   # master
    "دکترا": 4,           # doctorate
}

def encode_degrees(degrees):
    """From a list of degree strings, return (min_level, max_level). NaN if none."""
    codes = [DEGREE_ORDER[d] for d in degrees if d in DEGREE_ORDER]
    if not codes:
        return float("nan"), float("nan")
    return min(codes), max(codes)



FIELD_GROUP_MAP = {
    # Management / Business
    "مدیریت - بازرگانی - کسب و کار": "Management & Business",
    "مدیریت توریسم و هتلداری": "Management & Business",
    # Finance / Economics
    "مالی و حسابداری": "Finance & Economics",
    "اقتصاد": "Finance & Economics",
    # IT
    "کامپیوتر - فناوری اطلاعات": "IT & Computer",
    # Engineering
    "مهندسی صنایع": "Engineering",
    "مهندسی مکانیک": "Engineering",
    "مهندسی برق": "Engineering",
    "مهندسی عمران - مهندسی راه آهن": "Engineering",
    "مهندسی شیمی - پلیمر": "Engineering",
    "مهندسی مواد و متالورژی": "Engineering",
    "مهندسی نفت - مهندسی انرژی": "Engineering",
    "مهندسی معدن - زمین شناسی": "Engineering",
    "مهندسی نساجی": "Engineering",
    "مهندسی هوافضا": "Engineering",
    "مهندسی تاسیسات دریایی": "Engineering",
    "مهندسی پزشکی": "Engineering",
    "ایمنی- محیط زیست": "Engineering",
    # Technical / Technician
    "کاردانی فنی - تکنسین": "Technical & Technician",
    # Science
    "شیمی": "Science",
    "ریاضی و آمار": "Science",
    "فیزیک": "Science",
    "زیست شناسی - علوم زیستی - علوم آزمایشگاهی": "Science",
    "بیوتکنولوژی": "Science",
    # Health
    "پزشکی - دامپزشکی - پرستاری - تغذیه": "Health & Medical",
    "داروسازی": "Health & Medical",
    "تربیت بدنی": "Health & Medical",
    # Social Sciences / Humanities / Law
    "علوم اجتماعی و جامعه شناسی - روانشناسی- آموزش- علوم تربیتی": "Social Sciences & Humanities",
    "علوم سیاسی": "Social Sciences & Humanities",
    "حقوق": "Social Sciences & Humanities",
    "زبان و ادبیات": "Social Sciences & Humanities",
    "فلسفه - الهیات و معارف": "Social Sciences & Humanities",
    "تاریخ - جغرافیا - باستان شناسی": "Social Sciences & Humanities",
    # Arts / Media / Architecture
    "هنر": "Arts, Media & Architecture",
    "معماری و شهرسازی": "Arts, Media & Architecture",
    "ارتباطات - رسانه - روابط عمومی - کتابداری": "Arts, Media & Architecture",
    # Agriculture / Food
    "صنایع غذایی - کشاورزی": "Agriculture & Food",
}


def field_group_first(fields):
    """Group of the first listed field. NaN if none or unmapped."""
    if not fields:
        return float("nan")
    return FIELD_GROUP_MAP.get(fields[0], float("nan"))

def n_distinct_groups(fields):
    groups = {FIELD_GROUP_MAP[f] for f in fields if f in FIELD_GROUP_MAP}
    return len(groups) if groups else float("nan")

def fields_as_text(fields):
    """All unique FieldType values joined with ' | ' (NaN if none)."""
    if not fields:
        return float("nan")
    unique = list(dict.fromkeys(fields))   # remove duplicates, keep order
    return " | ".join(unique)


SKILL_NAME_FIX = {
    "سپیدار": "Sepidar",
    "راهکاران": "Rahkaran",
    "همکاران سیستم": "Hamkaran System",
    "هلو": "Holoo",
    "تدبیر": "Tadbir",
    "پیام گستر": "Payam Gostar",
    "دیدار": "Didar",
    "پیوست": "Peyvast",
    "رایورز": "Rayvarz",
    "ورا نگر": "Vera Negar",
    "شایگان": "Shayegan",
    "تدکار": "Tadkar",
    "سرو": "Sarv",
    "فن‌آوران (صدور بیمه‌نامه)": "Fanavaran (Insurance Issuance)",
    "شماران سیستم": "Shomaran System",
    "ایده آل": "Ideal",
    "ویژن": "Vision",
    "سپیدز": "Sepidz",
    "سازه 90": "Sazeh 90",
    "رایان هم افزا": "Rayan Hamafza",
    "رافع": "Rafe",
    "سیاق": "Siyagh",
    "روش": "Rowsh",
    "قیاس": "Qiyas",
    "میزان": "Mizan",
}

def clean_skill_names(names):
    out = [SKILL_NAME_FIX.get(n, n) for n in names]
    return list(dict.fromkeys(out))   # keep order, drop duplicates


SKILL_LEVEL_MAP = {
    "مقدماتی": 1, 
    "متوسط": 2, 
    "پیشرفته": 3
    }

def avg_level(levels):
    codes = [SKILL_LEVEL_MAP[l] for l in levels if l in SKILL_LEVEL_MAP]
    return float(np.mean(codes)) if codes else np.nan   # basic, intermediate, advanced


def english_pct(names, pcts):
    vals = [p for n, p in zip(names, pcts) if n == "English" and p is not None]
    return max(vals) if vals else np.nan

def langs_as_text(names):
    if not names:
        return np.nan
    return " | ".join(dict.fromkeys(names))     # unique, keep order



SIZE_ORDER = {
    "Less than 10 employees": 1,
    "11 - 50 employees": 2,
    "51 - 200 employees": 3,
    "201 - 500 employees": 4,
    "501 - 1000 employees": 5,
    "1001 - 5000 employees": 6,
    "More than 5001 employees": 7,
}


AGE_ORDER = {
    "0 - 4 years": 1,
    "5 - 9 years": 2,
    "10 - 14 years": 3,
    "15 - 19 years": 4,
    "more than 20 years": 5,
}


GENDER_EN = {
    "تفاوتی ندارد": "no_preference",
    "فقط آقا": "male_only",
    "فقط خانم": "female_only",
    "ترجیحاً آقا": "male_preferred",
    "ترجیحاً خانم": "female_preferred",
}

GENDER_3_GROUP = {
    "no_preference": "any",
    "male_only": "male",
    "male_preferred": "male",
    "female_only": "female",
    "female_preferred": "female",
}