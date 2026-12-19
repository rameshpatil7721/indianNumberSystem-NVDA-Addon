# -*- coding: UTF-8 -*-
"""
Indian Number System - NVDA 2026
Modes:
  0 Smart Indian
  1 Full Indian
  2 Digit / Identifier
  3 NVDA Default
"""

import re
import os
import webbrowser
import config
import globalPluginHandler
import ui
import api
import gui
import wx
from gui.settingsDialogs import SettingsPanel
from speech import extensions
from scriptHandler import script


SECTION = "indianNumberSystem"

MODE_SMART = 0
MODE_FULL = 1
MODE_DIGITS = 2
MODE_DEFAULT = 3

MODE_NAMES = {
    MODE_SMART: "Smart Indian",
    MODE_FULL: "Full Indian",
    MODE_DIGITS: "Digit / Identifier",
    MODE_DEFAULT: "NVDA Default",
}

SMART_MAX_DIGITS = 12
FULL_MAX_DIGITS = 20

DEFAULT_OTP_WORDS = (
    "otp, one time password, one time passcode, pin, pincode, pin code, "
    "postal code, verification code, verification number, security code, "
    "security pin, passcode"
)
DEFAULT_PHONE_WORDS = (
    "mobile, mob, mobile number, phone, phone number, telephone, tel, "
    "telephone number, contact, contact number, call, whatsapp, helpline, landline"
)
DEFAULT_IDENTIFIER_WORDS = (
    "account number, account no, a/c, a/c number, customer id, customer number, "
    "customer no, cif, cif number, reference number, reference no, ref, ref number, "
    "transaction id, transaction number, transaction no, utr, utr number, "
    "cheque number, cheque no, check number, check no, policy number, policy no, "
    "application number, application no, acc no, acc number, a/c no, ac no, ac number, "
    "reference, ifsc, ifsc code, bank account, bank account number, account id, reference id, "
    "transaction reference, payment reference, beneficiary id, aadhaar number, "
    "aadhar number, pan number, gstin, gstin number, rrn, rrn number, upi reference"
)
DEFAULT_CONTEXT_WORDS = ", ".join((
    DEFAULT_OTP_WORDS,
    DEFAULT_PHONE_WORDS,
    DEFAULT_IDENTIFIER_WORDS,
))
DEFAULT_EXCEL_HEADER_WORDS = (
    "mobile, mob, phone, telephone, tel, contact, whatsapp, helpline, landline, "
    "otp, one time password, one time passcode, pin, pincode, pin code, postal code, "
    "verification code, verification number, security code, security pin, passcode, "
    "account number, account no, a/c, a/c number, customer id, customer number, "
    "customer no, cif, cif number, reference number, reference no, ref, ref number, "
    "transaction id, transaction number, transaction no, utr, utr number, "
    "cheque number, cheque no, check number, check no, policy number, policy no, "
    "application number, application no, acc no, acc number, a/c no, ac no, ac number, "
    "reference, ifsc, ifsc code, account id, reference id, bank account number, aadhaar number, "
    "aadhar number, pan number, gstin, gstin number, rrn, rrn number, upi reference"
)

if SECTION not in config.conf.spec:
    config.conf.spec[SECTION] = {"mode": "integer(0,3)"}
config.conf.spec[SECTION].update({
    "mode": "integer(0,3)",
    # Legacy keys remain declared so existing NVDA configuration is preserved.
    "otpWords": "string",
    "phoneWords": "string",
    "identifierWords": "string",
    "contextWords": "string",
    "contextWordsVersion": "integer(0,1)",
    "excelHeaderWords": "string",
    "smartContextDigits": "boolean",
    "smartAlphanumeric": "boolean",
    "smartExcelHeaders": "boolean",
    "fullContextDigits": "boolean",
    "fullAlphanumeric": "boolean",
    "fullExcelHeaders": "boolean",
})
if SECTION not in config.conf:
    config.conf[SECTION] = {}
_config_section = config.conf[SECTION]
if "mode" not in _config_section:
    _config_section["mode"] = MODE_SMART

# Migrate existing customized vocabularies into the new single context field.
# Keep user-added terms and merge in the current defaults once, so upgrades from
# older three-box settings also gain newer defaults such as "acc no", Aadhaar,
# PAN and standalone "reference". A version marker prevents re-adding terms on
# every startup after the user edits the shared list.
if "contextWords" not in _config_section:
    legacy_values = []
    for _legacy_key in ("otpWords", "phoneWords", "identifierWords"):
        if _legacy_key in _config_section:
            legacy_values.extend(
                item.strip() for item in str(_config_section[_legacy_key] or "").split(",")
                if item.strip()
            )
    default_values = [item.strip() for item in DEFAULT_CONTEXT_WORDS.split(",") if item.strip()]
    _config_section["contextWords"] = ", ".join(dict.fromkeys(default_values + legacy_values))

if int(_config_section.get("contextWordsVersion", 0) or 0) < 1:
    _existing_context_values = [
        item.strip() for item in str(_config_section.get("contextWords", "") or "").split(",")
        if item.strip()
    ]
    _default_context_values = [
        item.strip() for item in DEFAULT_CONTEXT_WORDS.split(",") if item.strip()
    ]
    _config_section["contextWords"] = ", ".join(
        dict.fromkeys(_existing_context_values + _default_context_values)
    )
    _config_section["contextWordsVersion"] = 1

if "otpWords" not in _config_section:
    _config_section["otpWords"] = DEFAULT_OTP_WORDS
if "phoneWords" not in _config_section:
    _config_section["phoneWords"] = DEFAULT_PHONE_WORDS
if "identifierWords" not in _config_section:
    _config_section["identifierWords"] = DEFAULT_IDENTIFIER_WORDS
if "excelHeaderWords" not in _config_section:
    _config_section["excelHeaderWords"] = DEFAULT_EXCEL_HEADER_WORDS
