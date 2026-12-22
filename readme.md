# Indian Number System for NVDA

Indian Number System is an NVDA add-on that helps NVDA read numbers in a
way that is familiar to users in India in Lakhs & Crores instead of millions & billions. It is useful when reading
amounts, account details, phone numbers, OTPs, reference numbers and
other numeric information.

## Download

**[Download Indian Number System NVDA Add-on v1.0.0](https://github.com/rameshpatil7721/indianNumberSystem-NVDA-Addon/releases/download/v1.0.0/indianNumberSystem-1.0.0.nvda-addon)**

**[View GitHub Repository](https://github.com/rameshpatil7721/indianNumberSystem-NVDA-Addon)**

## Reading Modes

The add-on provides four reading modes. You can select a mode from the
add-on settings or cycle through the modes using the keyboard shortcut.

### 1. Smart Indian

Smart Indian is the recommended mode for everyday use. It keeps NVDA's
normal reading for ordinary short numbers and changes the reading style
when needed.

**How it reads numbers**

| Number | How Smart Indian handles it |
|---|---|
| `1234` | Uses normal NVDA reading |
| `12345` | Uses normal NVDA reading |
| `123456` | 1 Lakh 23 Thousand 456 |
| `123456789` | 12 Crore 34 Lakh 56 Thousand 789 |
| `123456789012` | 12,345 Crore 67 Lakh 89 Thousand 12 |
| `1234567890123` | Reads digit by digit |

-   Numbers with 1 to 5 digits are normally left to NVDA.
-   Numbers with 6 to 12 digits are read using Indian grouping, such as
    Thousand, Lakh and Crore.
-   Numbers longer than 12 digits are read digit by digit.
-   Decimal digits are read digit by digit after the word "point".
-   Numbers beginning with zero, such as `001234` or `0123456789`, are
    not converted by Smart Indian. NVDA handles them normally. This
    helps preserve values where the starting zero is important.

**Context-aware reading**

Sometimes a number should be read digit by digit in cases where we are reading OTP, Account No, PIN Code etc.
For example, an OTP, PIN, mobile number or account number is
usually easier to understand when each digit is spoken separately.

When this option is enabled, Smart Indian looks for a related word near
the number. For example:

| Text | Reading of the number |
|---|---|
| `OTP 4821` | 4 8 2 1 |
| `PIN 5732` | 5 7 3 2 |
| `Mobile number 9876543210` | 9 8 7 6 5 4 3 2 1 0 |
| `Account number 123456789012` | 1 2 3 4 5 6 7 8 9 0 1 2 |

The add-on includes a list of common words such as OTP, PIN, mobile,
phone, account number, customer ID, reference number, transaction ID,
Aadhaar and PAN. You can edit this comma-separated list in the add-on
settings and add words used in your work.

The context-aware option works when the related word appears close to
the number. It is intended to recognise the label and its value in the
same piece of text; it does not search the entire document.

**Excel column heading feature**

When this option is enabled, the add-on checks the heading of the current column in Excel against the configured heading list. If the heading matches any word in the list, the number in the active cell is read digit by digit.

**Note:** This feature works only when column header reporting is enabled in NVDA's Excel settings.
For example:

| Excel column heading | Cell value | How the value is read |
|---|---:|---|
| Customer Name | 123456 | Indian grouping |
| Mobile Number | 9876543210 | 9 8 7 6 5 4 3 2 1 0 |
| Account Number | 123456789012 | 1 2 3 4 5 6 7 8 9 0 1 2 |
| Branch Name | 123456 | Indian grouping |

The add-on uses the actual Excel column heading available to NVDA. It
does not depend on the heading being repeated in the cell's spoken text.
You can edit the list of recognised Excel headings in the settings.

**Alphanumeric identifiers**

Smart Indian can also recognise common codes containing both letters and
numbers. For example, a code such as `ABCD123456` can be read with the
letters and digits separated, making it easier to understand. This
feature can be enabled or disabled in settings.

### 2. Full Indian

Full Indian is useful when you regularly work with very large figures,
such as financial amounts, business figures, reports and statistical
data.

It uses Indian number names beyond Crore, including Arab, Kharab, Neel,
Padma, Shankh and Mahashankh.

**How it reads numbers**

| Number | Full Indian reading |
|---|---|
| `123456` | 1 Lakh 23 Thousand 456 |
| `123456789` | 12 Crore 34 Lakh 56 Thousand 789 |
| `123456789012` | 1 Kharab 23 Arab 45 Crore 67 Lakh<br>89 Thousand 12 |
| `1234567890123` | 12 Kharab 34 Arab 56 Crore 78 Lakh<br>90 Thousand 123 |
| `12345678901234567890` | 1 Mahashankh 23 Shankh 45 Padma 67<br>Neel 89 Kharab 1 Arab 23 Crore 45<br>Lakh 67 Thousand 890 |
| More than 20 digits | Reads digit by digit |

-   Numbers with 1 to 5 digits are normally left to NVDA.
-   Numbers with 6 to 20 digits are converted using Indian number units.
-   Numbers longer than 20 digits are read digit by digit.
-   The supported units are Thousand, Lakh, Crore, Arab, Kharab, Neel,
    Padma, Shankh and Mahashankh.
-   Numbers beginning with zero are not converted by Full Indian. NVDA
    handles them normally.

Full Indian also has optional context-aware, Excel heading and
alphanumeric features. These can be enabled separately in the add-on
settings. They are disabled by default in Full Indian, so you can turn
on only the features you need.

### 3. Digit / Identifier

This mode reads numbers digit by digit. It is useful when every digit
must be heard separately, such as for mobile numbers, OTPs, PINs and
numeric identifiers.

For example, `9876543210` is read as:

`9 8 7 6 5 4 3 2 1 0`

### 4. NVDA Default

This mode leaves number reading to NVDA. The add-on does not convert the
numbers.

## Settings

Open NVDA menu and go to:

**Preferences → Settings → Indian Number System**

From the settings panel, you can:

-   Select one of the four reading modes.
-   Enable or disable context-aware reading.
-   Edit the comma-separated context words.
-   Enable or disable alphanumeric identifier reading.
-   Enable or disable Excel column heading detection.
-   Edit the comma-separated Excel heading words.
-   Restore the add-on's default settings.

Some options are available separately for Smart Indian and Full Indian.
The default settings are selected to make Smart Indian ready for
everyday use.

## Keyboard Shortcut

The default shortcut to cycle through the four reading modes is:

**NVDA + Ctrl + Shift + F**

Each time you press the shortcut, the add-on moves to the next mode and
announces its name.

You can change the shortcut from:

**NVDA menu → Preferences → Input Gestures → Indian Number System**

Find the command for cycling the reading modes and assign your preferred
shortcut.

## Installation

1.  Download the `.nvda-addon` file.
2.  Open the downloaded file.
3.  NVDA will ask whether you want to install the add-on. Choose
    **Yes**.
4.  Restart NVDA if requested.

## Important Notes

-   Smart Indian and Full Indian leave numbers beginning with zero to
    NVDA, so the add-on does not remove or convert their leading zeros.
-   Digit / Identifier mode reads numbers digit by digit, including
    numbers beginning with zero.
-   Context-aware and Excel heading features are optional. Their
    behaviour depends on the options enabled in the settings.
-   The add-on changes how NVDA speaks numbers. It does not change the
    original text or values in documents, spreadsheets or applications.

## Feedback and Suggestions

Suggestions and reports about issues are welcome. Please provide the
NVDA version, the selected reading mode and an example of the text that
was read incorrectly when reporting a problem.

**Author:** Ramesh Patil

**Email:** [rameshpatil.rp019@gmail.com](mailto:rameshpatil.rp019@gmail.com)

**GitHub Repository:** [Indian Number System – NVDA Add-on](https://github.com/rameshpatil7721/indianNumberSystem-NVDA-Addon)