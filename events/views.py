from django.contrib import messages
from django.db.models import Avg, Count, F, FloatField, Q, Sum
from django.db.models.functions import Cast, TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import EventForm, RegisterForm
from .models import Category, Event, Organization, Registration, Student
from .services import RegistrationError, cancel_registration, register_student


# ---------- READ ----------

def event_list(request):
    """Home page: upcoming events, with search and category filter."""
    events = Event.objects.select_related("organization", "venue", "category")
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    show = request.GET.get("show", "upcoming")

    if q:
        events = events.filter(Q(title__icontains=q) | Q(organization__name__icontains=q))
    if category:
        events = events.filter(category_id=category)
    if show == "upcoming":
        events = events.filter(start_time__gte=timezone.now())

    return render(request, "events/event_list.html", {
        "events": events,
        "categories": Category.objects.all(),
        "q": q, "category": category, "show": show,
    })


def event_detail(request, pk):
    """Multi-table page: event + organization + venue + category + registered students."""
    event = get_object_or_404(
        Event.objects.select_related("organization", "venue", "category"), pk=pk
    )
    registrations = event.registrations.select_related("student").order_by("student__last_name")
    return render(request, "events/event_detail.html", {
        "event": event,
        "registrations": registrations,
        "form": RegisterForm(),
    })


# ---------- CREATE / UPDATE / DELETE (core record: Event) ----------

def event_create(request):
    form = EventForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        event = form.save()
        messages.success(request, f"Created “{event.title}”.")
        return redirect("event_detail", pk=event.pk)
    return render(request, "events/event_form.html", {"form": form, "mode": "Create"})


def event_update(request, pk):
    event = get_object_or_404(Event, pk=pk)
    form = EventForm(request.POST or None, instance=event)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Saved changes to “{event.title}”.")
        return redirect("event_detail", pk=event.pk)
    return render(request, "events/event_form.html", {"form": form, "mode": "Edit", "event": event})


def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if request.method == "POST":
        title = event.title
        event.delete()  # registrations are removed too (ON DELETE CASCADE)
        messages.success(request, f"Deleted “{title}”.")
        return redirect("event_list")
    return render(request, "events/event_confirm_delete.html", {"event": event})


# ---------- TRANSACTION ----------

def event_register(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if request.method != "POST":
        return redirect("event_detail", pk=pk)
    form = RegisterForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please choose a student to register.")
        return redirect("event_detail", pk=pk)
    student = form.cleaned_data["student"]
    try:
        register_student(event.pk, student)
        messages.success(request, f"{student} is registered. One seat taken.")
    except RegistrationError as exc:
        messages.error(request, str(exc))
    return redirect("event_detail", pk=pk)


def registration_cancel(request, pk):
    registration = get_object_or_404(Registration.objects.select_related("student"), pk=pk)
    event_id = registration.event_id
    if request.method == "POST":
        name = str(registration.student)
        cancel_registration(registration.pk)
        messages.success(request, f"Cancelled {name}'s registration. Seat released.")
    return redirect("event_detail", pk=event_id)


# ---------- OTHER PAGES ----------

def student_list(request):
    students = Student.objects.annotate(num_events=Count("registrations")).order_by("last_name")
    return render(request, "events/student_list.html", {"students": students})


def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    registrations = student.registrations.select_related("event", "event__venue").order_by("event__start_time")
    return render(request, "events/student_detail.html", {"student": student, "registrations": registrations})


def organization_list(request):
    orgs = Organization.objects.annotate(
        num_events=Count("events", distinct=True),
        num_registrations=Count("events__registrations"),
    ).order_by("-num_registrations")
    return render(request, "events/organization_list.html", {"orgs": orgs})


def dashboard(request):
    """Totals, counts and averages computed with GROUP BY."""
    totals = {
        "events": Event.objects.count(),
        "students": Student.objects.count(),
        "registrations": Registration.objects.count(),
        "organizations": Organization.objects.count(),
    }

    fill = Cast(F("capacity") - F("seats_left"), FloatField()) * 100.0 / Cast(F("capacity"), FloatField())

    by_category = (
        Category.objects.annotate(
            num_events=Count("events", distinct=True),
            num_registrations=Count("events__registrations"),
        )
        .order_by("-num_registrations")
    )
    fill_by_category = {
        row["category__name"]: row["avg_fill"]
        for row in Event.objects.values("category__name").annotate(avg_fill=Avg(fill))
    }
    category_rows = [
        {"name": c.name, "events": c.num_events, "registrations": c.num_registrations,
         "avg_fill": fill_by_category.get(c.name) or 0}
        for c in by_category
    ]

    by_campus = (
        Event.objects.values("venue__campus")
        .annotate(num_events=Count("id"), seats=Sum("capacity"), taken=Sum(F("capacity") - F("seats_left")))
        .order_by("-num_events")
    )

    by_month = (
        Event.objects.annotate(month=TruncMonth("start_time"))
        .values("month")
        .annotate(num_events=Count("id"), registrations=Sum(F("capacity") - F("seats_left")))
        .order_by("month")
    )

    top_events = (
        Event.objects.select_related("organization")
        .annotate(num_registrations=Count("registrations"))
        .order_by("-num_registrations", "title")[:5]
    )

    by_major = (
        Student.objects.values("major")
        .annotate(num_students=Count("id", distinct=True), num_registrations=Count("registrations"))
        .order_by("-num_registrations")[:6]
    )

    max_cat = max([r["registrations"] for r in category_rows] or [1]) or 1
    return render(request, "events/dashboard.html", {
        "totals": totals,
        "category_rows": category_rows,
        "max_cat": max_cat,
        "by_campus": by_campus,
        "by_month": by_month,
        "top_events": top_events,
        "by_major": by_major,
    })
