"""Business operations that change several rows at once.

Both functions run inside transaction.atomic(): either every change
succeeds together, or the database is rolled back and nothing changes.
"""
from django.db import IntegrityError, transaction

from .models import Event, Registration


class RegistrationError(Exception):
    """A rule was broken; the message is shown to the user."""


def register_student(event_id, student):
    """Register a student for an event and take one seat.

    Two writes that must happen together:
      1. INSERT a row into registration
      2. UPDATE event SET seats_left = seats_left - 1
    """
    with transaction.atomic():
        # SELECT ... FOR UPDATE locks the event row, so two people
        # registering at the same moment cannot both take the last seat.
        event = Event.objects.select_for_update().get(pk=event_id)

        if event.seats_left <= 0:
            raise RegistrationError("Sorry, this event is full.")
        if Registration.objects.filter(event=event, student=student).exists():
            raise RegistrationError(f"{student} is already registered for this event.")

        try:
            registration = Registration.objects.create(event=event, student=student)
        except IntegrityError:
            # UNIQUE (student_id, event_id) is the last line of defence.
            raise RegistrationError(f"{student} is already registered for this event.")

        event.seats_left -= 1
        event.save(update_fields=["seats_left"])
        return registration


def cancel_registration(registration_id):
    """Cancel a registration and give the seat back (DELETE + UPDATE together)."""
    with transaction.atomic():
        registration = Registration.objects.select_related("event").get(pk=registration_id)
        event = Event.objects.select_for_update().get(pk=registration.event_id)
        registration.delete()
        event.seats_left += 1
        event.save(update_fields=["seats_left"])
        return event
