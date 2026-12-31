"""All visible text for the desktop app, in one dictionary per language."""

EN: dict[str, str] = {
    # app and common
    "app.title": "Rent Management",
    "common.retry": "Retry",
    "common.please_wait": "Please wait...",
    "common.loading": "Loading...",
    "common.saved": "Saved",
    "common.no_changes": "No changes to save",
    "common.value_unknown": "-",
    # startup
    "startup.checking": "Checking the server...",
    "startup.unreachable": "Cannot reach the server. Start the backend, then press Retry.",
    # setup
    "setup.heading": "Create owner account",
    "setup.username": "Username",
    "setup.username_hint": "3-30 characters: lower-case letters, digits or underscore",
    "setup.display_name": "Display name",
    "setup.password": "Password",
    "setup.confirm": "Confirm password",
    "setup.submit": "Create owner account",
    "setup.back_to_login": "Back to log in",
    "setup.error.username": "Username must be 3-30 lower-case letters, digits or underscore",
    "setup.error.display_name": "Enter a display name",
    "setup.error.password": "Password must be at least 8 characters",
    "setup.error.confirm": "Passwords do not match",
    # login
    "login.heading": "Log in",
    "login.username": "Username",
    "login.password": "Password",
    "login.submit": "Log in",
    # navigation and shell
    "nav.dashboard": "Dashboard",
    "nav.properties": "Properties",
    "nav.tenants": "Tenants",
    "nav.payments": "Payments",
    "nav.reports": "Reports",
    "nav.settings": "Settings",
    "nav.devices": "Devices",
    "nav.logout": "Log out",
    "shell.logged_in": "Logged in as {name}",
    "placeholder.dashboard": "Shows totals, dues and recent payments. Built in Phase 15.",
    "placeholder.properties": "Built in Phase 9.",
    "placeholder.tenants": "Built in Phase 9.",
    "placeholder.payments": "Built in Phase 11.",
    "placeholder.reports": "Built in Phase 15.",
    # devices
    "devices.heading": "Devices",
    "devices.subtitle": "Phones paired with this PC. Revoke a lost phone to block it.",
    "devices.empty": "No phones paired yet.",
    "devices.col.name": "Name",
    "devices.col.paired": "Paired",
    "devices.col.last_sync": "Last sync",
    "devices.col.status": "Status",
    "devices.status.active": "Active",
    "devices.status.revoked": "Revoked",
    "devices.last_sync.never": "Never",
    "devices.revoke": "Revoke",
    "devices.revoke.confirm_title": "Revoke this phone?",
    "devices.revoke.confirm_body": "This phone will no longer reach the server. You can pair it again later.",
    "devices.revoke.confirm_yes": "Revoke",
    "devices.revoke.confirm_no": "Cancel",
    "devices.revoked_ok": "Device revoked.",
    "devices.refresh": "Refresh",
    "devices.connect": "Connect phone",
    "devices.connect.title": "Connect phone",
    "devices.connect.instruction": "On the phone, open GharBhada, choose Pair with PC, and type this code.",
    "devices.connect.address": "PC address: {address}",
    "devices.connect.fingerprint": "Certificate fingerprint: {fingerprint}",
    "devices.connect.countdown": "Code expires in {time}",
    "devices.connect.expired": "Code expired. Close this window, then press Connect phone for a new code.",
    "devices.connect.close": "Close",
    # settings: general
    "settings.heading": "Settings",
    "settings.general": "General",
    "settings.due_day": "Default due day (BS)",
    "settings.remind_days": "Remind days before due",
    "settings.rate": "Electricity rate per unit",
    "settings.landlord_name": "Landlord name",
    "settings.landlord_address": "Landlord address",
    "settings.landlord_phone": "Landlord phone",
    "settings.backup_folder": "Backup folder",
    "settings.backup_folder_help": "Folder where automatic backups are saved.",
    "settings.backup_hour": "Backup hour (0-23)",
    "settings.allow_lan": "Allow phones on the same Wi-Fi to reach this PC. Turn on when pairing a phone.",
    "settings.save": "Save",
    "settings.error.int": "Enter a whole number from {low} to {high}.",
    "settings.error.rate": "Enter a number greater than 0 and at most 1000.",
    "settings.error.text": "Text is too long (maximum {limit} characters).",
    # settings: account
    "settings.account": "Account",
    "settings.change_password": "Change password",
    "settings.old_password": "Old password",
    "settings.new_password": "New password",
    "settings.confirm_password": "Confirm new password",
    "settings.change_submit": "Change password",
    "settings.password.changed": "Password changed. Other devices have been logged out.",
    "settings.password.error.old": "Enter your old password",
    "settings.password.error.new": "New password must be at least 8 characters",
    "settings.password.error.confirm": "New passwords do not match",
    # settings: about
    "settings.about": "About",
    "settings.about.version": "App version",
    "settings.about.api_url": "API base URL",
    "settings.about.api_version": "API version",
    "settings.about.schema_version": "Schema revision",
    "settings.about.api_status": "API status",
    "settings.about.username": "Username",
    "settings.about.display_name": "Display name",
    # errors by API code
    "error.INVALID_CREDENTIALS": "Wrong username or password",
    "error.USER_DISABLED": "This user is disabled",
    "error.RATE_LIMITED": "Too many attempts. Try again in {retry_after_seconds} seconds",
    "error.WEAK_PASSWORD": "Password must be at least 8 characters",
    "error.WRONG_PASSWORD": "Old password is incorrect",
    "error.SETUP_ALREADY_DONE": "The owner account already exists. Use Log in.",
    "error.SETUP_LOCAL_ONLY": "Owner setup is allowed from this PC only",
    "error.VALIDATION_ERROR": "Check the form fields and try again",
    "error.NOT_AUTHENTICATED": "You are not logged in. Log in again.",
    "error.SESSION_EXPIRED": "Your session expired. Log in again.",
    "error.USERNAME_TAKEN": "This username is already taken",
    "error.USER_NOT_FOUND": "User not found",
    "error.CANNOT_DISABLE_SELF": "You cannot disable your own account",
    "error.DEVICE_TOKEN_REQUIRED": "This device is not paired with the server",
    "error.DEVICE_REVOKED": "This device is no longer paired",
    "error.DEVICE_NOT_FOUND": "Device not found",
    "error.PAIRING_LOCAL_ONLY": "Pairing is allowed from this PC only",
    "error.NO_LAN_ADDRESS": "This PC is not on a Wi-Fi or LAN network. Connect it to the same Wi-Fi as the phone, then try again.",
    "error.UNKNOWN_SETTING": "Unknown setting: {key}",
    "error.INVALID_SETTING_VALUE": "Invalid value for {key}: {reason}",
    "error.INTERNAL_ERROR": "The server had an error. Try again.",
    "error.HTTP_ERROR": "The server refused the request",
    "error.BAD_RESPONSE": "The server sent an unexpected response",
    "error.UNKNOWN": "Something went wrong ({code})",
}


def _format(key: str, params: dict | None) -> str:
    text = EN.get(key, key)
    if not params:
        return text
    try:
        return text.format(**params)
    except (KeyError, IndexError):
        return text


def label(key: str, **params: object) -> str:
    return _format(key, params or None)


def error_message(code: str, params: dict | None = None) -> str:
    """Return the message for an API error code, filled with its params."""
    key = f"error.{code}"
    if key not in EN:
        key, params = "error.UNKNOWN", {"code": code}
    return _format(key, params)
