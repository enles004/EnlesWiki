from src.dependencies import get_config
from src.adapters.services.workers.celery.celery_worker import worker as app


import os

def run_worker():
    setting = get_config()
    
    # Allow overriding queues and concurrency from environment variables
    # This enables running specialized workers for different queues
    env_queues = os.getenv("CELERY_QUEUES")
    queues = env_queues if env_queues else f"{setting.celery.task_queue},ingestion_queue,email_queue,summary_queue,wiki_queue,learning_queue"
    
    env_concurrency = os.getenv("CELERY_CONCURRENCY")
    concurrency = env_concurrency if env_concurrency else setting.celery.concurrency

    argv = [
        "worker",
        "--loglevel=INFO",
        f"--concurrency={concurrency}",
        f"--queues={queues}",
    ]
    app.worker_main(argv)


if __name__ == "__main__":
    run_worker()
