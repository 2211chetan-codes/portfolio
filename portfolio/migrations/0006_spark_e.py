from django.db import migrations

# The two additional sensors are separate from the Spark-E bill of materials.
SENSORS = [
    ("NTC thermistor", "thermo",
     "An NTC thermistor’s resistance falls as it warms up. A voltage divider converts that change into a voltage a microcontroller can read."),
    ("MPU6050", "axes",
     "This motion sensor combines a three-axis accelerometer with a three-axis gyroscope. Together, the readings help estimate how a board tilts and rotates."),
]

# Selected core components from https://roboticsir.com/store/documents/spark-e/catalogue
KIT = [
    ("Resistors", "resistor",
     "Resistors limit current and divide voltage. The Spark-E set spans 100 Ω to 330 kΩ, so I can compare how different values affect a circuit."),
    ("470 µF capacitor", "capacitor",
     "This polarised electrolytic capacitor stores charge. It can smooth slower voltage fluctuations in a power supply."),
    ("104 ceramic capacitor", "capacitor",
     "The marking 104 stands for 100 nF. This small, non-polarised capacitor helps filter high-frequency noise near a chip."),
    ("BC547", "transistor",
     "The BC547 is a small-signal NPN transistor. A small change in base current can control a larger change in collector current, which makes it useful for amplification."),
    ("2N2222A", "transistor",
     "This NPN transistor can act as an electronic switch. A control signal at its base can switch a load such as an LED or a buzzer."),
    ("IRFZ44N MOSFET", "transistor",
     "This N-channel power MOSFET controls current with a gate voltage. Its gate threshold tells me when conduction begins, not when the device is fully on."),
    ("LM7805", "power",
     "This fixed linear regulator produces a steady 5 V from a higher DC voltage. It’s a useful example of how a circuit maintains a consistent supply."),
    ("LM7812", "power",
     "The LM7812 provides a regulated 12 V output. Like other linear regulators, it dissipates excess power as heat."),
    ("PS817 optocoupler", "chip",
     "An internal LED shines onto a phototransistor. That light carries a signal across an isolation barrier between two circuits."),
    ("1N4007 diode", "diode",
     "This silicon rectifier conducts mainly in one direction. A simple rectifier circuit shows how it turns alternating current into a pulsating DC output."),
    ("Zener diode", "diode",
     "A Zener diode can maintain a nearly constant voltage in reverse breakdown. That property makes it useful as a voltage reference."),
    ("LEDs & RGB LEDs", "led",
     "A single LED gives a quick visual indication of a circuit’s state. An RGB LED combines red, green and blue light to produce different colours."),
    ("IR emitter & receiver", "infrared",
     "The emitter sends infrared light and the receiver responds to a matching signal. A remote control is a familiar example of this optical link."),
    ("TTP223 touch sensor", "touch",
     "The TTP223 detects a change in capacitance when a finger approaches its pad. It converts that change into a digital signal."),
    ("Piezo buzzer", "sound",
     "A piezoelectric element vibrates to produce sound. A short beep can confirm a button press without requiring a display."),
    ("TP4056 charger", "power",
     "The TP4056 manages charging for a single lithium-ion cell. Its charging cycle illustrates the transition from constant current to constant voltage."),
]


def seed(apps, schema_editor):
    Tool = apps.get_model("portfolio", "Tool")
    for category, entries in [("modules", SENSORS), ("kit", KIT)]:
        Tool.objects.bulk_create([
            Tool(name=name, category=category, icon=icon, description=description,
                 position=index, published=True)
            for index, (name, icon, description) in enumerate(entries, start=9)
        ])


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0005_component_categories")]
    operations = [migrations.RunPython(seed)]
