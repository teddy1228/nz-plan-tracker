import requests
import sys
import os

# Allow this file to find database.py in the parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import init_db, save_plans

API_URL = "https://api.public.one.nz/vf/public/ecomm-browse-plan-rest/api/v2/catalogue/plans/mobile"

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def scrape():
    response = requests.get(API_URL, headers=headers)
    if response.status_code != 200:
        print(f"Request failed, status code {response.status_code}")
        return []

    plans_data = response.json()["data"]
    all_plans = []

    for plan in plans_data:
        plan_info = {
            "provider": "One NZ",
            "name": plan["plan_title"],
            "price": str(plan["pricing"]["base_price_including_gst"]),
            "sale_price": None,
            "data_mb": plan["plan_subtitle"],
            "period": "month",
        }
        all_plans.append(plan_info)
        print("Scraped:", plan_info["name"], "- price $", plan_info["price"])

    return all_plans


if __name__ == "__main__":
    init_db()
    plans = scrape()
    save_plans(plans)
    print(f"Done: scraped and saved {len(plans)} plans")