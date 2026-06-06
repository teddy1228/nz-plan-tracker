import requests
import sys
import os
from bs4 import BeautifulSoup

# Allow this file to find database.py in the parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import init_db, save_plans

URL = "https://www.skinny.co.nz/pricing/plans/"
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def scrape():
    response = requests.get(URL, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")

    cards = soup.find_all("div", class_="combo_block")
    all_plans = []

    for card in cards:
        # Data allowance, e.g. "250MB" (header text without the <span>Data</span>)
        header = card.find("div", class_="combo-block-header")
        if header is None:
            continue
        data_allowance = header.contents[0].strip()

        # Price number, e.g. "8"
        price_span = card.find("span", class_="amount_normal_wide")
        if price_span is None:
            continue
        # Remove the "$" sign, keep just the number
        price = price_span.get_text(strip=True).replace("$", "")

        # Billing period, e.g. "4-week"
        period_span = card.find("span", class_="combo_block_period")
        period = period_span.get_text(strip=True) if period_span else "unknown"

        plan_info = {
            "provider": "Skinny",
            "name": f"{data_allowance} Plan",
            "price": price,
            "sale_price": None,
            "data_mb": data_allowance,
            "period": period,
        }
        all_plans.append(plan_info)
        print("Scraped:", plan_info["name"], "- price $", plan_info["price"], "-", period)

    return all_plans


if __name__ == "__main__":
    init_db()
    plans = scrape()
    save_plans(plans)
    print(f"Done: scraped and saved {len(plans)} plans")