# Feature defaults: Smart Indian enables its three context features; Full Indian
# keeps them disabled until the user explicitly enables them.
for _key, _default in (
    ("smartContextDigits", True),
    ("smartAlphanumeric", True),
    ("smartExcelHeaders", True),
    ("fullContextDigits", False),
    ("fullAlphanumeric", False),
    ("fullExcelHeaders", False),
):
    if _key not in _config_section:
        _config_section[_key] = _default

ACTIVE_MODE = int(_config_section.get("mode", MODE_SMART))


# -----------------------------
# Patterns
# -----------------------------

NUMBER_RE = re.compile(
    # Treat underscores as filename separators, not as part of a number token.
    # Still block matches immediately adjacent to letters or digits, so the
    # numeric suffix of a mixed identifier such as INV123456789 is handled by
    # the dedicated mixed-token logic instead of being matched independently.
    r"(?<![^\W_])"
    r"[+-]?(?:\d{1,3}(?:,\d{2,3})+|\d+)"
    r"(?:\.\d+)?"
    r"(?![^\W_])"
)

# Cheap pre-check used by the speech filter before invoking the full pipeline.
HAS_DIGIT_RE = re.compile(r"\d")

# Smart mode's hard boundary: any numeric value with more than 12 integer
# digits is read digit-by-digit, wherever it appears (including filenames,
# underscore-delimited text, and numeric suffixes attached to letters).
# This candidate pattern deliberately does not require word boundaries around
# the whole token; the digit-count check below decides whether to transform it.
SMART_LONG_NUMBER_RE = re.compile(
    r"(?<!\d)(?P<value>[+-]?(?:\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?)(?!\d)"
)

IFSC_RE = re.compile(r"(?i)\b[A-Z]{4}0[A-Z0-9]{6}\b")

# OTP/PIN, phone and banking identifiers use a single shared context matcher.
CONTEXT_WORDS_RE = re.compile(r"(?!)")

PHONE_NUMBER_RE = re.compile(
    # +91 may be attached to the subscriber number or separated by space/hyphen.
    # Bare 91 requires a separator, avoiding false phone detection of a reference
    # such as 919876543210 when no phone context is present.
    r"(?<![\w+])(?P<prefix>\+91[\s-]?|91[\s-]+)"
    r"(?P<number>\d(?:[\s-]?\d){9})(?!\w)"
)

# Excel column-header context comes from the header exposed by NVDA's ExcelCell.
# It is active in Smart Indian and optionally in Full Indian mode.
EXCEL_DIGIT_HEADER_RE = re.compile(
    r"(?i)\b(?:"
    r"mobile|mob|phone|telephone|tel|contact|whatsapp|helpline|landline|"
    r"otp|one[\s-]*time[\s-]*(?:password|passcode)|"
    r"pin|pincode|pin[\s-]*code|postal[\s-]*code|"
    r"verification(?:\s+(?:code|number))?|"
    r"security(?:\s+(?:code|pin))?|passcode|"
    r"account(?:\s+(?:number|no\.?))?|a/c(?:\s+(?:number|no\.?))?|"
    r"customer(?:\s+(?:id|number|no\.?))?|"
    r"cif(?:\s+(?:number|no\.?))?|"
    r"reference(?:\s+(?:number|no\.?))?|ref(?:\s+(?:number|no\.?))?|"
    r"transaction(?:\s+(?:id|number|no\.?))?|"
    r"utr(?:\s+(?:number|no\.?))?|"
    r"cheque(?:\s+(?:number|no\.?))?|check(?:\s+(?:number|no\.?))?|"
    r"policy(?:\s+(?:number|no\.?))?|"
    r"application(?:\s+(?:number|no\.?))?"
    r")\b"
)

# Context labels are compiled together from the single configurable vocabulary.


# Match each uninterrupted alphanumeric token separately. Underscores and
# hyphens are separators, so a filename is never treated as one giant code.
ALPHANUMERIC_IDENTIFIER_RE = re.compile(
    r"(?<![A-Za-z0-9])(?P<token>[A-Za-z0-9]+)(?![A-Za-z0-9])"
)

def _parse_words(value):
    """Parse comma-separated vocabulary phrases, ignoring empty entries."""
    return tuple(dict.fromkeys(
        item.strip() for item in str(value or "").split(",") if item.strip()
    ))


def _phrase_pattern(words):
    """Build a case-insensitive phrase matcher with flexible spaces/hyphens."""
    alternatives = []
    for word in sorted(words, key=len, reverse=True):
        pieces = re.split(r"[\s-]+", word.strip())
        escaped = r"[\s-]+".join(re.escape(piece) for piece in pieces if piece)
        if escaped:
            alternatives.append(escaped)
    if not alternatives:
        return r"(?!)"
    return r"(?i)(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)"


def _compile_context_patterns():
    """Refresh the shared context vocabulary and separate Excel header matcher."""
    section = config.conf[SECTION]
    contexts = _parse_words(section["contextWords"])
    excel = _parse_words(section["excelHeaderWords"])

    global CONTEXT_WORDS_RE, EXCEL_DIGIT_HEADER_RE
    CONTEXT_WORDS_RE = re.compile(_phrase_pattern(contexts))
    EXCEL_DIGIT_HEADER_RE = re.compile(_phrase_pattern(excel))



_compile_context_patterns()



FULL_UNITS = (
    (10**19, "Mahashankh"),
    (10**17, "Shankh"),
    (10**15, "Padma"),
    (10**13, "Neel"),
    (10**11, "Kharab"),
    (10**9, "Arab"),
    (10**7, "Crore"),
    (10**5, "Lakh"),
    (10**3, "Thousand"),
)


# -----------------------------
# Number helpers
# -----------------------------

