# Build customizations
# Change this file instead of sconstruct or manifest files, whenever possible.

from site_scons.site_tools.NVDATool.typings import AddonInfo, BrailleTables, SymbolDictionaries, SpeechDictionaries

# Since some strings in `addon_info` are translatable,
# we need to include them in the .po files.
# Gettext recognizes only strings given as parameters to the `_` function.
# To avoid initializing translations in this module we simply import a "fake" `_` function
# which returns whatever is given to it as an argument.
from site_scons.site_tools.NVDATool.utils import _

# Add-on information variables
addon_info = AddonInfo(
	# Internal add-on identifier
	addon_name="indianNumberSystem",

	# User-visible add-on name
	addon_summary=_("Indian Number System"),

	# Add-on description
	addon_description=_(
		"This add-on helps NVDA read numbers in Indian number formats and "
		"makes phone numbers, OTPs and other number-based information easier "
		"to understand. It provides four reading modes:\n\n"
		"Smart Indian: Keeps NVDA's normal reading for numbers with up to "
		"5 digits. Numbers with 6 to 12 digits are read using Indian grouping "
		"such as Lakh and Crore. Numbers longer than 12 digits are read digit "
		"by digit. It can also identify phone numbers and other identifiers.\n"
		"Context-aware reading: When enabled, words such as OTP, PIN, mobile "
		"or account number near a number help the add-on read that number "
		"digit by digit. You can edit the list of context words in settings.\n"
		"Excel reading: When enabled, the add-on checks the column heading "
		"in Excel. If the heading contains a word such as Mobile or Contact, "
		"the number in that column is read digit by digit.\n"
		"Full Indian: Reads numbers with 6 to 20 digits using Indian units, "
		"from Thousand, Lakh and Crore to Arab, Kharab, Neel, Padma, Shankh "
		"and Mahashankh. Numbers longer than 20 digits are read digit by digit.\n"
		"Digit / Identifier: Reads numbers digit by digit. Useful for phone "
		"numbers, OTPs, PINs and other identifiers.\n"
		"NVDA Default: Uses NVDA's original number reading without add-on "
		"conversion.\n\n"
		"Use the add-on settings to choose a mode and configure the available "
		"context, alphanumeric and Excel header options. You can change the "
		"reading mode using the shortcut listed under NVDA Input Gestures. "
		"The default shortcut is NVDA+Ctrl+Shift+F."
	),

	# Version
	addon_version="1.0.0",

	# What's new in this version
	addon_changelog=_(
		"Initial release of Indian Number System NVDA add-on. "
		"Includes Smart Indian, Full Indian, Digit / Identifier "
		"and NVDA Default reading modes, with context-aware "
		"and Excel column heading support."
	),

	# Author
	addon_author="Ramesh Patil <rameshpatil.rp019@gmail.com>",

	# Documentation/support URL
	addon_url="https://github.com/rameshpatil7721/indianNumberSystem-NVDA-Addon",

	# Source code repository URL
	addon_sourceURL="https://github.com/rameshpatil7721/indianNumberSystem-NVDA-Addon",

	# Documentation file name
	addon_docFileName="readme.html",

	# Earliest NVDA version currently declared compatible
	addon_minimumNVDAVersion="2026.1",

	# Latest NVDA version actually tested
	addon_lastTestedNVDAVersion="2026.3.2",

	# Stable release
	addon_updateChannel=None,

	# License
	addon_license="GPL v2",

	# License URL
	addon_licenseURL="https://www.gnu.org/licenses/gpl-2.0.html",
)

# Define the python files that are the sources of your add-on.
# You can either list every file (using ""/") as a path separator,
# or use glob expressions.
# For example to include all files with a ".py" extension from the "globalPlugins" dir of your add-on
# the list can be written as follows:
# pythonSources = ["addon/globalPlugins/*.py"]
# For more information on SCons Glob expressions please take a look at:
# https://scons.org/doc/production/HTML/scons-user/apd.html
pythonSources: list[str] = [
	"addon/globalPlugins/indianNumberSystem/*.py",
]

# Files that contain strings for translation. Usually your python sources
i18nSources: list[str] = pythonSources + ["buildVars.py"]

# Files that will be ignored when building the nvda-addon file
# Paths are relative to the addon directory, not to the root directory of your addon sources.
# You can either list every file (using ""/") as a path separator,
# or use glob expressions.
excludedFiles: list[str] = []

# Base language for the NVDA add-on
# If your add-on is written in a language other than english, modify this variable.
# For example, set baseLanguage to "es" if your add-on is primarily written in spanish.
# You must also edit .gitignore file to specify base language files to be ignored.
baseLanguage: str = "en"

# Markdown extensions for add-on documentation
# Most add-ons do not require additional Markdown extensions.
# If you need to add support for markup such as tables, fill out the below list.
# Extensions string must be of the form "markdown.extensions.extensionName"
# e.g. "markdown.extensions.tables" to add tables.
markdownExtensions: list[str] = [
    "markdown.extensions.tables",
]

# Custom braille translation tables
# If your add-on includes custom braille tables (most will not), fill out this dictionary.
# Each key is a dictionary named according to braille table file name,
# with keys inside recording the following attributes:
# displayName (name of the table shown to users and translatable),
# contracted (contracted (True) or uncontracted (False) braille code),
# output (shown in output table list),
# input (shown in input table list).
brailleTables: BrailleTables = {}

# Custom speech symbol dictionaries
# Symbol dictionary files reside in the locale folder, e.g. `locale\en`, and are named `symbols-<name>.dic`.
# If your add-on includes custom speech symbol dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not).
symbolDictionaries: SymbolDictionaries = {}

# Custom speech dictionaries (distinct from symbol dictionaries above)
# Speech dictionary files reside in the speechDicts folder and are named `name.dic`.
# If your add-on includes custom speech (pronunciation) dictionaries (most will not), fill out this dictionary.
# Each key is the name of the dictionary,
# with keys inside recording the following attributes:
# displayName (name of the speech dictionary shown to users and translatable),
# mandatory (True when always enabled, False when not).
speechDictionaries: SpeechDictionaries = {}
