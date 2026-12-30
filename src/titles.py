"""Simple cleaning of the free-text job titles, so the same job is counted under one name."""
import re

# text that does not describe the job: gender, city, shift, conditions
_BRACKETS = re.compile(r"[\(\[«][^\)\]»]*[\)\]»]")
_EXTRA = re.compile(
    r"\b(استخدام|دعوت به همکاری|فوری|آقا|اقا|خانم|خانوم|آقایان|بانوان|تهران|کرج|اصفهان|مشهد|شیراز|تبریز|قم|رشت|اهواز|"
    r"قزوین|یزد|کرمان|البرز|تمام وقت|پاره وقت|نیمه وقت|دورکاری|دورکار|حضوری|غرب|شرق|شمال|جنوب)\b")
_SYMBOLS = re.compile(r"[-–_/،,|:؛.*!+]+")

# spelling variants of very common titles
_SAME = {
    "کارشناس فروش تلفنی": "کارشناس فروش تلفنی", "فروشنده تلفنی": "کارشناس فروش تلفنی",
    "منشی و مسئول دفتر": "منشی / مسئول دفتر", "مسئول دفتر و منشی": "منشی / مسئول دفتر",
    "منشی": "منشی / مسئول دفتر", "مسئول دفتر": "منشی / مسئول دفتر", "مسیول دفتر": "منشی / مسئول دفتر",
    "front end developer": "برنامه نویس Front-End", "frontend developer": "برنامه نویس Front-End",
    "برنامه نویس front end": "برنامه نویس Front-End", "برنامه نویس فرانت اند": "برنامه نویس Front-End",
    "back end developer": "برنامه نویس Back-End", "backend developer": "برنامه نویس Back-End",
    "برنامه نویس back end": "برنامه نویس Back-End", "برنامه نویس بک اند": "برنامه نویس Back-End",
    "digital marketing specialist": "کارشناس دیجیتال مارکتینگ", "seo specialist": "کارشناس سئو",
    "کارشناس seo": "کارشناس سئو", "گرافیست": "طراح گرافیک", "حسابدار عمومی": "حسابدار",
    "نیروی خدماتی": "نیروی خدمات", "کارگر خدماتی": "نیروی خدمات", "کارگر ساده تولید": "کارگر تولید",
    "بازاریاب و ویزیتور": "بازاریاب / ویزیتور", "بازاریاب": "بازاریاب / ویزیتور", "ویزیتور": "بازاریاب / ویزیتور",
    "ویزیتور حضوری": "بازاریاب / ویزیتور", "کارشناس فروش و بازاریابی": "کارشناس فروش",
    "کارشناس بازاریابی و فروش": "کارشناس فروش",
}


def clean_title(title):
    """One title -> the job name without gender, city, brackets and symbols."""
    if not isinstance(title, str):
        return None
    text = _BRACKETS.sub(" ", title)
    text = _SYMBOLS.sub(" ", text)
    text = _EXTRA.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+(و|در|جهت|برای)$", "", text)
    return _SAME.get(text.lower(), text) or None
