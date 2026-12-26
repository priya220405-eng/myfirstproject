import phonenumbers
from phonenumbers import NumberParseException, PhoneNumberFormat


class InvalidMobileNumber(ValueError):
    """Raised when a value is not a valid US/NANP phone number."""


def normalize_us_mobile_number(value: str) -> str:
    try:
        number = phonenumbers.parse(value, "US")
    except NumberParseException as error:
        raise InvalidMobileNumber("Enter a valid US/NANP phone number.") from error
    if not phonenumbers.is_valid_number_for_region(number, "US"):
        raise InvalidMobileNumber("Enter a valid US/NANP phone number.")
    return phonenumbers.format_number(number, PhoneNumberFormat.E164)
