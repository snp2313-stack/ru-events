from django import forms

from .models import Event, Student


class EventForm(forms.ModelForm):
    """Create / edit an event.

    The form checks the input and shows friendly messages; the CHECK
    constraints in the database are the last line of protection.
    """

    class Meta:
        model = Event
        fields = ["title", "description", "organization", "category", "venue",
                  "start_time", "end_time", "capacity"]
        widgets = {
            "start_time": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "end_time": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    capacity = forms.IntegerField(
        min_value=None,  # we check it ourselves for a clearer message
        help_text="How many students can register.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css

    def clean_capacity(self):
        capacity = self.cleaned_data["capacity"]
        if capacity is None or capacity <= 0:
            raise forms.ValidationError("Capacity must be at least 1.")
        if self.instance.pk:
            already = self.instance.registered_count
            if capacity < already:
                raise forms.ValidationError(
                    f"{already} students are already registered, so capacity cannot be lower than {already}."
                )
        return capacity

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_time"), cleaned.get("end_time")
        venue, capacity = cleaned.get("venue"), cleaned.get("capacity")
        if start and end and end <= start:
            self.add_error("end_time", "The event must end after it starts.")
        if venue and capacity and capacity > venue.room_capacity:
            self.add_error(
                "capacity",
                f"{venue.name} only holds {venue.room_capacity} people. Lower the capacity or choose a bigger venue.",
            )
        return cleaned

    def save(self, commit=True):
        event = super().save(commit=False)
        # seats_left is derived: capacity minus students already registered.
        registered = self.instance.registrations.count() if self.instance.pk else 0
        event.seats_left = event.capacity - registered
        if commit:
            event.save()
        return event


class RegisterForm(forms.Form):
    student = forms.ModelChoiceField(
        queryset=Student.objects.all(),
        empty_label="Choose a student…",
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"required": "Please choose a student to register."},
    )
