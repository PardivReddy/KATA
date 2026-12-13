"""Business errors shared across layers without depending on HTTP or SQLAlchemy."""


class DuplicateEmailError(Exception):
    """Signal that registration conflicts with an existing email address."""


class InvalidCredentialsError(Exception):
    """Signal that an email and password do not match a registered user."""


class InvalidGoogleCredentialError(Exception):
    """Signal that a Google credential is missing, invalid, or unverified."""


class GoogleAuthNotConfiguredError(Exception):
    """Signal that this deployment has no Google OAuth client configured."""


class DuplicateEventCodeError(Exception):
    """Signal that an event code is already in use."""


class EventNotFoundError(Exception):
    """Signal that an event being changed does not exist."""


class EventHasBookingsError(Exception):
    """Signal that an event cannot be deleted while bookings refer to it."""


class EventUnavailableError(Exception):
    """Signal that an event cannot accept the requested tickets."""


class BookingNotCancellableError(Exception):
    """Signal that a booking is not owned by the user or is no longer cancellable."""
