"""Global language library.

* A registry of 100+ languages with automatic RTL/LTR direction.
* Bundled translations live in translations/*.json (English is the master file).
* Any other language is generated once through the Claude API (needs ANTHROPIC_API_KEY),
  cached in translations/<code>.json and reused afterwards.
* Missing keys and unavailable languages always fall back to English.

Pre-generate languages from the terminal:
    python backend/languages.py --generate all
    python backend/languages.py --generate hi,fr,de
"""
import json
import os
import re
import sys
import threading

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (code, English name, native name)
LANGUAGES = [
    ("en", "English", "English"), ("ar", "Arabic", "العربية"), ("ur", "Urdu", "اردو"),
    ("fa", "Persian", "فارسی"), ("he", "Hebrew", "עברית"), ("ps", "Pashto", "پښتو"),
    ("sd", "Sindhi", "سنڌي"), ("ug", "Uyghur", "ئۇيغۇرچە"), ("yi", "Yiddish", "ייִדיש"),
    ("dv", "Dhivehi", "ދިވެހި"), ("ckb", "Kurdish (Sorani)", "کوردیی ناوەندی"),
    ("hi", "Hindi", "हिन्दी"), ("bn", "Bengali", "বাংলা"), ("pa", "Punjabi", "ਪੰਜਾਬੀ"),
    ("gu", "Gujarati", "ગુજરાતી"), ("mr", "Marathi", "मराठी"), ("ta", "Tamil", "தமிழ்"),
    ("te", "Telugu", "తెలుగు"), ("kn", "Kannada", "ಕನ್ನಡ"), ("ml", "Malayalam", "മലയാളം"),
    ("or", "Odia", "ଓଡ଼ିଆ"), ("as", "Assamese", "অসমীয়া"), ("ne", "Nepali", "नेपाली"),
    ("si", "Sinhala", "සිංහල"), ("my", "Burmese", "မြန်မာ"), ("km", "Khmer", "ខ្មែរ"),
    ("lo", "Lao", "ລາວ"), ("th", "Thai", "ไทย"), ("vi", "Vietnamese", "Tiếng Việt"),
    ("id", "Indonesian", "Bahasa Indonesia"), ("ms", "Malay", "Bahasa Melayu"),
    ("fil", "Filipino", "Filipino"), ("jv", "Javanese", "Basa Jawa"), ("su", "Sundanese", "Basa Sunda"),
    ("zh", "Chinese (Simplified)", "简体中文"), ("zh-TW", "Chinese (Traditional)", "繁體中文"),
    ("ja", "Japanese", "日本語"), ("ko", "Korean", "한국어"), ("mn", "Mongolian", "Монгол"),
    ("kk", "Kazakh", "Қазақ"), ("uz", "Uzbek", "Oʻzbek"), ("ky", "Kyrgyz", "Кыргыз"),
    ("tg", "Tajik", "Тоҷикӣ"), ("tk", "Turkmen", "Türkmen"), ("tt", "Tatar", "Татар"),
    ("az", "Azerbaijani", "Azərbaycan"), ("hy", "Armenian", "Հայերեն"), ("ka", "Georgian", "ქართული"),
    ("tr", "Turkish", "Türkçe"), ("ru", "Russian", "Русский"), ("uk", "Ukrainian", "Українська"),
    ("be", "Belarusian", "Беларуская"), ("pl", "Polish", "Polski"), ("cs", "Czech", "Čeština"),
    ("sk", "Slovak", "Slovenčina"), ("sl", "Slovenian", "Slovenščina"), ("hr", "Croatian", "Hrvatski"),
    ("sr", "Serbian", "Српски"), ("bs", "Bosnian", "Bosanski"), ("mk", "Macedonian", "Македонски"),
    ("bg", "Bulgarian", "Български"), ("ro", "Romanian", "Română"), ("hu", "Hungarian", "Magyar"),
    ("el", "Greek", "Ελληνικά"), ("sq", "Albanian", "Shqip"), ("lt", "Lithuanian", "Lietuvių"),
    ("lv", "Latvian", "Latviešu"), ("et", "Estonian", "Eesti"), ("fi", "Finnish", "Suomi"),
    ("sv", "Swedish", "Svenska"), ("no", "Norwegian", "Norsk"), ("da", "Danish", "Dansk"),
    ("is", "Icelandic", "Íslenska"), ("de", "German", "Deutsch"), ("nl", "Dutch", "Nederlands"),
    ("fr", "French", "Français"), ("es", "Spanish", "Español"), ("pt", "Portuguese", "Português"),
    ("it", "Italian", "Italiano"), ("ca", "Catalan", "Català"), ("gl", "Galician", "Galego"),
    ("eu", "Basque", "Euskara"), ("ga", "Irish", "Gaeilge"), ("cy", "Welsh", "Cymraeg"),
    ("gd", "Scottish Gaelic", "Gàidhlig"), ("mt", "Maltese", "Malti"), ("lb", "Luxembourgish", "Lëtzebuergesch"),
    ("fy", "Frisian", "Frysk"), ("co", "Corsican", "Corsu"), ("ku", "Kurdish (Kurmanji)", "Kurdî"),
    ("sw", "Swahili", "Kiswahili"), ("am", "Amharic", "አማርኛ"), ("so", "Somali", "Soomaali"),
    ("ha", "Hausa", "Hausa"), ("yo", "Yoruba", "Yorùbá"), ("ig", "Igbo", "Igbo"),
    ("zu", "Zulu", "isiZulu"), ("xh", "Xhosa", "isiXhosa"), ("af", "Afrikaans", "Afrikaans"),
    ("st", "Sesotho", "Sesotho"), ("sn", "Shona", "chiShona"), ("rw", "Kinyarwanda", "Kinyarwanda"),
    ("mg", "Malagasy", "Malagasy"), ("ny", "Chichewa", "Chichewa"), ("ti", "Tigrinya", "ትግርኛ"),
    ("om", "Oromo", "Oromoo"), ("wo", "Wolof", "Wolof"), ("ln", "Lingala", "Lingála"),
    ("ht", "Haitian Creole", "Kreyòl ayisyen"), ("eo", "Esperanto", "Esperanto"), ("la", "Latin", "Latina"),
    ("ceb", "Cebuano", "Cebuano"), ("haw", "Hawaiian", "ʻŌlelo Hawaiʻi"), ("mi", "Maori", "Te Reo Māori"),
    ("sm", "Samoan", "Gagana Samoa"), ("hmn", "Hmong", "Hmoob"),
]
BY_CODE = {code: (code, name, native) for code, name, native in LANGUAGES}
RTL = {"ar", "ur", "fa", "he", "ps", "sd", "ug", "yi", "dv", "ckb"}
ARABIC_SCRIPT = {"ar", "ur", "fa", "ps", "sd", "ug", "ckb"}
LEGACY_FILES = {"en": "english", "ar": "arabic", "ur": "urdu"}
ALIASES = {"nb": "no", "nn": "no", "iw": "he", "tl": "fil", "zh-CN": "zh", "zh-HK": "zh-TW", "zh-Hant": "zh-TW"}

