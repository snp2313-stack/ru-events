from datetime import timedelta

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Event, Registration, Student
from .services import RegistrationError, register_student


class RUEventsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)

    def test_all_pages_load(self):
        e = Event.objects.first()
        s = Student.objects.first()
        for url in ["/", "/?show=all&q=sql", "/events/new/", f"/events/{e.pk}/", f"/events/{e.pk}/edit/",
                    f"/events/{e.pk}/delete/", "/students/", f"/students/{s.pk}/", "/organizations/", "/dashboard/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_register_takes_a_seat(self):
        e = Event.objects.filter(seats_left__gt=0).first()
        s = Student.objects.exclude(registrations__event=e).first()
        before = e.seats_left
        self.client.post(reverse("event_register", args=[e.pk]), {"student": s.pk})
        e.refresh_from_db()
        self.assertEqual(e.seats_left, before - 1)
        self.assertTrue(Registration.objects.filter(event=e, student=s).exists())

    def test_full_event_rejects_and_changes_nothing(self):
        e = Event.objects.filter(seats_left=0).first()
        s = Student.objects.exclude(registrations__event=e).first()
        count = Registration.objects.count()
        with self.assertRaises(RegistrationError):
            register_student(e.pk, s)
        self.assertEqual(Registration.objects.count(), count)

    def test_duplicate_registration_shows_message(self):
        r = Registration.objects.select_related("event").filter(event__seats_left__gt=0).first()
        resp = self.client.post(reverse("event_register", args=[r.event_id]), {"student": r.student_id}, follow=True)
        self.assertContains(resp, "already registered")

    def test_cancel_returns_seat(self):
        r = Registration.objects.first()
        before = r.event.seats_left
        self.client.post(reverse("registration_cancel", args=[r.pk]))
        self.assertEqual(Event.objects.get(pk=r.event_id).seats_left, before + 1)

    def _event_data(self, **overrides):
        e = Event.objects.first()
        start = timezone.now() + timedelta(days=10)
        data = {"title": "Test Event", "description": "x", "organization": e.organization_id,
                "category": e.category_id, "venue": e.venue_id,
                "start_time": start.strftime("%Y-%m-%dT%H:%M"),
                "end_time": (start + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"), "capacity": 10}
        data.update(overrides)
        return data

    def test_create_update_delete(self):
        resp = self.client.post(reverse("event_create"), self._event_data())
        e = Event.objects.get(title="Test Event")
        self.assertEqual(e.seats_left, 10)
        self.client.post(reverse("event_update", args=[e.pk]), self._event_data(title="Renamed", capacity=12))
        e.refresh_from_db()
        self.assertEqual((e.title, e.capacity, e.seats_left), ("Renamed", 12, 12))
        self.client.post(reverse("event_delete", args=[e.pk]))
        self.assertFalse(Event.objects.filter(pk=e.pk).exists())

    def test_validation_messages_not_crash(self):
        resp = self.client.post(reverse("event_create"), self._event_data(capacity=0))
        self.assertContains(resp, "Capacity must be at least 1")
        d = self._event_data()
        d["end_time"] = d["start_time"]
        self.assertContains(self.client.post(reverse("event_create"), d), "must end after it starts")
        self.assertContains(self.client.post(reverse("event_create"), self._event_data(capacity=100000)), "only holds")

    def test_capacity_below_registered_rejected(self):
        e = Event.objects.filter(seats_left=0).first()
        d = self._event_data(capacity=1)
        d.update(organization=e.organization_id, category=e.category_id, venue=e.venue_id)
        self.assertContains(self.client.post(reverse("event_update", args=[e.pk]), d), "already registered")

    def test_database_check_constraint(self):
        e = Event.objects.first()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Event.objects.filter(pk=e.pk).update(capacity=0)
