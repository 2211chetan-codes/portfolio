release: python manage.py migrate --noinput && python manage.py collectstatic --noinput
web: waitress-serve --listen=0.0.0.0:$PORT --ident= --max-request-body-size=262144 portfolio.wsgi:application
