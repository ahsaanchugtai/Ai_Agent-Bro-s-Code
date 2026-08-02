"""
Country (ISO 2-letter, jaise 'PK', 'GB') se phone dial code (jaise '92', '44')
tak map karta hai — WhatsApp link banate waqt sahi country code lagane
ke liye zaroori hai (warna local number kisi aur desh ka samajh liya jata hai).
"""

DIAL_CODES = {
    "PK": "92", "GB": "44", "US": "1", "CA": "1", "IN": "91", "AE": "971",
    "SA": "966", "AU": "61", "DE": "49", "FR": "33", "IT": "39", "ES": "34",
    "NL": "31", "TR": "90", "CN": "86", "JP": "81", "KR": "82", "BR": "55",
    "MX": "52", "ZA": "27", "EG": "20", "NG": "234", "KE": "254", "BD": "880",
    "ID": "62", "MY": "60", "SG": "65", "PH": "63", "TH": "66", "VN": "84",
    "QA": "974", "KW": "965", "OM": "968", "BH": "973", "JO": "962",
    "IE": "353", "PT": "351", "SE": "46", "NO": "47", "DK": "45", "FI": "358",
    "PL": "48", "RU": "7", "GR": "30", "NZ": "64", "AR": "54",
}


def get_dial_code(country_code: str) -> str | None:
    if not country_code:
        return None
    return DIAL_CODES.get(country_code.upper())