from django.db import migrations


SOFTWARE = [
    ("weather", "Weather app", "Open-Meteo / JavaScript",
     "Search for a city to see current conditions and a five-day forecast."),
    ("", "TOGX", "Travel planner / Vercel",
     "Plan a trip with friends, send private invitations and keep the group connected."),
    ("timer", "Focus timer", "JavaScript / Web Storage",
     "Set a study interval or take a short break. The countdown keeps time across page refreshes."),
    ("pixels", "Pixel studio", "Canvas / JavaScript",
     "Draw on a 16 × 16 grid, switch colours and export your artwork as a PNG."),
    ("tasks", "Task tracker", "JavaScript / Web Storage",
     "Plan tasks, tick them off and keep your list saved in this browser."),
    ("base", "Base converter", "JavaScript / BigInt",
     "Convert whole numbers between binary, octal, decimal and hexadecimal without rounding."),
]

ELECTRONICS = [
    ("station", "Weather station", "ESP32 / DHT22 simulation",
     "Adjust simulated temperature and humidity readings and log samples on a scrolling chart."),
    ("plane", "Plane simulator", "MPU6050 / 3D simulation",
     "Fly a virtual plane by changing simulated pitch and roll angles from an MPU6050."),
    ("resistor", "Resistor decoder", "Electronics / Colour codes",
     "Change four colour bands to calculate resistance and the range allowed by tolerance."),
    ("rgb", "RGB LED mixer", "LED / PWM simulation",
     "Mix three colour channels and see the duty cycle for each simulated LED."),
]


def seed(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    for position, demo in enumerate(("signal", "logic"), start=5):
        Project.objects.filter(demo=demo).update(category="electronics", position=position)
    for category, entries in [("software", SOFTWARE), ("electronics", ELECTRONICS)]:
        for position, (demo, title, technologies, summary) in enumerate(entries, start=1):
            website = "https://togx.vercel.app/" if title == "TOGX" else ""
            Project.objects.get_or_create(
                demo=demo, website=website, title=title,
                defaults=dict(technologies=technologies, summary=summary, category=category,
                              position=position, published=True),
            )


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0007_project_categories")]
    operations = [migrations.RunPython(seed)]
