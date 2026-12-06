#!/usr/bin/env bash
# Exit on the first error so a failed step stops the deploy.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate