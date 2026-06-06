from database import init_db, save_plans
from scrapers import twodegrees, onenz, skinny


def run_all():
    init_db()

    all_plans = []

    print("Scraping 2degrees...")
    all_plans += twodegrees.scrape()

    print("Scraping One NZ...")
    all_plans += onenz.scrape()

    print("Scraping Skinny...")
    all_plans += skinny.scrape()

    save_plans(all_plans)
    print(f"All done: scraped and saved {len(all_plans)} plans total")


if __name__ == "__main__":
    run_all()