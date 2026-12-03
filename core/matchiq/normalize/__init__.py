from .address import normalize_address
from .city import normalize_city
from .company import normalize_company
from .dob import normalize_dob
from .email import normalize_email
from .name import normalize_name, sorted_name
from .phone import normalize_phone
from .postcode import normalize_postcode

__all__ = [
    "normalize_address",
    "normalize_city",
    "normalize_company",
    "normalize_dob",
    "normalize_email",
    "normalize_name",
    "normalize_phone",
    "normalize_postcode",
    "sorted_name",
]
