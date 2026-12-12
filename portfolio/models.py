from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models

web_only = URLValidator(schemes=["https", "http"])


class Profile(models.Model):
    headline = models.CharField(max_length=200)
    about = models.TextField()
    skills = models.CharField(max_length=250)
    learning = models.CharField(max_length=250)
    highlights = models.CharField(max_length=250, help_text="Comma-separated skills for the scrolling strip.")
    github = models.URLField(validators=[web_only])
    linkedin = models.URLField(validators=[web_only])

    @classmethod
    def load(cls):
        """Return the stored profile or a safe unsaved fallback if none exists."""
        profile = cls.objects.first()
        if profile is not None:
            return profile
        return cls(
            headline="Full-stack web developer and ECE student.",
            about="",
            skills="",
            learning="",
            highlights="",
            github="https://github.com/",
            linkedin="https://www.linkedin.com/",
        )

    @property
    def topics(self):
        return [item.strip() for item in self.highlights.split(",") if item.strip()]

    def __str__(self):
        return "Chetan Balpande"


class PublishedItem(models.Model):
    position = models.PositiveSmallIntegerField(default=10)
    published = models.BooleanField(default=False)

    class Meta:
        abstract = True
        ordering = ["position", "pk"]


class Tool(PublishedItem):
    class Category(models.TextChoices):
        BOARD = "boards", "Boards"
        MODULE = "modules", "Sensors & displays"
        KIT = "kit", "Spark-E kit"
        SOFTWARE = "software", "Engineering tools"
        WEB = "web", "Web development"

    name = models.CharField(max_length=70)
    category = models.CharField(max_length=16, choices=Category)
    description = models.TextField(max_length=500)
    icon = models.CharField(max_length=16, blank=True, choices=[
        ("board", "Board"), ("wifi", "Wi-Fi"), ("chip", "Chip"),
        ("display", "Display"), ("infrared", "Infrared"), ("motion", "Motion"),
        ("thermo", "Temperature"), ("drop", "Humidity"), ("chart", "Chart"),
        ("cube", "3D model"), ("terminal", "Terminal"), ("code", "Markup"),
        ("layout", "Layout"), ("script", "Script"), ("layers", "Stack"),
        ("resistor", "Resistor"), ("capacitor", "Capacitor"), ("transistor", "Transistor"),
        ("diode", "Diode"), ("led", "LED"), ("touch", "Touch"), ("sound", "Sound"),
        ("axes", "Motion axes"), ("power", "Power"),
    ])

    class Meta(PublishedItem.Meta):
        verbose_name = "tool or component"
        verbose_name_plural = "tools and components"
        indexes = [models.Index(fields=["published", "position", "id"], name="tool_pub_pos_idx")]

    def __str__(self):
        return self.name


class Experience(PublishedItem):
    category = models.CharField(max_length=40)
    organization = models.CharField(max_length=140)
    role = models.CharField(max_length=140)
    description = models.TextField(max_length=900)

    class Meta(PublishedItem.Meta):
        indexes = [models.Index(fields=["published", "position", "id"], name="exp_pub_pos_idx")]

    def __str__(self):
        return self.organization


class Project(PublishedItem):
    class Category(models.TextChoices):
        SOFTWARE = "software", "Software"
        ELECTRONICS = "electronics", "Electronics"

    category = models.CharField(max_length=16, choices=Category, default=Category.SOFTWARE)
    title = models.CharField(max_length=90)
    summary = models.TextField(max_length=500)
    technologies = models.CharField(max_length=150)
    demo = models.CharField(
        max_length=12, blank=True,
        choices=[
            ("weather", "Weather app"), ("timer", "Focus timer"),
            ("tasks", "Task tracker"), ("pixels", "Pixel studio"),
            ("base", "Base converter"), ("station", "Weather station"),
            ("plane", "MPU6050 plane simulator"), ("resistor", "Resistor decoder"),
            ("rgb", "RGB LED mixer"), ("signal", "Signal lab"), ("logic", "Logic gates"),
        ],
        help_text="Optional built-in interactive demo.",
    )
    website = models.URLField(blank=True, validators=[web_only])
    repository = models.URLField(blank=True, validators=[web_only])

    class Meta(PublishedItem.Meta):
        indexes = [models.Index(fields=["published", "position", "id"], name="proj_pub_pos_idx")]

    @property
    def artwork(self):
        if self.website.rstrip("/") == "https://togx.vercel.app":
            return "togx"
        return self.demo or "web"

    def clean(self):
        if self.published and not (self.demo or self.website or self.repository):
            raise ValidationError("Choose a demo or add a project link before publishing.")

    def __str__(self):
        return self.title


class Message(models.Model):
    name = models.CharField(max_length=80)
    email = models.EmailField()
    message = models.TextField(max_length=3000)
    received = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-received"]
        indexes = [
            models.Index(fields=["-received"], name="msg_received_idx"),
            models.Index(fields=["read", "-received"], name="msg_read_rec_idx"),
        ]

    def clean_fields(self, exclude=None):
        excluded = set(exclude or ())
        if "name" not in excluded:
            self.name = (self.name or "").strip()
        if "message" not in excluded:
            self.message = (self.message or "").strip()
        super().clean_fields(exclude=excluded)

    def __str__(self):
        return f"Message from {self.name}"