def _parts(value):
    value = value.strip()
    sign = ""
    if value.startswith("-"):
        sign = "Minus "
        value = value[1:]
    elif value.startswith("+"):
        sign = "Plus "
        value = value[1:]

    value = value.replace(",", "")
    if "." in value:
        integer, decimal = value.split(".", 1)
    else:
        integer, decimal = value, None
    return sign, integer, decimal


def _has_leading_zero(value):
    """Return True when a numeric token has leading zero(s) in its integer part."""
    try:
        integer = _parts(value)[1]
    except Exception:
        return False
    return len(integer) > 1 and integer.startswith("0")


def integer_digits(value):
    try:
        return len(_parts(value)[1])
    except Exception:
        return 0


def digit_by_digit(value):
    sign, integer, decimal = _parts(value)
    if not integer.isdigit():
        return value

    result = sign + " ".join(integer)
    if decimal is not None:
        result += " point " + " ".join(decimal)
    return result


def format_indian_integer(number):
    if number == 0:
        return "0"

    parts = []

    crore, number = divmod(number, 10**7)
    if crore:
        parts.append(f"{crore} Crore")

    lakh, number = divmod(number, 10**5)
    if lakh:
        parts.append(f"{lakh} Lakh")

    thousand, number = divmod(number, 10**3)
    if thousand:
        parts.append(f"{thousand} Thousand")

    if number:
        parts.append(str(number))

    return " ".join(parts)


def indian_number(value):
    sign, integer, decimal = _parts(value)
    try:
        number = int(integer)
    except ValueError:
        return value

    result = sign + format_indian_integer(number)
    if decimal is not None:
        result += " point " + " ".join(decimal)
    return result


def format_full_integer(number):
    if number == 0:
        return "0"

    parts = []
    remainder = number

    for scale, name in FULL_UNITS:
        quantity, remainder = divmod(remainder, scale)
        if quantity:
            parts.append(f"{quantity} {name}")

    if remainder:
        parts.append(str(remainder))

    return " ".join(parts)


def full_indian_number(value):
    sign, integer, decimal = _parts(value)
    if len(integer) > FULL_MAX_DIGITS:
        return digit_by_digit(value)

    try:
        number = int(integer)
    except ValueError:
        return value

    result = sign + format_full_integer(number)
    if decimal is not None:
        result += " point " + " ".join(decimal)
    return result


def _ranges(text):
    ranges = []
    for match in IFSC_RE.finditer(text):
        ranges.append((match.start(), match.end()))
    return ranges


def _leading_zero_ranges(text):
    """Find leading-zero numbers and mixed tokens containing leading-zero runs.

    These ranges are left untouched in Smart Indian and Full Indian so NVDA
    receives the original text. Digit / Identifier mode deliberately ignores
    this protection.
    """
    ranges = []
    for match in NUMBER_RE.finditer(text):
        if _has_leading_zero(match.group()):
            ranges.append((match.start(), match.end()))

    for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
        token = match.group("token")
        if re.search(r"[A-Za-z]", token) and any(
            len(run.group()) > 1 and run.group().startswith("0")
            for run in re.finditer(r"\d+", token)
        ):
            ranges.append(match.span("token"))
    return ranges


def _strong_alphanumeric_code(token):
    """Require adjacent runs of 4+ letters and 4+ digits, in either order."""
    return bool(
        re.search(r"(?:[A-Za-z]{4,}\d{4,}|\d{4,}[A-Za-z]{4,})", token)
    )


def _mode_number_in_mixed_token(value, mode):
    """Apply the selected number mode to digits inside a non-special code."""
    count = integer_digits(value)
    if mode == MODE_DIGITS:
        return digit_by_digit(value)
    if count <= 5:
        return value
    if mode == MODE_SMART:
        return digit_by_digit(value) if count > SMART_MAX_DIGITS else indian_number(value)
    if mode == MODE_FULL:
        return full_indian_number(value)
    return value


def _transform_mixed_token_numbers(text, mode, protected_ranges=None):
    """Transform number runs in mixed tokens without spelling ordinary words."""
    protected_ranges = protected_ranges or []
    replacements = []
    for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
        start, end = match.span("token")
        token = match.group("token")
        if not (re.search(r"[A-Za-z]", token) and re.search(r"\d", token)):
            continue
        if _overlap(start, end, protected_ranges):
            continue
        if mode in (MODE_SMART, MODE_FULL) and any(
            len(run.group()) > 1 and run.group().startswith("0")
            for run in re.finditer(r"\d+", token)
        ):
            continue

        pieces = list(re.finditer(r"\d+(?:\.\d+)?", token))
        if not pieces:
            continue
        rendered = []
        cursor = 0
        changed = False
        for piece in pieces:
            rendered.append(token[cursor:piece.start()])
            original_number = piece.group()
            converted = _mode_number_in_mixed_token(original_number, mode)
            if converted != original_number:
                changed = True
                # Add speech boundaries around converted number words/digits.
                if rendered and rendered[-1] and rendered[-1][-1].isalnum():
                    rendered.append(" ")
                rendered.append(converted)
                if piece.end() < len(token) and token[piece.end()].isalnum():
                    rendered.append(" ")
            else:
                rendered.append(original_number)
            cursor = piece.end()
        rendered.append(token[cursor:])
        result = "".join(rendered)
        if changed and result != token:
            replacements.append((start, end, result))
    return _replace_ranges(text, replacements)


def _context_feature_enabled(mode):
    if mode == MODE_SMART:
        return bool(config.conf[SECTION]["smartContextDigits"])
    if mode == MODE_FULL:
        return bool(config.conf[SECTION]["fullContextDigits"])
    return False


def _alphanumeric_feature_enabled(mode):
    if mode == MODE_SMART:
        return bool(config.conf[SECTION]["smartAlphanumeric"])
    if mode == MODE_FULL:
        return bool(config.conf[SECTION]["fullAlphanumeric"])
    return False


