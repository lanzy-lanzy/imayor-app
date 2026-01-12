"""
Setup script to create initial data for iMayor
Run: python manage.py shell < setup_data.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'imayor.settings')
django.setup()

from core.models import User, Department, Barangay
from reports.models import IssueType

print("Creating Departments...")
departments = [
    {"name": "Public Works", "code": "DPWH", "description": "Roads, bridges, and infrastructure"},
    {"name": "Health Office", "code": "MHO", "description": "Health services and sanitation"},
    {"name": "Engineering", "code": "MEO", "description": "Building permits and construction"},
    {"name": "Environment", "code": "MENRO", "description": "Environmental concerns"},
    {"name": "Social Welfare", "code": "MSWDO", "description": "Social services and assistance"},
    {"name": "Agriculture", "code": "MAO", "description": "Agricultural support and services"},
    {"name": "Peace and Order", "code": "MPOC", "description": "Security and public safety"},
]

for dept_data in departments:
    dept, created = Department.objects.get_or_create(
        code=dept_data["code"],
        defaults=dept_data
    )
    print(f"  {'Created' if created else 'Exists'}: {dept.name}")

print("\nCreating Barangays...")
barangays = [
    {"name": "Poblacion", "code": "POB", "latitude": 7.8500, "longitude": 123.3500, "population": 5000},
    {"name": "Bagong Silang", "code": "BS", "latitude": 7.8520, "longitude": 123.3520, "population": 3000},
    {"name": "Dalisay", "code": "DAL", "latitude": 7.8480, "longitude": 123.3480, "population": 2500},
    {"name": "Dulian", "code": "DUL", "latitude": 7.8550, "longitude": 123.3550, "population": 2800},
    {"name": "Kinabalan", "code": "KIN", "latitude": 7.8450, "longitude": 123.3450, "population": 2200},
    {"name": "Lantawan", "code": "LAN", "latitude": 7.8600, "longitude": 123.3600, "population": 1800},
    {"name": "Lipawan", "code": "LIP", "latitude": 7.8400, "longitude": 123.3400, "population": 2100},
    {"name": "Mabuhay", "code": "MAB", "latitude": 7.8650, "longitude": 123.3650, "population": 1900},
    {"name": "Malinao", "code": "MAL", "latitude": 7.8350, "longitude": 123.3350, "population": 2400},
    {"name": "Miligan", "code": "MIL", "latitude": 7.8700, "longitude": 123.3700, "population": 1700},
    {"name": "Parasan", "code": "PAR", "latitude": 7.8300, "longitude": 123.3300, "population": 2000},
    {"name": "Sagucan", "code": "SAG", "latitude": 7.8750, "longitude": 123.3750, "population": 1600},
    {"name": "San Jose", "code": "SJ", "latitude": 7.8250, "longitude": 123.3250, "population": 2300},
    {"name": "San Juan", "code": "SJU", "latitude": 7.8800, "longitude": 123.3800, "population": 1500},
    {"name": "San Pedro", "code": "SP", "latitude": 7.8200, "longitude": 123.3200, "population": 2600},
]

for brgy_data in barangays:
    brgy, created = Barangay.objects.get_or_create(
        code=brgy_data["code"],
        defaults=brgy_data
    )
    print(f"  {'Created' if created else 'Exists'}: {brgy.name}")

print("\nCreating Issue Types...")
dpwh = Department.objects.get(code="DPWH")
mho = Department.objects.get(code="MHO")
menro = Department.objects.get(code="MENRO")
mpoc = Department.objects.get(code="MPOC")

issue_types = [
    {"name": "Road Damage", "code": "ROAD", "department": dpwh, "priority_weight": 3},
    {"name": "Street Light", "code": "LIGHT", "department": dpwh, "priority_weight": 2},
    {"name": "Drainage/Flooding", "code": "FLOOD", "department": dpwh, "priority_weight": 4},
    {"name": "Water Supply", "code": "WATER", "department": dpwh, "priority_weight": 4},
    {"name": "Garbage Collection", "code": "GARBAGE", "department": menro, "priority_weight": 3},
    {"name": "Illegal Dumping", "code": "DUMP", "department": menro, "priority_weight": 2},
    {"name": "Health Concern", "code": "HEALTH", "department": mho, "priority_weight": 4},
    {"name": "Sanitation Issue", "code": "SANIT", "department": mho, "priority_weight": 3},
    {"name": "Public Safety", "code": "SAFETY", "department": mpoc, "priority_weight": 5},
    {"name": "Noise Complaint", "code": "NOISE", "department": mpoc, "priority_weight": 1},
    {"name": "Other", "code": "OTHER", "department": None, "priority_weight": 1},
]

for issue_data in issue_types:
    issue, created = IssueType.objects.get_or_create(
        code=issue_data["code"],
        defaults=issue_data
    )
    print(f"  {'Created' if created else 'Exists'}: {issue.name}")

print("\nCreating Demo Users...")

# Create Mayor
mayor, created = User.objects.get_or_create(
    username="mayor",
    defaults={
        "email": "mayor@dumingag.gov.ph",
        "first_name": "Juan",
        "last_name": "Dela Cruz",
        "role": User.Role.MAYOR,
        "is_staff": True,
    }
)
if created:
    mayor.set_password("mayor123")
    mayor.save()
    print(f"  Created: Mayor (username: mayor, password: mayor123)")
else:
    print(f"  Exists: Mayor")

# Create Department Staff
for dept in Department.objects.all()[:3]:
    username = f"staff_{dept.code.lower()}"
    staff, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": f"{username}@dumingag.gov.ph",
            "first_name": dept.name.split()[0],
            "last_name": "Staff",
            "role": User.Role.DEPARTMENT,
            "department": dept,
        }
    )
    if created:
        staff.set_password("staff123")
        staff.save()
        print(f"  Created: {dept.name} Staff (username: {username}, password: staff123)")
    else:
        print(f"  Exists: {dept.name} Staff")

# Create Citizen
poblacion = Barangay.objects.get(code="POB")
citizen, created = User.objects.get_or_create(
    username="citizen",
    defaults={
        "email": "citizen@example.com",
        "first_name": "Maria",
        "last_name": "Santos",
        "role": User.Role.CITIZEN,
        "barangay": poblacion,
        "phone": "09171234567",
    }
)
if created:
    citizen.set_password("citizen123")
    citizen.save()
    print(f"  Created: Citizen (username: citizen, password: citizen123)")
else:
    print(f"  Exists: Citizen")

# Create Admin/Superuser
admin, created = User.objects.get_or_create(
    username="admin",
    defaults={
        "email": "admin@dumingag.gov.ph",
        "first_name": "System",
        "last_name": "Administrator",
        "role": User.Role.ADMIN,
        "is_staff": True,
        "is_superuser": True,
    }
)
if created:
    admin.set_password("admin123")
    admin.save()
    print(f"  Created: Admin (username: admin, password: admin123)")
else:
    print(f"  Exists: Admin")

print("\n" + "="*50)
print("Setup complete!")
print("="*50)
print("\nDemo Accounts:")
print("  Mayor:      username=mayor, password=mayor123")
print("  Dept Staff: username=staff_dpwh, password=staff123")
print("  Citizen:    username=citizen, password=citizen123")
print("  Admin:      username=admin, password=admin123")
print("\nRun the server with: python manage.py runserver")
