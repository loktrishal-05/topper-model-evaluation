from backend.celery_app import celery


@celery.task(name='topper.evaluate', acks_late=True)
def evaluate_task(experiment_id):
    from backend.worker import run
    run(experiment_id)


@celery.task(name='topper.dispatch_pending')
def dispatch_pending():
    from backend.worker import recover
    recover()
