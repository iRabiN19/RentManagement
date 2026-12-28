"""Labels for the mobile welcome and diagnostics screens."""

EN = {
    "app.name": "Rent",
    "welcome.title": "Rent",
    "welcome.status": "Not connected to the PC yet",
    "welcome.note": "Mobile pairing is added in Phase 8.",
    "welcome.toggle": "Language",
    "welcome.checks": "Run device checks",
    "diag.title": "Device checks",
    "diag.back": "Back",
    "diag.run": "Run checks",
    "diag.scanner": "Test QR scan",
    "diag.scanner_unavailable": "Scanner not available in this build - manual code entry will be used (D-14)",
    "diag.font_instruction": "Look at the screen: the Nepali sentence and the twelve month names below must render without boxes.",
    "check.app": "App info",
    "check.sqlite": "SQLite",
    "check.secure": "Token storage (fallback)",
    "check.font": "Nepali font",
    "check.rentcore": "Shared code (rentcore)",
    "check.scanner": "QR scanner",
    "status.ok": "OK",
    "status.failed": "FAILED",
    "status.info": "INFO",
}

NE = {
    "app.name": "भाडा",
    "welcome.title": "भाडा",
    "welcome.status": "अहिलेसम्म कम्प्युटरसँग जोडिएको छैन",
    "welcome.note": "मोबाइल जोड्ने काम चरण ८ मा थपिन्छ।",
    "welcome.toggle": "भाषा",
    "welcome.checks": "यन्त्र जाँच गर्नुहोस्",
    "diag.title": "यन्त्र जाँच",
    "diag.back": "पछाडि",
    "diag.run": "जाँच गर्नुहोस्",
    "diag.scanner": "QR स्क्यान परीक्षण",
    "diag.scanner_unavailable": "यो बिल्डमा स्क्यानर उपलब्ध छैन - टाइप गरेर कोड लेख्नुहोस् (D-14)",
    "diag.font_instruction": "पर्दामा हेर्नुहोस्: तलको नेपाली वाक्य र बाह्र महिनाका नाम बक्स बिना देखिनुपर्छ।",
    "check.app": "एप जानकारी",
    "check.sqlite": "SQLite",
    "check.secure": "टोकन भण्डारण (वैकल्पिक)",
    "check.font": "नेपाली फन्ट",
    "check.rentcore": "साझा कोड (rentcore)",
    "check.scanner": "QR स्क्यानर",
    "status.ok": "ठीक",
    "status.failed": "असफल",
    "status.info": "जानकारी",
}

MONTHS_NE = [
    "बैशाख", "जेठ", "असार", "श्रावण", "भाद्र", "असोज",
    "कार्तिक", "मंसिर", "पुष", "माघ", "फाल्गुन", "चैत्र",
]

FONT_SAMPLE = "मासिक भाडा तिर्नुपर्ने मिति: मंसिर 5 गते"


def label(lang: str, key: str, **params: object) -> str:
    table = NE if lang == "ne" else EN
    text = table.get(key, key)
    if not params:
        return text
    try:
        return text.format(**params)
    except (KeyError, IndexError):
        return text