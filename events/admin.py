from django.contrib import admin

from .models import Category, Event, Organization, Registration, Student, Venue

for model in (Category, Venue, Organization, Event, Student, Registration):
    admin.site.register(model)
