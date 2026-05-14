from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

scheduler = AsyncIOScheduler(timezone="Europe/Budapest")


def register_jobs() -> None:
    from backend.jobs.refresh_universe import refresh_universe_job
    from backend.jobs.fetch_ohlcv import fetch_ohlcv_job
    from backend.jobs.compute_scores import compute_scores_job
    from backend.jobs.fetch_fundamentals import fetch_fundamentals_job
    from backend.jobs.fetch_news import fetch_news_job
    from backend.jobs.fetch_earnings import fetch_earnings_job
    from backend.jobs.fetch_filings import fetch_filings_job
    from backend.jobs.run_ai_analysis import run_ai_analysis_job
    from backend.jobs.evaluate_alerts import evaluate_alerts_job

    scheduler.add_job(refresh_universe_job, CronTrigger(hour=6, minute=0), id="refresh_universe", max_instances=1)
    scheduler.add_job(fetch_ohlcv_job, IntervalTrigger(minutes=30), id="fetch_ohlcv", max_instances=1)
    scheduler.add_job(compute_scores_job, IntervalTrigger(hours=4), id="compute_scores", max_instances=1)
    scheduler.add_job(fetch_fundamentals_job, CronTrigger(hour=7, minute=0), id="fetch_fundamentals", max_instances=1)
    scheduler.add_job(fetch_news_job, IntervalTrigger(hours=6), id="fetch_news", max_instances=1)
    scheduler.add_job(fetch_earnings_job, CronTrigger(hour=6, minute=30), id="fetch_earnings", max_instances=1)
    scheduler.add_job(fetch_filings_job, CronTrigger(hour=8, minute=0), id="fetch_filings", max_instances=1)
    scheduler.add_job(run_ai_analysis_job, CronTrigger(day_of_week="sun", hour=2), id="run_ai_analysis", max_instances=1)
    scheduler.add_job(evaluate_alerts_job, IntervalTrigger(minutes=2), id="evaluate_alerts", max_instances=1)
