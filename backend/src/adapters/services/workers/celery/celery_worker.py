from celery import Celery

from config import ApplicationConfig

config = ApplicationConfig.from_env()

worker = Celery(
    "EnlesWikiWorker",
    include=[
        "src.adapters.services.workers.celery.task_queues.ingestion_task_queue",
        "src.adapters.services.workers.celery.task_queues.email_task_queue",
        "src.adapters.services.workers.celery.task_queues.memory_task_queue",
        "src.adapters.services.workers.celery.task_queues.wiki_doc_task_queue",
        "src.adapters.services.workers.celery.task_queues.docs_index_task_queue",
        "src.adapters.services.workers.celery.task_queues.learning_task_queue",
    ],
)
worker.config_from_object(
    {
        "broker_url": config.celery.broker_url,
        "result_backend": config.celery.broker_url,
        "task_serializer": "json",
        "accept_content": ["json"],
        "result_serializer": "json",
        "timezone": "UTC",
        "enable_utc": True,
        "task_routes": {
            "repos.ingest_repo": {"queue": "ingestion_queue"},
            "repos.process_batch": {"queue": "ingestion_queue"},
            "repos.finalize_ingestion": {"queue": "ingestion_queue"},
            "repos.update_summary": {"queue": "summary_queue"},
            "repos.cleanup_repo": {"queue": "ingestion_queue"},
            "repos.send_index_notification": {"queue": "email_queue"},
            "auth.send_otp_email": {"queue": "email_queue"},
            "wiki.plan_wiki_docs": {"queue": "wiki_queue"},
            "wiki.generate_wiki_docs": {"queue": "wiki_queue"},
            "wiki.index_wiki_docs": {"queue": "wiki_queue"},
            "learning.evaluate_answer": {"queue": "learning_queue"},
            "learning.generate_correction": {"queue": "learning_queue"},
        },
        "task_default_queue": "celery",
    }
)

worker.conf.beat_schedule = {}
