from django.db import migrations


def initial_content(apps, schema_editor):
    Profile = apps.get_model("portfolio", "Profile")
    Experience = apps.get_model("portfolio", "Experience")
    Project = apps.get_model("portfolio", "Project")
    Profile.objects.create(
        pk=1,
        headline="First-year ECE student at Ramdeobaba University, Nagpur. I build full-stack web apps with Python and explore AI/ML and VLSI.",
        about="My first real coding lessons came from debugging small web projects. I’d change one thing, run the code, and trace what happened next.\n\nNow I’m bringing that curiosity to electronics. I want to understand how code runs on a chip and how a machine learning model can make sense of a signal.",
        skills="Full-stack web development, Python, Red Hat Enterprise Linux (RHEL)",
        learning="AI and machine learning, VLSI design, embedded systems",
        highlights="Full-Stack Development, Python, RHEL, AI/ML, VLSI, Electronics",
        github="https://github.com/2211chetan-codes",
        linkedin="https://www.linkedin.com/in/chetan-balpande-7525483b0",
    )
    Experience.objects.bulk_create([
        Experience(
            position=1, published=True, category="Education",
            organization="Ramdeobaba University",
            role="B.Tech in Electronics and Communication Engineering",
            description="First-year student in Nagpur, working toward graduation in 2030. I’m especially interested in how software interacts with hardware.",
        ),
        Experience(
            position=2, published=True, category="Volunteering",
            organization="Art of Living", role="Volunteer",
            description="I took part in personal development activities and practised communicating clearly, working in a team and managing stress.",
        ),
        Experience(
            position=3, published=True, category="Internship",
            organization="Codelancer Cyber Security and Forensics", role="Student Intern",
            description="This is where I started coding. I learned full-stack web development, Python and RHEL from scratch by building mini projects and debugging real code.",
        ),
    ])
    Project.objects.bulk_create([
        Project(
            title="Signal lab", position=1, published=True, demo="signal",
            technologies="JavaScript / SVG",
            summary="Shape a signal in real time. Compare sine, square and triangle waves across one second.",
        ),
        Project(
            title="Logic gates", position=2, published=True, demo="logic",
            technologies="Digital electronics / JavaScript",
            summary="Flip two binary inputs and watch a logic gate respond. Follow each combination in the truth table.",
        ),
    ])


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0001_initial")]
    operations = [migrations.RunPython(initial_content)]
