"""python manage.py seed  -> loads demo data (only if the database is empty).
python manage.py seed --reset -> wipes and reloads."""
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand
from django.db import transaction

from events.models import Category, Event, Organization, Registration, Student, Venue

TZ = ZoneInfo("America/New_York")

CATEGORIES = ["Academic", "Career", "Social", "Sports & Fitness", "Arts & Culture", "Volunteering", "Tech"]

VENUES = [
    ("Livingston Student Center, Room 202", "Livingston", 80),
    ("Busch Student Center, Multipurpose Room", "Busch", 250),
    ("College Avenue Student Center, Room 411", "College Ave", 60),
    ("Cook Student Center, Lounge", "Cook/Douglass", 120),
    ("Douglass Student Center, Trayes Hall", "Cook/Douglass", 200),
    ("Business School, Room 1095", "Livingston", 150),
    ("Hill Center, Room 114", "Busch", 100),
    ("Werblin Recreation Center, Court 2", "Busch", 60),
    ("Alexander Library, Room 413", "College Ave", 40),
    ("Zimmerli Art Museum, Main Gallery", "College Ave", 90),
]

ORGS = [
    ("Business Analytics Society", "bas@ruevents.example"),
    ("Data Science Club", "dsc@ruevents.example"),
    ("Women in Business", "wib@ruevents.example"),
    ("Outdoor Adventure Club", "outdoors@ruevents.example"),
    ("Habitat for Humanity Chapter", "habitat@ruevents.example"),
    ("Indian Students Association", "isa@ruevents.example"),
    ("Film Society", "film@ruevents.example"),
    ("Entrepreneurship Club", "eclub@ruevents.example"),
    ("Chess Club", "chess@ruevents.example"),
    ("Hackathon Committee", "hack@ruevents.example"),
]

# (title, category, org index, preferred venue index, capacity, description)
EVENTS = [
    ("Intro to SQL Workshop", "Tech", 1, 6, 60, "Hands-on SELECT, JOIN and GROUP BY with a real dataset. Bring a laptop."),
    ("Tableau Dashboards 101", "Academic", 0, 5, 80, "Build your first interactive dashboard in an hour."),
    ("Resume Review Night", "Career", 2, 2, 40, "Upperclassmen and alumni review your resume one-on-one."),
    ("Mock Case Interviews", "Career", 0, 5, 50, "Practice consulting case interviews in small groups."),
    ("Winter Hackathon Kickoff", "Tech", 9, 1, 200, "Form teams, hear the challenges, grab dinner."),
    ("Python for Data Analysis", "Tech", 1, 6, 70, "pandas, cleaning messy data and quick charts."),
    ("Startup Pitch Practice", "Career", 7, 5, 90, "Pitch your idea in 3 minutes and get feedback from founders."),
    ("Diwali Night Celebration", "Arts & Culture", 5, 4, 200, "Food, music and dance performances."),
    ("Movie Night: Classic Thrillers", "Social", 6, 3, 100, "Double feature with free popcorn."),
    ("Indie Film Screening and Q&A", "Arts & Culture", 6, 9, 80, "Student-made short films followed by a director Q&A."),
    ("Saturday Morning Hike", "Sports & Fitness", 3, 3, 30, "Carpool to a nearby state park trail. Beginners welcome."),
    ("Rock Climbing Intro", "Sports & Fitness", 3, 7, 25, "Learn belaying basics with certified instructors."),
    ("Build Day: Habitat Site", "Volunteering", 4, 3, 30, "Spend a day helping build affordable housing."),
    ("Food Pantry Volunteer Shift", "Volunteering", 4, 0, 20, "Sort and pack donations at the campus pantry."),
    ("Chess Blitz Tournament", "Social", 8, 8, 32, "Five-minute games, Swiss format, prizes for top three."),
    ("Chess for Beginners", "Academic", 8, 8, 24, "Openings, tactics and a friendly game."),
    ("Women in Leadership Panel", "Career", 2, 4, 150, "Executives share how they built their careers."),
    ("Networking Mixer with Alumni", "Career", 0, 1, 180, "Meet alumni working in analytics, finance and consulting."),
    ("Excel Power User Workshop", "Academic", 0, 5, 60, "Pivot tables, XLOOKUP and Power Query."),
    ("Machine Learning Study Group", "Academic", 1, 8, 30, "Weekly study session for intro ML courses."),
    ("Garba Night", "Arts & Culture", 5, 4, 180, "Traditional dance night. No experience needed."),
    ("Board Game Social", "Social", 8, 0, 50, "Settlers, Codenames and more. Snacks provided."),
    ("Yoga on the Lawn", "Sports & Fitness", 3, 3, 40, "Relaxing yoga session before finals."),
    ("3v3 Basketball Tournament", "Sports & Fitness", 3, 7, 48, "Sign up as a solo player; teams are drawn on the day."),
    ("Founder Fireside Chat", "Career", 7, 5, 120, "A local founder talks about building a company after college."),
    ("Hackathon Demo Day", "Tech", 9, 1, 220, "Teams present what they built in 24 hours."),
    ("Git and GitHub Crash Course", "Tech", 9, 6, 60, "Branches, pull requests and not losing your work."),
    ("Finals Study Hall", "Academic", 2, 8, 40, "Quiet study space with coffee and tutors."),
    ("Art Museum After Hours", "Arts & Culture", 6, 9, 90, "Late-night gallery tour and sketching."),
    ("Holiday Toy Drive Wrap Party", "Volunteering", 4, 4, 60, "Wrap donated toys for local families."),
    ("Spring Career Fair Prep", "Career", 2, 5, 120, "How to work a career fair: elevator pitch practice."),
    ("SQL Murder Mystery Night", "Social", 1, 6, 60, "Solve a mystery using only SQL queries. Teams of three."),
    ("Product Management 101", "Career", 7, 2, 50, "What PMs do and how to break into the role."),
    ("Data Viz Competition Info Session", "Tech", 1, 6, 80, "Rules and datasets for the spring data viz competition."),
    ("Lunar New Year Festival", "Arts & Culture", 5, 4, 200, "Lantern making, food and performances."),
    ("Ultimate Frisbee Pickup", "Sports & Fitness", 3, 7, 30, "Casual pickup game, all levels."),
    ("Trivia Night", "Social", 6, 0, 80, "Teams of up to six. Winners get gift cards."),
    ("Beach Cleanup Trip", "Volunteering", 4, 3, 35, "Bus to the shore for a morning cleanup."),
    ("Power BI Bootcamp", "Academic", 0, 5, 70, "Model data and build a report in Power BI."),
    ("Speed Networking for Freshmen", "Career", 2, 2, 50, "Meet upperclassmen mentors in five-minute rounds."),
]

