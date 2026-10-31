import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()


from celery.schedules import crontab

app.conf.beat_schedule = {
    'her-sabah-09-fatura-kontrolu': {
        'task': 'finance.tasks.gunluk_fatura_kontrolu',
        'schedule': crontab(hour=9, minute=0), # Her gün sabah 09:00'da çalışır
    },
}


