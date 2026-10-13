import os
from celery import Celery

celery = Celery('topper', broker=os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'), include=['backend.tasks'])
celery.conf.update(task_serializer='json', accept_content=['json'], result_serializer='json', task_acks_late=True, task_reject_on_worker_lost=True, worker_prefetch_multiplier=1, broker_connection_retry_on_startup=True, broker_connection_timeout=3, task_publish_retry=False, task_default_queue=os.getenv('CELERY_QUEUE_PREFIX', 'topper') + '.cpu', broker_transport_options={'visibility_timeout': 300, 'socket_connect_timeout': 3, 'socket_timeout': 3}, beat_schedule={'recover-durable-jobs': {'task': 'topper.dispatch_pending', 'schedule': 10.0, 'options': {'queue': os.getenv('CELERY_QUEUE_PREFIX', 'topper') + '.cpu'}}})
