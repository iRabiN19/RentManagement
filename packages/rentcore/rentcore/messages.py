"""API error messages in English and Nepali."""

MESSAGES = {
    'ADVANCE_MONTH_NOT_FUTURE': {
        "en": 'Advance month must be a future month',
        "ne": 'अग्रिम महिना भविष्यको महिना हुनुपर्छ',
    },
    'ADVANCE_MONTH_TOO_FAR': {
        "en": 'Advance month is too far ahead',
        "ne": 'अग्रिम महिना धेरै टाढा छ',
    },
    'AGREEMENT_NOT_ACTIVE': {
        "en": 'This agreement is not active',
        "ne": 'यो सम्झौता सक्रिय छैन',
    },
    'AGREEMENT_NOT_FOUND': {
        "en": 'Agreement not found',
        "ne": 'सम्झौता फेला परेन',
    },
    'ALLOCATION_DUE_NOT_IN_AGREEMENT': {
        "en": 'A selected due does not belong to this agreement',
        "ne": 'चयन गरिएको कारण यस सम्झौतासँग सम्बन्धित छैन',
    },
    'ALLOCATION_EXCEEDS_BALANCE': {
        "en": 'Payment is more than the balance for {month} ({balance})',
        "ne": 'भुक्तानी {month} ({balance}) को लागि ब्यालेन्स भन्दा बढी छ',
    },
    'ALLOCATION_NOT_POSITIVE': {
        "en": 'Payment amount must be positive',
        "ne": 'भुक्तानी रकम सकारात्मक हुनुपर्छ',
    },
    'BAD_RESPONSE': {
        "en": 'The server sent an unexpected response',
        "ne": 'सर्भरले अप्रत्याशित प्रतिक्रिया पठायो',
    },
    'BS_DATE_OUT_OF_RANGE': {
        "en": 'BS date is outside the supported range',
        "ne": 'BS मिति समर्थित दायरा भन्दा बाहिर छ',
    },
    'CANNOT_DISABLE_SELF': {
        "en": 'You cannot disable your own account',
        "ne": 'तपाईं आफ्नो खाता असक्षम गर्न सक्नुहुन्न',
    },
    'CORRECTION_BREAKS_CHAIN': {
        "en": 'This correction breaks the reading chain in {month}',
        "ne": 'यो सुधारले {month} मा पढ्ने चेन तोड्छ।',
    },
    'DEVICE_NOT_FOUND': {
        "en": 'Device not found',
        "ne": 'यन्त्र फेला परेन',
    },
    'DEVICE_REVOKED': {
        "en": 'This device is no longer paired',
        "ne": 'यो यन्त्र अब जोडिएको छैन',
    },
    'DEVICE_TOKEN_REQUIRED': {
        "en": 'This device is not paired with the server',
        "ne": 'यो यन्त्र सर्भरसँग जोडिएको छैन',
    },
    'DISCOUNT_ALREADY_VOIDED': {
        "en": 'Discount is already void',
        "ne": 'छुट पहिले नै शून्य छ',
    },
    'DISCOUNT_EXCEEDS_BALANCE': {
        "en": 'Discount cannot exceed the remaining balance ({balance})',
        "ne": 'छुट बाँकी शेष रकम ({balance}) भन्दा बढी हुन सक्दैन',
    },
    'DISCOUNT_NOT_FOUND': {
        "en": 'Discount not found',
        "ne": 'छुट भेटिएन',
    },
    'DUE_NOT_FOUND': {
        "en": 'Due not found',
        "ne": 'बक्यौता भेटिएन',
    },
    'DUPLICATE_ALLOCATION': {
        "en": 'A month is listed more than once',
        "ne": 'एक महिना एक पटक भन्दा बढी सूचीबद्ध छ',
    },
    'ELECTRICITY_HAS_READINGS': {
        "en": 'Electricity readings exist; starting settings cannot change',
        "ne": 'बिजुली पढाइहरू अवस्थित छन्; सुरु सेटिङहरू परिवर्तन गर्न सकिँदैन',
    },
    'ELECTRICITY_NOT_ENABLED': {
        "en": 'Electricity is not enabled for this agreement',
        "ne": 'यो सम्झौताको लागि विद्युत सक्षम छैन',
    },
    'ELECTRICITY_READING_REQUIRED': {
        "en": 'Enter the starting meter reading',
        "ne": 'सुरु मिटर रिडिङ प्रविष्ट गर्नुहोस्',
    },
    'ELECTRICITY_START_READING_MISSING': {
        "en": 'Starting electricity reading is missing',
        "ne": 'सुरु गर्ने बिजुली रिडिङ छुटेको छ',
    },
    'END_BEFORE_START': {
        "en": 'End date cannot be before the start date',
        "ne": 'अन्त्य मिति सुरु मिति भन्दा अघि हुन सक्दैन',
    },
    'END_IN_FUTURE': {
        "en": 'End date cannot be in the future',
        "ne": 'अन्तिम मिति भविष्यमा हुन सक्दैन',
    },
    'HTTP_ERROR': {
        "en": 'The server refused the request',
        "ne": 'सर्भरले अनुरोध अस्वीकार गर्यो',
    },
    'INTERNAL_ERROR': {
        "en": 'The server had an error. Try again.',
        "ne": 'सर्भरमा त्रुटि भयो। पुन: प्रयास गर्नुहोस्।',
    },
    'INVALID_CREDENTIALS': {
        "en": 'Wrong username or password',
        "ne": 'गलत प्रयोगकर्ता नाम वा पासवर्ड',
    },
    'INVALID_OPENING_BALANCE': {
        "en": 'Enter an opening direction and an amount greater than 0',
        "ne": 'खोल्ने दिशा र ० भन्दा ठूलो रकम प्रविष्ट गर्नुहोस्',
    },
    'INVALID_SETTING_VALUE': {
        "en": 'Invalid value for {key}: {reason}',
        "ne": '{key} को लागि अमान्य मान: {reason}',
    },
    'LAN_DISABLED': {
        "en": 'LAN access is disabled',
        "ne": 'ल्यान पहुँच निष्क्रिय छ',
    },
    'LAN_NOT_BOUND': {
        "en": 'LAN is not bound',
        "ne": 'ल्यान बाँधिएको छैन',
    },
    'LEGACY_ROW_NOT_FOUND': {
        "en": 'Legacy ledger row not found',
        "ne": 'लिगेसी लेजर पङ्क्ति फेला परेन',
    },
    'NEW_READING_LOWER': {
        "en": 'New reading cannot be lower than the previous reading ({previous})',
        "ne": 'नयाँ पठन अघिल्लो पठन ({previous}) भन्दा कम हुन सक्दैन',
    },
    'NOT_AUTHENTICATED': {
        "en": 'You are not logged in. Log in again.',
        "ne": 'तपाईं लग इन हुनुहुन्न। फेरि लग इन गर्नुहोस्।',
    },
    'NO_LAN_ADDRESS': {
        "en": 'This PC is not on a Wi-Fi or LAN network. Connect it to the same Wi-Fi as the phone, then try again.',
        "ne": 'यो PC Wi-Fi वा LAN नेटवर्कमा छैन। यसलाई फोन जस्तै Wi-Fi मा जडान गर्नुहोस्, त्यसपछि फेरि प्रयास गर्नुहोस्।',
    },
    'PAIRING_LOCAL_ONLY': {
        "en": 'Pairing is allowed from this PC only',
        "ne": 'यो PC बाट मात्र जोड्ने अनुमति छ',
    },
    'PAIR_CODE_EXPIRED': {
        "en": 'Pairing code expired',
        "ne": 'जोड्ने कोडको समय सकियो',
    },
    'PAIR_CODE_INVALID': {
        "en": 'Invalid pairing code',
        "ne": 'जोड्ने कोड अमान्य छ',
    },
    'PAIR_CODE_USED': {
        "en": 'Pairing code already used',
        "ne": 'जोड्ने कोड पहिले नै प्रयोग भइसकेको छ',
    },
    'PAYMENT_ALREADY_VOIDED': {
        "en": 'This payment is already void',
        "ne": 'यो भुक्तानी पहिले नै शून्य छ',
    },
    'PAYMENT_DATE_IN_FUTURE': {
        "en": 'Payment date cannot be in the future',
        "ne": 'भुक्तानी मिति भविष्यमा हुन सक्दैन',
    },
    'PAYMENT_NOT_FOUND': {
        "en": 'Payment not found',
        "ne": 'भुक्तानी फेला परेन',
    },
    'PROPERTY_ARCHIVED': {
        "en": 'This property is archived',
        "ne": 'यो सम्पत्ति अभिलेखमा राखिएको छ',
    },
    'PROPERTY_HAS_ACTIVE_AGREEMENT': {
        "en": 'A unit in this property has an active agreement',
        "ne": 'यस सम्पत्तीमा एक इकाईको सक्रिय सम्झौता छ',
    },
    'PROPERTY_NAME_TAKEN': {
        "en": 'A property with this name already exists',
        "ne": 'यस नामको सम्पत्ति पहिले नै अवस्थित छ',
    },
    'PROPERTY_NOT_FOUND': {
        "en": 'Property not found',
        "ne": 'सम्पत्ति भेटिएन',
    },
    'RATE_LIMITED': {
        "en": 'Too many attempts. Try again in {retry_after_seconds} seconds',
        "ne": 'धेरै प्रयासहरू। {retry_after_seconds} सेकेन्डमा पुन: प्रयास गर्नुहोस्',
    },
    'READING_EXISTS': {
        "en": 'A reading already exists for this month',
        "ne": 'यस महिनाको लागि पढाइ पहिले नै अवस्थित छ',
    },
    'READING_MONTH_AFTER_END': {
        "en": 'Reading month is after the agreement end',
        "ne": 'पठन महिना सम्झौता समाप्त भएको छ',
    },
    'READING_MONTH_BEFORE_START': {
        "en": 'Reading month is before the agreement start',
        "ne": 'सम्झौता सुरु हुनु अघि पढ्ने महिना हो',
    },
    'READING_MONTH_FUTURE': {
        "en": 'Readings cannot be entered for a future month',
        "ne": 'पढाइहरू भविष्यको महिनाको लागि प्रविष्ट गर्न सकिँदैन',
    },
    'READING_NOT_FOUND': {
        "en": 'Reading not found',
        "ne": 'पढाइ भेटिएन',
    },
    'RENT_CHANGE_BEFORE_START': {
        "en": 'Rent change cannot be before the start month',
        "ne": 'भाडा परिवर्तन सुरु महिना अघि हुन सक्दैन',
    },
    'RENT_CHANGE_CONFLICT': {
        "en": 'This month already has money on it ({month})',
        "ne": 'यो महिनामा पहिले नै पैसा छ ({month})',
    },
    'RENT_CHANGE_EXISTS': {
        "en": 'A rent change already exists for this month',
        "ne": 'यस महिनाको लागि भाडा परिवर्तन पहिले नै अवस्थित छ',
    },
    'SESSION_EXPIRED': {
        "en": 'Your session expired. Log in again.',
        "ne": 'तपाईंको सत्रको म्याद सकियो। फेरि लग इन गर्नुहोस्।',
    },
    'SETUP_ALREADY_DONE': {
        "en": 'The owner account already exists. Use Log in.',
        "ne": 'मालिक खाता पहिले नै अवस्थित छ। लग इन प्रयोग गर्नुहोस्।',
    },
    'SETUP_LOCAL_ONLY': {
        "en": 'Owner setup is allowed from this PC only',
        "ne": 'मालिक सेटअप यो पीसी बाट मात्र अनुमति छ',
    },
    'TENANT_ARCHIVED': {
        "en": 'This tenant is archived',
        "ne": 'यो भाडामा लिइएको छ',
    },
    'TENANT_HAS_ACTIVE_AGREEMENT': {
        "en": 'This tenant already has an active agreement',
        "ne": 'यो भाँडादारसँग पहिले नै सक्रिय सम्झौता छ',
    },
    'TENANT_NOT_FOUND': {
        "en": 'Tenant not found',
        "ne": 'भाँडादार फेला परेन',
    },
    'UNIT_ARCHIVED': {
        "en": 'This unit is archived',
        "ne": 'यो एकाइ अभिलेख गरिएको छ',
    },
    'UNIT_HAS_ACTIVE_AGREEMENT': {
        "en": 'This unit has an active agreement',
        "ne": 'यस इकाईसँग सक्रिय सम्झौता छ',
    },
    'UNIT_LABEL_TAKEN': {
        "en": 'This unit label already exists in the property',
        "ne": 'यो एकाई लेबल पहिले नै सम्पत्तीमा अवस्थित छ',
    },
    'UNIT_NOT_FOUND': {
        "en": 'Unit not found',
        "ne": 'एकाइ फेला परेन',
    },
    'UNIT_OCCUPIED': {
        "en": 'This unit already has an active tenant',
        "ne": 'यस इकाईमा पहिले नै सक्रिय भाडामा लिने व्यक्ति छ',
    },
    'UNKNOWN': {
        "en": 'Something went wrong ({code})',
        "ne": 'केहि गलत भयो ({code})',
    },
    'UNKNOWN_SETTING': {
        "en": 'Unknown setting: {key}',
        "ne": 'अज्ञात सेटिङ: {key}',
    },
    'USERNAME_TAKEN': {
        "en": 'This username is already taken',
        "ne": 'यो प्रयोगकर्ता नाम पहिले नै लिइएको छ',
    },
    'USER_DISABLED': {
        "en": 'This user is disabled',
        "ne": 'यो प्रयोगकर्ता असक्षम छ',
    },
    'USER_NOT_FOUND': {
        "en": 'User not found',
        "ne": 'प्रयोगकर्ता फेला परेन',
    },
    'VALIDATION_ERROR': {
        "en": 'Check the form fields and try again',
        "ne": 'फारम फिल्डहरू जाँच गर्नुहोस् र फेरि प्रयास गर्नुहोस्',
    },
    'WEAK_PASSWORD': {
        "en": 'Password must be at least 8 characters',
        "ne": 'पासवर्ड कम्तिमा 8 वर्णको हुनुपर्छ',
    },
    'WRONG_PASSWORD': {
        "en": 'Old password is incorrect',
        "ne": 'पुरानो पासवर्ड गलत छ',
    },
}

DEFAULT_LANGUAGE = "ne"

def normalize_language(lang):
    if isinstance(lang, str):
        primary = lang.split(",")[0].split(";")[0].strip().lower()
        if primary.startswith("ne"):
            return "ne"
        if primary.startswith("en"):
            return "en"
    return DEFAULT_LANGUAGE


def _template(code, lang):
    entry = MESSAGES.get(code, {})
    return entry.get(lang) or entry.get("en") or entry.get("ne") or code


def get_message(code, lang=DEFAULT_LANGUAGE, params=None, **kwargs):
    """Return the message for an API error code in the requested language."""
    if params is None:
        params = kwargs
    template = _template(code, normalize_language(lang))
    try:
        return template.format(**(params or {}))
    except (KeyError, IndexError, ValueError):
        return template


def message(code, lang=DEFAULT_LANGUAGE, params=None, **kwargs):
    return get_message(code, lang, params, **kwargs)


def translate(code, lang=DEFAULT_LANGUAGE, params=None, **kwargs):
    return get_message(code, lang, params, **kwargs)


def t(code, lang=DEFAULT_LANGUAGE, params=None, **kwargs):
    return get_message(code, lang, params, **kwargs)