FIRST = ["Aarav", "Maya", "Liam", "Sofia", "Ethan", "Priya", "Noah", "Isabella", "Lucas", "Ava", "Arjun", "Emma",
         "Daniel", "Mia", "Kevin", "Chloe", "Ryan", "Zara", "Jason", "Grace", "Omar", "Leah", "Nikhil", "Hannah",
         "Marcus", "Olivia", "Dev", "Natalie", "Carlos", "Aisha"]
LAST = ["Shah", "Nguyen", "Smith", "Garcia", "Kim", "Patel", "Johnson", "Rossi", "Chen", "Brown", "Mehta", "Lopez",
        "Wang", "Davis", "Okafor", "Cohen", "Reyes", "Ali", "Murphy", "Park"]
MAJORS = ["Business Analytics", "Computer Science", "Finance", "Marketing", "Biology", "Economics",
          "Information Technology", "Psychology", "Supply Chain Management", "Mathematics"]


class Command(BaseCommand):
    help = "Load demo data for RU Events"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing data first")

    @transaction.atomic
    def handle(self, *args, **opts):
        if opts["reset"]:
            for m in (Registration, Event, Student, Organization, Venue, Category):
                m.objects.all().delete()
        if Event.objects.exists():
            self.stdout.write("Data already present; skipping (use --reset to reload).")
            return

        rng = random.Random(42)
        cats = {name: Category.objects.create(name=name) for name in CATEGORIES}
        venues = [Venue.objects.create(name=n, campus=c, room_capacity=cap) for n, c, cap in VENUES]
        orgs = [Organization.objects.create(name=n, contact_email=e) for n, e in ORGS]

        students, used = [], set()
        while len(students) < 60:
            f, l = rng.choice(FIRST), rng.choice(LAST)
            if (f, l) in used:
                continue
            used.add((f, l))
            students.append(Student.objects.create(
                first_name=f, last_name=l,
                email=f"{f.lower()}.{l.lower()}@scarletmail.example",
                major=rng.choice(MAJORS), class_year=rng.choice([2027, 2027, 2028, 2028, 2029, 2030]),
            ))

        base = datetime(2026, 11, 2, tzinfo=TZ)
        events = []
        for i, (title, cat, org_i, venue_i, cap, desc) in enumerate(EVENTS):
            day = base + timedelta(days=int(i * 2.6) + rng.randint(0, 1))
            start = day.replace(hour=rng.choice([12, 15, 17, 18, 19]), minute=rng.choice([0, 30]))
            venue = venues[venue_i]
            cap = min(cap, venue.room_capacity)
            events.append(Event.objects.create(
                title=title, description=desc, organization=orgs[org_i], venue=venue, category=cats[cat],
                start_time=start, end_time=start + timedelta(hours=rng.choice([1, 2, 2, 3])),
                capacity=cap, seats_left=cap,
            ))

        for e in events:
            n = min(e.capacity, rng.randint(3, 22))
            if e.capacity <= 25:
                n = e.capacity  # a few small events are full, to demo "Full"
            for s in rng.sample(students, min(n, len(students))):
                Registration.objects.create(student=s, event=e)
            e.seats_left = e.capacity - n
            e.save(update_fields=["seats_left"])

        self.stdout.write(self.style.SUCCESS(
            f"Loaded {len(events)} events, {len(students)} students, {Registration.objects.count()} registrations."
        ))
