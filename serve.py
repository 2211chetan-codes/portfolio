"""Start the site locally. All application state lives outside the source tree."""
import os
import socket
import sys
import webbrowser

import django
from django.core.management import call_command
from waitress import serve

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portfolio.settings")
django.setup()

if __name__ == "__main__":
    from django.contrib.auth import get_user_model

    call_command("migrate", interactive=False, verbosity=0)
    if "--owner" in sys.argv:
        # Password input is handled locally by Django, never by the public website.
        if get_user_model().objects.filter(username="chetan").exists():
            call_command("changepassword", "chetan")
        else:
            call_command("createsuperuser", username="chetan", email="")
        print("Sign in at http://127.0.0.1:5173/admin/ as chetan")
    else:
        if "--open" in sys.argv:
            with socket.socket() as probe:
                probe.settimeout(1)
                if probe.connect_ex(("127.0.0.1", 5173)) == 0:
                    print("The local port is already in use. Opening the running site.")
                    webbrowser.open("http://127.0.0.1:5173/")
                    sys.exit(0)
        call_command("collectstatic", interactive=False, verbosity=0)
        from portfolio.wsgi import application
        print("Portfolio at http://127.0.0.1:5173/  |  Ctrl+C to stop", flush=True)
        if "--open" in sys.argv:
            from threading import Timer
            Timer(1.0, webbrowser.open, args=["http://127.0.0.1:5173/"]).start()
        serve(application, host="127.0.0.1", port=5173, max_request_body_size=262144, ident="")