def _excel_feature_enabled(mode):
    if mode == MODE_SMART:
        return bool(config.conf[SECTION]["smartExcelHeaders"])
    if mode == MODE_FULL:
        return bool(config.conf[SECTION]["fullExcelHeaders"])
    return False


def _text_needs_processing(text, mode):
    """Fast pre-check for whether this text may need number transformation."""
    if mode == MODE_DEFAULT or not HAS_DIGIT_RE.search(text):
        return False

    stripped = text.strip()

    if stripped.isdigit():
        if len(stripped) == 1:
            return False
        if mode in (MODE_SMART, MODE_FULL) and len(stripped) <= 5:
            return False

    if mode == MODE_DIGITS:
        protected = _ranges(text)
        # Mixed identifiers may not contain a standalone NUMBER_RE match
        # because their digits touch letters (for example INV123456789).
        # Still process them so Digit / Identifier mode can space the digits.
        for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
            start, end = match.span("token")
            token = match.group("token")
            if (
                not _overlap(start, end, protected)
                and re.search(r"[A-Za-z]", token)
                and re.search(r"\d{2,}", token)
            ):
                return True
        return any(
            len(re.sub(r"\D", "", match.group())) >= 2
            and not _overlap(match.start(), match.end(), protected)
            for match in NUMBER_RE.finditer(text)
        )

    context_enabled = _context_feature_enabled(mode)
    alphanumeric_enabled = _alphanumeric_feature_enabled(mode)

    if context_enabled:
        # Context labels and explicit +91 / separated 91 phone formats share
        # the same candidate rules; country-code recognition remains separate
        # from the configurable context vocabulary.
        if (CONTEXT_WORDS_RE.search(text) or PHONE_NUMBER_RE.search(text)) and _context_replacements(text):
            return True
        if IFSC_RE.search(text):
            return True

    if alphanumeric_enabled:
        protected = _alphanumeric_protected_ranges(text) + _leading_zero_ranges(text)
        for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
            start, end = match.span("token")
            token = match.group("token")
            if _overlap(start, end, protected):
                continue
            if _strong_alphanumeric_code(token) and _generic_alphanumeric_replacement(token) != token:
                return True

    # Mixed identifiers such as INV123456789 may not qualify for the special
    # four-letter/four-digit rule, but their numeric portion must still follow
    # the selected number mode. Ensure the speech filter sends them through
    # transform_text instead of letting NVDA pronounce the digits as millions.
    mixed_protected = _ranges(text) + _leading_zero_ranges(text)
    for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
        start, end = match.span("token")
        token = match.group("token")
        if _overlap(start, end, mixed_protected):
            continue
        if re.search(r"[A-Za-z]", token) and re.search(r"\d", token):
            if any(
                len(re.sub(r"\D", "", number.group())) > 1
                for number in re.finditer(r"\d+(?:\.\d+)?", token)
            ):
                return True

    # Excel header context is checked separately for short 4-5 digit values.
    has_long_number = any(
        integer_digits(m.group()) > 5 and not _has_leading_zero(m.group())
        for m in NUMBER_RE.finditer(text)
    )
    if not has_long_number:
        return False
    protected = _ranges(text) + _leading_zero_ranges(text)
    return any(
        integer_digits(match.group()) > 5
        and not _has_leading_zero(match.group())
        and not _overlap(match.start(), match.end(), protected)
        for match in NUMBER_RE.finditer(text)
    )


def _text_might_need_excel_context(text, mode):
    """Quickly identify short numeric values that may be in an Excel ID column.

    Smart Indian normally leaves 1-5 digit values to NVDA. A four- or
    five-digit value in an Excel column headed Mobile, OTP, Account, etc. is an
    exception. This helper lets the filter inspect Excel focus only for those
    plausible values, rather than for every speech sequence.
    """
    if not HAS_DIGIT_RE.search(text):
        return False
    if not _excel_feature_enabled(mode):
        return False
    short_numeric = any(
        4 <= integer_digits(match.group()) <= 5
        and not _has_leading_zero(match.group())
        for match in NUMBER_RE.finditer(text)
    )
    if not short_numeric:
        return False
    protected = _ranges(text)
    return any(
        4 <= integer_digits(match.group()) <= 5
        and not _has_leading_zero(match.group())
        and not _overlap(match.start(), match.end(), protected)
        for match in NUMBER_RE.finditer(text)
    )


def _overlap(start, end, ranges):
    return any(start < b and end > a for a, b in ranges)


def _replace_ranges(text, replacements):
    replacements.sort(key=lambda x: x[0])
    out = []
    cursor = 0

    for start, end, replacement in replacements:
        if start < cursor:
            continue
        out.append(text[cursor:start])
        out.append(replacement)
        cursor = end

    out.append(text[cursor:])
    return "".join(out)


def _identifier_digits(value):
    """Speak contextual numeric identifiers digit-by-digit and mixed IDs character-by-character.

    This function is used by explicit OTP/phone/banking context rules. In a
    recognized identifier context, all letters and digits are separated so
    codes such as PAN and IFSC are spoken unambiguously.
    """
    if any(char.isalpha() for char in value) and any(char.isdigit() for char in value):
        out = []
        for char in value:
            if char.isalnum():
                if out and out[-1] != " ":
                    out.append(" ")
                out.append(char)
                out.append(" ")
            else:
                if out and out[-1] != " ":
                    out.append(" ")
                out.append(char)
                out.append(" ")
        return "".join(out).strip()

    out = []
    previous_digit = False
    for char in value:
        if char.isdigit():
            if previous_digit:
                out.append(" ")
            out.append(char)
            previous_digit = True
        else:
            out.append(char)
            previous_digit = False
    return "".join(out)


