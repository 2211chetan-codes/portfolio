from django.db import migrations


ITEMS = [
    ("ESP32", "boards", "chip",
     "The ESP32 combines a microcontroller with Wi-Fi and Bluetooth. I like how one board can read a sensor, update a display and send the same reading to a dashboard."),
    ("ESP8266", "boards", "wifi",
     "This Wi-Fi microcontroller is a good fit for a small networked sensor. It can send temperature readings to ThingSpeak while using just a few input and output pins."),
    ("Arduino Uno", "boards", "board",
     "The Uno helps me connect code to a physical circuit. Its digital pins read on and off states, while its analog inputs measure changing voltages."),
    ("OLED display", "modules", "display",
     "Each pixel produces its own light, so an OLED screen needs no backlight. A small module can show a live reading, a unit and a trend line right beside the sensor."),
    ("IR sensor", "modules", "infrared",
     "A reflective infrared sensor shines invisible light and measures how much comes back. The difference between dark and light surfaces makes it useful for following a line."),
    ("PIR sensor", "modules", "motion",
     "A passive infrared sensor responds to changes in heat radiation across its field of view. It can register a person walking past, but someone sitting still may go unnoticed."),
    ("DHT11", "modules", "thermo",
     "The DHT11 reports temperature and relative humidity as digital values. It’s a simple way to see how conditions in a room change throughout the day."),
    ("DHT22", "modules", "drop",
     "The DHT22 covers a wider measurement range and offers better accuracy than the DHT11. That makes it useful when small changes in humidity matter."),
    ("ThingSpeak", "software", "chart",
     "ThingSpeak collects sensor readings in online channels. Plotting temperature and humidity against time makes it easier to spot patterns that a single reading would miss."),
    ("SOLIDWORKS", "software", "cube",
     "I use sketches and dimensions to think through a design in 3D. For an electronics enclosure, that means checking board clearance, mounting holes and access to the USB port."),
    ("RHEL 7", "software", "terminal",
     "Red Hat Enterprise Linux 7 is where I learned Linux fundamentals. I’m familiar with the shell, file permissions, package management and checking the status of services."),
    ("HTML", "web", "code",
     "HTML gives a page its structure. I use headings, navigation landmarks and labelled form fields so people can find their way around with a keyboard or screen reader."),
    ("CSS", "web", "layout",
     "CSS handles the layout, colour and motion of a page. I use flexible grids and responsive type to keep the same content readable on a phone and a desktop."),
    ("JavaScript", "web", "script",
     "JavaScript connects user input to what happens on screen. In the signal lab, moving a slider recalculates the waveform and redraws the graph immediately."),
    ("MERN stack", "web", "layers",
     "I’m familiar with how the four parts fit together. React renders the interface, Express runs on Node.js to handle requests, and MongoDB stores the application’s data."),
]


def seed(apps, schema_editor):
    Tool = apps.get_model("portfolio", "Tool")
    Tool.objects.bulk_create([
        Tool(name=name, category=category, icon=icon, description=description,
             position=index, published=True)
        for index, (name, category, icon, description) in enumerate(ITEMS, start=1)
    ])


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0003_tool")]
    operations = [migrations.RunPython(seed)]
