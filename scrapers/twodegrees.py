import requests
import sys
import os

# Allow this file to find database.py in the parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import init_db, save_plans

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}

# The 7 product IDs found earlier
product_ids = [
    "Mobile2_2D_Carryover_C02500",
    "Mobile2_2D_Carryover_C02501",
    "Mobile2_2D_Carryover_C02502",
    "1-59TBF4",
    "1-13KHMK",
    "1-54P4IX",
    "1-56QTBG",
]


def scrape():
    all_plans = []
    for product_id in product_ids:
        url = f"https://api.2degrees.nz/ecommerce/v1/plans/{product_id}"
        response = requests.get(url, headers=headers)

        if response.status_code != 200:
            print(f"Skipped {product_id}, status code {response.status_code}")
            continue

        plan = response.json()["productDetails"][0]
        plan_info = {
            "provider": "2degrees",
            "name": plan["itemDisplayName"],
            "price": plan["itemRRPAmount"],
            "sale_price": plan["strikethroughDiscountAmount"],
            "data_mb": plan["itemPlanData"],
            "period": plan["itemPlanType"],
        }
        all_plans.append(plan_info)
        print("Scraped:", plan_info["name"], "- price $", plan_info["price"])

    return all_plans


if __name__ == "__main__":
    init_db()
    plans = scrape()
    save_plans(plans)
    print(f"Done: scraped and saved {len(plans)} plans")