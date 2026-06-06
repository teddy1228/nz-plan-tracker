import schedule
import time
from datetime import datetime
from main import run_all


def job():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Running scheduled scrape...")
    run_all()
    print("Scheduled scrape finished. Waiting for next run.\n")


# Schedule: run every day at 09:00
schedule.every().day.at("09:00").do(job)

# For demo purposes, also run every 1 minute so you can see it working live
# (comment this line out in production)
schedule.every(1).minutes.do(job)


if __name__ == "__main__":
    print("Scheduler started. Press Ctrl+C to stop.")
    print("Running an initial scrape now...")
    job()  # run once immediately on startup

    while True:
        schedule.run_pending()
        time.sleep(1)