_locks = {}
_english = None


def _path(code):
    return os.path.join(BASE_DIR, "translations", LEGACY_FILES.get(code, code) + ".json")


def normalize(code):
    """Map any browser/user language tag to a supported code (default: English)."""
    code = ALIASES.get((code or "en").strip(), (code or "en").strip())
    if code in BY_CODE:
        return code
    base = code.split("-")[0].lower()
    return ALIASES.get(base, base) if ALIASES.get(base, base) in BY_CODE else "en"


def _read(code):
    with open(_path(code), encoding="utf-8") as f:
        return json.load(f)


def english():
    global _english
    if _english is None:
        _english = _read("en")
    return _english


def is_available(code):
    return os.path.exists(_path(code))


def _placeholders(text):
    return set(re.findall(r"\{(\w+)\}", text))


def _valid(candidate, base):
    return (isinstance(candidate, dict) and set(candidate) == set(base)
            and all(isinstance(v, str) and _placeholders(v) == _placeholders(base[k])
                    for k, v in candidate.items()))


def generate(code):
    """Translate the English file into `code` with Claude and cache it. Returns a dict or None."""
    if code == "en" or code not in BY_CODE or not os.getenv("ANTHROPIC_API_KEY"):
        return None
    lock = _locks.setdefault(code, threading.Lock())
    with lock:
        if is_available(code):  # another request finished it while we waited
            return _read(code)
        try:
            from anthropic import Anthropic
            base = english()
            resp = Anthropic().messages.create(
                model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"), max_tokens=8000,
                system=(f"You are a professional UI translator. Translate the JSON values from English into "
                        f"{BY_CODE[code][1]}. Keep every key and every {{placeholder}} exactly unchanged. "
                        "Use natural, concise retail-store wording. Return ONLY valid JSON."),
                messages=[{"role": "user", "content": json.dumps(base, ensure_ascii=False)}])
            text = re.sub(r"^```(?:json)?|```$", "", resp.content[0].text.strip(), flags=re.M).strip()
            data = json.loads(text)
            if not _valid(data, base):
                return None
            tmp = _path(code) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, _path(code))
            return data
        except Exception as e:  # network/API/JSON problems: caller falls back to English
            print(f"[languages] could not generate '{code}': {e}", file=sys.stderr)
            return None


def get_translations(code):
    """Return (strings, status, resolved_code). status: bundled | generated | fallback."""
    code = normalize(code)
    base = english()
    if code == "en":
        return dict(base), "bundled", "en"
    if is_available(code):
        data, status = _read(code), "bundled"
    else:
        data = generate(code)
        status = "generated"
    if not data:
        return dict(base), "fallback", code
    return {**base, **{k: v for k, v in data.items() if isinstance(v, str)}}, status, code


def list_languages():
    rows = [{"code": c, "name": n, "native": nat, "rtl": c in RTL, "ready": is_available(c)}
            for c, n, nat in LANGUAGES]
    return [rows[0]] + sorted(rows[1:], key=lambda r: r["name"])


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
    if len(sys.argv) >= 3 and sys.argv[1] == "--generate":
        wanted = [c for c, _, _ in LANGUAGES] if sys.argv[2] == "all" else sys.argv[2].split(",")
        for c in wanted:
            c = normalize(c)
            if c == "en" or is_available(c):
                print(f"{c}: ready")
            else:
                print(f"{c}: {'generated' if generate(c) else 'FAILED (check ANTHROPIC_API_KEY / internet)'}")
    else:
        print(f"{len(LANGUAGES)} languages registered, "
              f"{sum(is_available(c) for c, _, _ in LANGUAGES)} translation files available.")