def _generic_alphanumeric_replacement(token):
    """Only separate long code-like runs in an unlabelled mixed token.

    - Four or more consecutive digits are spoken digit-by-digit.
    - Four or more consecutive UPPERCASE letters are spelled individually.
    - Short letter runs such as TXN remain for NVDA to pronounce normally.
    - Ordinary title/lowercase words such as Book in Book1 are not spelled.
    - Contextual identifiers use _identifier_digits instead and are unaffected.
    """
    pieces = list(re.finditer(r"[A-Za-z]+|[0-9]+|[^A-Za-z0-9]+", token))
    rendered = []
    previous_kind = None
    changed = False

    for piece in pieces:
        part = piece.group(0)
        if part.isalpha():
            if len(part) >= 4 and part.isupper():
                value = " ".join(part)
                kind = "spelled_letters"
                changed = True
            else:
                value = part
                kind = "letters"
        elif part.isdigit():
            if len(part) >= 4:
                value = " ".join(part)
                kind = "spaced_digits"
                changed = True
            else:
                value = part
                kind = "digits"
        else:
            value = part
            kind = "separator"

        # Insert a word boundary when adjacent letter/digit runs touch in the
        # original token. Keep actual hyphens/underscores unchanged.
        if rendered and previous_kind != "separator" and kind != "separator":
            rendered.append(" ")
        rendered.append(value)
        previous_kind = kind

    return "".join(rendered) if changed else token


CONTEXT_MIN_DIGITS = 4
CONTEXT_MAX_DIGITS = 12
CONTEXT_MAX_GAP = 30

# Numeric candidates may contain spaces/hyphens. Alphanumeric candidates must
# be a single token containing both letters and digits. A word boundary prevents
# partial matching of a longer digit string.
_CONTEXT_CANDIDATE_RE = re.compile(
    r"(?<![\w])(?P<value>(?:[A-Za-z][A-Za-z0-9_/-]*\d[A-Za-z0-9_/-]*|\d[A-Za-z0-9_/-]*[A-Za-z][A-Za-z0-9_/-]*|\+?\d(?:[\d -]*\d)?))(?![\w])"
)


def _context_protected_ranges(text):
    """Keep IFSC codes and leading-zero values out of context matching."""
    return _ranges(text) + _leading_zero_ranges(text)


def _alphanumeric_protected_ranges(text):
    """Keep known IFSC codes out of generic alphanumeric-code handling."""
    return _ranges(text)


def _has_sentence_boundary(gap, label):
    """Reject cross-sentence matches but allow the abbreviation period in 'No.'."""
    allowed_leading_period = bool(
        re.search(r"(?i)(?:\bno|\bref|\bacc|\bacct|\bcif)\s*$", label)
        and gap.startswith(".")
    )
    for index, char in enumerate(gap):
        if char in "?!":
            return True
        if char == ".":
            if index == 0 and allowed_leading_period:
                continue
            return True
    return False


def _context_candidate(text, label_match, protected):
    """Find a 4-12 digit numeric/alphanumeric value within the shared 30-char gap."""
    label_end = label_match.end()
    search_end = min(len(text), label_end + CONTEXT_MAX_GAP + 64)
    tail = text[label_end:search_end]

    for candidate in _CONTEXT_CANDIDATE_RE.finditer(tail):
        start = label_end + candidate.start("value")
        if start - label_end > CONTEXT_MAX_GAP:
            break
        value = candidate.group("value").rstrip(" -")
        end = start + len(value)
        if not value:
            continue

        gap = text[label_end:start]
        if _has_sentence_boundary(gap, label_match.group(0)):
            break
        if _overlap(start, end, protected):
            continue

        digits = re.sub(r"\D", "", value)
        if not (CONTEXT_MIN_DIGITS <= len(digits) <= CONTEXT_MAX_DIGITS):
            # Reject overlong candidates as a whole; never capture just a prefix.
            continue
        return start, end, value
    return None


def _context_replacements(text):
    """Return shared OTP, phone-context and banking/reference replacements."""
    protected = _context_protected_ranges(text)
    replacements = []

    # Explicit country-code phone forms are handled separately from the shared
    # context matcher. Bare "91" requires a separator in PHONE_NUMBER_RE, so a
    # reference such as 919876543210 is not automatically classified as a phone.
    for match in PHONE_NUMBER_RE.finditer(text):
        start, end = match.span()
        if _overlap(start, end, protected):
            continue
        prefix = match.group("prefix")
        subscriber = re.sub(r"\D", "", match.group("number"))
        country = "plus 9 1 " if prefix.startswith("+91") else "9 1 "
        replacements.append((start, end, country + " ".join(subscriber)))

    for label in CONTEXT_WORDS_RE.finditer(text):
        found = _context_candidate(text, label, protected)
        if found:
            start, end, value = found
            if value.startswith("+") and re.fullmatch(r"\+\d[\d -]*", value):
                spoken = "plus " + " ".join(re.sub(r"\D", "", value))
            else:
                spoken = _identifier_digits(value)
            replacements.append((start, end, spoken))
    return replacements


# -----------------------------
# Smart mode
# -----------------------------

def _excel_digit_header(header):
    """Return True when an NVDA Excel column header indicates an identifier/phone value."""
    if not header:
        return False
    return bool(EXCEL_DIGIT_HEADER_RE.search(str(header)))


