"""Exception hierarchy for the workshop package."""


class WorkshopError(Exception):
    """Base class for every error raised deliberately by the package."""


class ValidationError(WorkshopError):
    """An argument or record violates a business rule."""


class NotFoundError(WorkshopError):
    """A referenced record does not exist."""


class DuplicateError(WorkshopError):
    """A record with the same identifier already exists."""


class MoneyError(WorkshopError):
    """An amount, weight or ratio is not valid for money arithmetic."""


class PriceNotFoundError(WorkshopError):
    """No effective price exists for a product, quantity and date."""


class PromoError(WorkshopError):
    """A promotion code cannot be applied."""


class TaxError(WorkshopError):
    """A tax rate cannot be determined."""


class InsufficientStockError(WorkshopError):
    """Stock or reservations are too low for the requested movement."""


class InvalidStateError(WorkshopError):
    """The operation is not allowed in the record's current state."""


class QuoteExpiredError(WorkshopError):
    """The quote is past its validity date."""


class ReturnWindowError(WorkshopError):
    """The return was requested after the return window closed."""


class ShippingError(WorkshopError):
    """A shipment cannot be rated or packed."""


class SchemaError(WorkshopError):
    """A store file has an unsupported or malformed structure."""


class IntegrityError(WorkshopError):
    """The audit log failed its integrity check."""
