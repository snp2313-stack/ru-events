"""RU Events data model: 6 related tables.

Category, Venue, Organization  (lookup tables)
Event                          (core record: full CRUD)
Student                        (people who attend)
Registration                   (many-to-many between Student and Event)
"""
from django.db import models
from django.db.models import F, Q


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        db_table = "category"
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Venue(models.Model):
    name = models.CharField(max_length=100)
    campus = models.CharField(max_length=30)
    room_capacity = models.PositiveIntegerField()

    class Meta:
        db_table = "venue"
        ordering = ["campus", "name"]
        constraints = [
            models.UniqueConstraint(fields=["name", "campus"], name="uq_venue_name_campus"),
            models.CheckConstraint(condition=Q(room_capacity__gt=0), name="ck_venue_capacity_positive"),
        ]

    def __str__(self):
        return f"{self.name} ({self.campus})"


class Organization(models.Model):
    name = models.CharField(max_length=100, unique=True)
    contact_email = models.EmailField(unique=True)

    class Meta:
        db_table = "organization"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Event(models.Model):
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="events")
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="events")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="events")
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    seats_left = models.PositiveIntegerField()

    class Meta:
        db_table = "event"
        ordering = ["start_time"]
        constraints = [
            models.CheckConstraint(condition=Q(capacity__gt=0), name="ck_event_capacity_positive"),
            models.CheckConstraint(
                condition=Q(seats_left__gte=0) & Q(seats_left__lte=F("capacity")),
                name="ck_event_seats_between_0_and_capacity",
            ),
            models.CheckConstraint(condition=Q(end_time__gt=F("start_time")), name="ck_event_ends_after_start"),
        ]
        indexes = [models.Index(fields=["start_time"], name="ix_event_start_time")]

    def __str__(self):
        return self.title

    @property
    def registered_count(self):
        return self.capacity - self.seats_left


class Student(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    major = models.CharField(max_length=60)
    class_year = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "student"
        ordering = ["last_name", "first_name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(class_year__gte=2020) & Q(class_year__lte=2035),
                name="ck_student_class_year_range",
            ),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Registration(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="registrations")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "registration"
        ordering = ["-registered_at"]
        constraints = [
            # A student can register for the same event only once.
            models.UniqueConstraint(fields=["student", "event"], name="uq_registration_student_event"),
        ]

    def __str__(self):
        return f"{self.student} -> {self.event}"