def smart_transform(text, excel_digit_context=False):
    # Enforce the >12-digit Smart Indian rule before context, filename,
    # or alphanumeric processing can consume the value.
    # This is intentionally independent of surrounding characters.
    def replace_overlong_number(match):
        value = match.group("value")
        if _has_leading_zero(value):
            return value
        if integer_digits(value) > SMART_MAX_DIGITS:
            return digit_by_digit(value)
        return value

    text = SMART_LONG_NUMBER_RE.sub(replace_overlong_number, text)
    protected = _ranges(text) + _leading_zero_ranges(text)
    replacements = []

    # Excel column-header context is a Smart Indian feature only.
    # When the current ExcelCell belongs to a phone/identifier-style
    # column, read numeric content digit-by-digit even when NVDA does
    # not repeat the column header in speech.
    if excel_digit_context:
        for match in NUMBER_RE.finditer(text):
            if not _overlap(match.start(), match.end(), protected):
                replacements.append(
                    (match.start(), match.end(), digit_by_digit(match.group()))
                )
        # IFSC values are normally protected from generic number rewriting.
        # In a configured identifier column, preserve letters and separate digits.
        for match in IFSC_RE.finditer(text):
            replacements.append(
                (match.start(), match.end(), _identifier_digits(match.group()))
            )

    # Context words and country-code phone formats are independently gated by
    # the Smart Indian context checkbox.
    if _context_feature_enabled(MODE_SMART):
        if CONTEXT_WORDS_RE.search(text) or PHONE_NUMBER_RE.search(text):
            replacements.extend(_context_replacements(text))
        # IFSC is a known banking identifier even when the word "IFSC" is not
        # repeated immediately before the code. Treat it as context handling,
        # not as generic alphanumeric handling.
        for match in IFSC_RE.finditer(text):
            replacements.append((match.start(), match.end(), _identifier_digits(match.group())))

    # Generic mixed alphanumeric handling is optional. Require both a run of at
    # least four letters and a run of at least four digits in the same token.
    if _alphanumeric_feature_enabled(MODE_SMART):
        alphanumeric_protected = _alphanumeric_protected_ranges(text) + _leading_zero_ranges(text)
        for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
            start, end = match.span("token")
            original = match.group("token")
            if (
                not _overlap(start, end, alphanumeric_protected)
                and _strong_alphanumeric_code(original)
            ):
                replacement = _generic_alphanumeric_replacement(original)
                if replacement != original:
                    replacements.append((start, end, replacement))

    text = _replace_ranges(text, replacements)

    # Mixed tokens that do not qualify for special alphanumeric handling follow
    # Smart Indian numeric rules for their digit runs; ordinary words stay intact.
    text = _transform_mixed_token_numbers(
        text, MODE_SMART, _alphanumeric_protected_ranges(text) + _leading_zero_ranges(text)
    )

    # Recalculate protected ranges after replacements.
    protected = _ranges(text)

    def replace_number(match):
        if _overlap(match.start(), match.end(), protected):
            return match.group()

        token = match.group()
        if _has_leading_zero(token):
            return token
        count = integer_digits(token)

        # Do not change ordinary values up to 10,000 or other five-digit
        # ordinary values. NVDA already handles these naturally.
        if count <= 5:
            return token

        # Safety boundary agreed for Smart mode.
        if count > SMART_MAX_DIGITS:
            return digit_by_digit(token)

        return indian_number(token)

    return NUMBER_RE.sub(replace_number, text)


def _apply_full_context_digit_rules(
    text, excel_digit_context=False, context_enabled=False, alphanumeric_enabled=False
):
    """Apply independently enabled context, alphanumeric and Excel rules."""
    protected = _ranges(text) + _leading_zero_ranges(text)
    replacements = []

    if excel_digit_context:
        for match in NUMBER_RE.finditer(text):
            if not _overlap(match.start(), match.end(), protected):
                replacements.append((match.start(), match.end(), digit_by_digit(match.group())))
        for match in IFSC_RE.finditer(text):
            replacements.append((match.start(), match.end(), _identifier_digits(match.group())))

    if context_enabled:
        if CONTEXT_WORDS_RE.search(text) or PHONE_NUMBER_RE.search(text):
            replacements.extend(_context_replacements(text))
        for match in IFSC_RE.finditer(text):
            replacements.append((match.start(), match.end(), _identifier_digits(match.group())))

    if alphanumeric_enabled:
        alphanumeric_protected = _alphanumeric_protected_ranges(text) + _leading_zero_ranges(text)
        for match in ALPHANUMERIC_IDENTIFIER_RE.finditer(text):
            start, end = match.span("token")
            original = match.group("token")
            if (
                not _overlap(start, end, alphanumeric_protected)
                and _strong_alphanumeric_code(original)
            ):
                replacement = _generic_alphanumeric_replacement(original)
                if replacement != original:
                    replacements.append((start, end, replacement))

    return _replace_ranges(text, replacements)


# -----------------------------
# Main transform
# -----------------------------

def transform_text(text, mode, excel_digit_context=False):
    if mode == MODE_DEFAULT:
        return text

    if mode == MODE_DIGITS:
        # Digit / Identifier mode applies digit-by-digit reading to numbers,
        # including numeric parts of dates, years, percentages, URLs and emails.
        protected = _ranges(text)
        text = _transform_mixed_token_numbers(text, MODE_DIGITS, protected)
        protected = _ranges(text)
        return NUMBER_RE.sub(
            lambda m: (
                m.group()
                if _overlap(m.start(), m.end(), protected)
                else digit_by_digit(m.group())
            ),
            text,
        )

    if mode == MODE_SMART:
        return smart_transform(text, excel_digit_context)

    if mode == MODE_FULL:
        # Optional Smart Indian context rules in Full Indian mode. This includes
        # OTP/PIN, phone, banking/reference, long alphanumeric IDs, and Excel
        # column-header detection. Off by default.
        if (
            _context_feature_enabled(MODE_FULL)
            or _alphanumeric_feature_enabled(MODE_FULL)
            or (excel_digit_context and _excel_feature_enabled(MODE_FULL))
        ):
            text = _apply_full_context_digit_rules(
                text,
                excel_digit_context=excel_digit_context and _excel_feature_enabled(MODE_FULL),
                context_enabled=_context_feature_enabled(MODE_FULL),
                alphanumeric_enabled=_alphanumeric_feature_enabled(MODE_FULL),
            )

        text = _transform_mixed_token_numbers(
            text, MODE_FULL, _alphanumeric_protected_ranges(text) + _leading_zero_ranges(text)
        )
        protected = _ranges(text) + _leading_zero_ranges(text)

        def replace_full(match):
            if _overlap(match.start(), match.end(), protected):
                return match.group()

            token = match.group()
            if _has_leading_zero(token):
                return token

            # Keep ordinary NVDA pronunciation for small values.
            if integer_digits(token) <= 5:
                return token

            return full_indian_number(token)

        return NUMBER_RE.sub(replace_full, text)

    return text


# -----------------------------
# Accessible NVDA Settings panel
# -----------------------------

class IndianNumberSystemSettingsPanel(SettingsPanel):
    title = "Indian Number System"

    def _add_caption(self, settingsSizer, text):
        caption = wx.StaticText(self, label=text)
        try:
            caption.Wrap(700)
        except Exception:
            pass
        settingsSizer.Add(caption, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, border=8)
        return caption

    def _add_checkbox(self, settingsSizer, key, label, description):
        self._add_caption(settingsSizer, description)
        control = wx.CheckBox(self, label=label)
        control.SetName(label)
        control.SetValue(bool(config.conf[SECTION][key]))
        self._controls[key] = control
        settingsSizer.Add(control, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.BOTTOM, border=8)
        return control

    def _add_text_field(self, settingsSizer, key, label, description):
        self._add_caption(settingsSizer, description)
        control = wx.TextCtrl(
            self,
            value=str(config.conf[SECTION][key]),
            style=wx.TE_MULTILINE | wx.TE_WORDWRAP,
            size=(-1, 62),
        )
        control.SetName(label)
        self._controls[key] = control
        settingsSizer.Add(control, proportion=0, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, border=8)
        return control

    def makeSettings(self, settingsSizer):
        global ACTIVE_MODE
        self._controls = {}

        self._add_caption(
            settingsSizer,
            "Choose how NVDA should read numbers. You can also cycle through modes "
            "using NVDA+Shift+F. The selected mode is saved in your NVDA configuration.",
        )
        mode_label = wx.StaticText(self, label="Number reading mode")
        settingsSizer.Add(mode_label, flag=wx.LEFT | wx.RIGHT | wx.TOP, border=8)
        self._modeChoice = wx.ComboBox(
            self,
            choices=[MODE_NAMES[i] for i in (MODE_SMART, MODE_FULL, MODE_DIGITS, MODE_DEFAULT)],
            style=wx.CB_READONLY,
        )
        self._modeChoice.SetName("Number reading mode")
        self._modeChoice.SetSelection(max(0, min(3, int(config.conf[SECTION]["mode"]))))

        self._infoButton = wx.Button(self, label="Read Instructions")
        self._infoButton.SetName("Open Indian Number System instructions in the default web browser")
        self._infoButton.Bind(wx.EVT_BUTTON, self._onShowInfo)

        modeSizer = wx.BoxSizer(wx.HORIZONTAL)
        modeSizer.Add(self._modeChoice, proportion=1, flag=wx.EXPAND | wx.RIGHT, border=8)
        modeSizer.Add(self._infoButton, proportion=0, flag=wx.ALIGN_CENTER_VERTICAL)
        settingsSizer.Add(
            modeSizer,
            proportion=0,
            flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND,
            border=8,
        )

        self._add_caption(
            settingsSizer,
            "SMART INDIAN OPTIONS — enabled by default. These options apply only when Smart Indian is selected.",
        )
        self._add_checkbox(
            settingsSizer,
            "smartContextDigits",
            "Enable context-based digit-by-digit reading in Smart Indian",
            "When enabled, nearby context words such as OTP, PIN, mobile, account number "
            "or reference can cause a 4–12 digit value to be read digit by digit. "
            "The +91 and separated 91 phone patterns are handled separately.",
        )
        self._add_checkbox(
            settingsSizer,
            "smartAlphanumeric",
            "Enable mixed alphanumeric identifier handling in Smart Indian",
            "This feature is deliberately conservative: it only handles a single code "
            "containing both at least four consecutive letters and at least four consecutive "
            "digits. Short prefixes such as E1020 or A1234 remain with NVDA.",
        )
        self._add_checkbox(
            settingsSizer,
            "smartExcelHeaders",
            "Use Excel column headers in Smart Indian",
            "When the current Excel column heading matches the list below, numeric cell "
            "values are read digit by digit, including short values that Smart Indian "
            "normally leaves unchanged.",
        )

        self._add_caption(
            settingsSizer,
            "SHARED WORD LISTS — used by Smart Indian and, when enabled, Full Indian. "
            "Separate each word or phrase with a comma.",
        )
        self._add_text_field(
            settingsSizer,
            "contextWords",
            "Context words and phrases",
            "Words that identify OTPs, PINs, phone numbers, account numbers, banking "
            "identifiers and references. The same list is used by both modes.",
        )
        self._add_text_field(
            settingsSizer,
            "excelHeaderWords",
            "Excel column-header words",
            "Column headings that indicate values should be read digit by digit, such as "
            "Mobile Number, OTP, Account Number or Reference Number.",
        )
        self._restoreButton = wx.Button(self, label="Restore All Defaults")
        self._restoreButton.Bind(wx.EVT_BUTTON, self._onRestoreDefaults)
        settingsSizer.Add(self._restoreButton, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.BOTTOM, border=8)

        self._add_caption(
            settingsSizer,
            "FULL INDIAN OPTIONS — disabled by default. Each option can be enabled independently. "
            "The two word lists above are reused; separate word fields are not required.",
        )
        self._add_checkbox(
            settingsSizer,
            "fullContextDigits",
            "Enable context-based digit-by-digit reading in Full Indian",
            "Use the shared context words and 4–12 digit candidate rules while keeping Full Indian number naming for ordinary numbers.",
        )
        self._add_checkbox(
            settingsSizer,
            "fullAlphanumeric",
            "Enable mixed alphanumeric identifier handling in Full Indian",
            "Apply the same conservative four-or-more letters plus four-or-more digits rule used by Smart Indian.",
        )
        self._add_checkbox(
            settingsSizer,
            "fullExcelHeaders",
            "Use Excel column headers in Full Indian",
            "Use the shared Excel header word list to read matching numeric cell values digit by digit.",
        )

    def _onShowInfo(self, event):
        """Open the add-on's generated HTML instructions in the default browser."""
        try:
            readme_path = os.path.abspath(
                os.path.join(
                    os.path.dirname(__file__),
                    "..",
                    "..",
                    "doc",
                    "en",
                    "readme.html",
                )
            )
            if not os.path.isfile(readme_path):
                ui.message("Indian Number System instructions file was not found")
                return

            readme_uri = "file:///" + readme_path.replace("\\", "/")
            if not webbrowser.open(readme_uri):
                ui.message("Unable to open Indian Number System instructions")
        except Exception:
            ui.message("Unable to open Indian Number System instructions")

    def _onRestoreDefaults(self, event):
        """Restore every setting control to the add-on's documented defaults."""
        self._controls["contextWords"].SetValue(DEFAULT_CONTEXT_WORDS)
        self._controls["excelHeaderWords"].SetValue(DEFAULT_EXCEL_HEADER_WORDS)

        checkbox_defaults = {
            "smartContextDigits": True,
            "smartAlphanumeric": True,
            "smartExcelHeaders": True,
            "fullContextDigits": False,
            "fullAlphanumeric": False,
            "fullExcelHeaders": False,
        }
        for key, default_value in checkbox_defaults.items():
            control = self._controls.get(key)
            if control is not None:
                control.SetValue(default_value)

        # Restore the mode choice as well; settings are persisted when the user
        # presses Apply or OK, following the normal NVDA Settings workflow.
        self._modeChoice.SetSelection(MODE_SMART)

    def onSave(self):
        global ACTIVE_MODE
        for key, control in self._controls.items():
            if key in ("contextWords", "excelHeaderWords"):
                config.conf[SECTION][key] = control.GetValue().strip()
            else:
                config.conf[SECTION][key] = bool(control.GetValue())
        selected = self._modeChoice.GetSelection()
        if selected < 0:
            selected = MODE_SMART
        config.conf[SECTION]["mode"] = selected
        ACTIVE_MODE = selected
        _compile_context_patterns()


# -----------------------------
# NVDA Global Plugin
# -----------------------------

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = "Indian Number System"

    def __init__(self):
        super().__init__()
        global ACTIVE_MODE
        self._mode = int(config.conf[SECTION]["mode"])
        ACTIVE_MODE = self._mode
        if IndianNumberSystemSettingsPanel not in gui.settingsDialogs.NVDASettingsDialog.categoryClasses:
            gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(
                IndianNumberSystemSettingsPanel
            )
        extensions.filter_speechSequence.register(self._filter_speechSequence)

    def terminate(self):
        try:
            extensions.filter_speechSequence.unregister(
                self._filter_speechSequence
            )
            if IndianNumberSystemSettingsPanel in gui.settingsDialogs.NVDASettingsDialog.categoryClasses:
                gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(
                    IndianNumberSystemSettingsPanel
                )
        finally:
            super().terminate()

    def _filter_speechSequence(self, speechSequence):
        mode = ACTIVE_MODE
        if mode == MODE_DEFAULT:
            return speechSequence

        # Most speech (typed letters, ordinary words, punctuation and speech
        # commands) has no digits. Return the original sequence immediately.
        # NVDA still calls this callback, but we avoid all further work.
        if isinstance(speechSequence, list):
            items = speechSequence
            if not any(
                isinstance(item, str) and HAS_DIGIT_RE.search(item)
                for item in items
            ):
                return speechSequence
        else:
            items = list(speechSequence)
            if not any(
                isinstance(item, str) and HAS_DIGIT_RE.search(item)
                for item in items
            ):
                return items

        process_item = [
            isinstance(item, str) and _text_needs_processing(item, mode)
            for item in items
        ]
        # Short ordinary numbers are normally left to NVDA in Smart Indian.
        # However, 4-5 digit values in an Excel mobile/OTP/account column may
        # need digit-by-digit speech. Only those values justify an Excel check.
        excel_candidate_items = [
            isinstance(item, str)
            and _text_might_need_excel_context(item, mode)
            for item in items
        ]

        needs_excel_context = _excel_feature_enabled(mode)
        excel_digit_context = False
        if needs_excel_context and (
            any(process_item) or any(excel_candidate_items)
        ):
            try:
                focus = api.getFocusObject()
                header = getattr(focus, "columnHeaderText", None)
                excel_digit_context = (
                    focus.__class__.__name__ == "ExcelCell"
                    and _excel_digit_header(header)
                )
            except Exception:
                # Never let context detection interfere with normal speech.
                excel_digit_context = False

        # If a short number is in a relevant Excel column, it is now worth
        # processing. Otherwise it remains untouched and never enters the full
        # transformation pipeline.
        if excel_digit_context:
            for index, candidate in enumerate(excel_candidate_items):
                if candidate:
                    process_item[index] = True

        if not any(process_item):
            return speechSequence if isinstance(speechSequence, list) else items

        result = []
        for item, should_process in zip(items, process_item):
            if should_process:
                result.append(
                    transform_text(
                        item,
                        mode,
                        excel_digit_context=excel_digit_context,
                    )
                )
            else:
                # Preserve ordinary text fragments and NVDA speech commands.
                result.append(item)

        return result

    @script(
        description="Cycle Indian Number System reading modes",
        gesture="kb:NVDA+control+shift+f"
    )
    def script_toggleIndianNumbers(self, gesture):
        global ACTIVE_MODE
        ACTIVE_MODE = (ACTIVE_MODE + 1) % 4
        self._mode = ACTIVE_MODE
        config.conf[SECTION]["mode"] = ACTIVE_MODE
        config.conf.save()
        ui.message(MODE_NAMES[ACTIVE_MODE])