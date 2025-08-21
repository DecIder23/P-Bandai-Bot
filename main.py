import csv
import json
import time
import os
from selenium import webdriver
from functions import *
from functions import proceed_to_checkout
import config
from config import *
if __name__ == "__main__":
    print("🤖 Starting P-Bandai Automated Purchase Bot...")

    # Setup driver
    driver, wait = setup_driver(DRIVER_PATH)
    if not driver:
        exit(1)

    # Load base site
    print("\n🌐 Loading website...")
    driver.get(BASE_URL)
    time.sleep(2)

    # --- LOGIN FLOW ---
    logged_in = is_user_logged_in(driver, wait)

    # Try cookies if not logged in
    if not logged_in:
        print("\n📋 Attempting to load saved cookies and refresh...")
        try:
            load_cookies(driver, wait, BASE_URL, COOKIES_FILE)
        except Exception:
            pass
        time.sleep(2)
        logged_in = is_user_logged_in(driver, wait)

    # Try credentials if still not logged in
    if not logged_in:
        print("\n🔐 Attempting automated login with credentials...")
        try:
            login_success = login(driver, wait, BASE_URL, EMAIL, PASSWORD)
        except Exception as e:
            print(f"⚠️ Login attempt raised an error: {e}")
            login_success = False

        logged_in = login_success and is_user_logged_in(driver, wait)

    # If automated methods fail, require manual login loop
    if not logged_in:
        print("\n❌ Automated login failed. Please login manually in the browser window.")
        while True:
            inp = input("After manual login, press Enter to check (or type 'q' to quit): ")
            if inp.strip().lower() == 'q':
                print("Exiting per user request")
                driver.quit()
                exit(0)
            # check login status
            if is_user_logged_in(driver, wait):
                print("✅ Manual login detected")
                try:
                    save_cookies(driver, COOKIES_FILE)
                    print("✅ Cookies saved after manual login")
                except Exception as e:
                    print(f"⚠️ Failed to save cookies: {e}")
                break
            else:
                print("❌ Still not logged in - please try again or type 'q' to quit")

    else:
        # Already logged in via cookies or credentials
        try:
            save_cookies(driver, COOKIES_FILE)
            print("✅ Cookies saved/updated for session")
        except Exception:
            pass

    # --- PRODUCTS PROCESSING ---
    csv_file = "products.csv"
    if not os.path.exists(csv_file):
        print(f"❌ Products file not found: {csv_file}")
        print("Creating sample products.csv file...")
        import pandas as pd
        sample_df = pd.DataFrame({
            'product_url': [
                'https://p-bandai.com/us/item/example1',
                'https://p-bandai.com/us/item/example2',
                'https://p-bandai.com/us/item/example3'
            ],
            'demand_quantity': [2, 1, 3],
            'product_name': [
                'Sample Product 1',
                'Sample Product 2', 
                'Sample Product 3'
            ]
        })
        sample_df.to_csv(csv_file, index=False)
        print(f"✅ Sample file created: {csv_file}")
        input("Press Enter after updating the CSV file to continue...")

    try:
        # Use existing high-level processing which already filters bought products
        process_all_products_automated(driver, wait, csv_file)
        # After initial run, monitor remaining products
        continuous_monitoring_loop(driver, wait, csv_file)

    except KeyboardInterrupt:
        print("\n⛔ Bot stopped by user")
    except Exception as e:
        print(f"\n❌ Unexpected error during processing: {e}")

    # After processing products (product_bought.csv / remaining_products.csv handled), call checkout:
    try:
        # pass email from config if available; first/last can be None or provided via config if you add them
        checkout_ok = proceed_to_checkout(driver, first_name=getattr(config, "FIRST_NAME", None),
                            last_name=getattr(config, "LAST_NAME", None),
                            email=getattr(config, "EMAIL", None),
                            wait_for_user=True)
        if checkout_ok:
            # after checkout attempt, re-process remaining products
            print("\n🔁 Re-processing remaining products after checkout...")
            try:
                retry_failed_products(driver, max_retries=3, delay_minutes=0)
            except Exception as e:
                print(f"Error retrying remaining products: {e}")
    except Exception as e:
        print(f"Checkout step failed: {e}")

    print("\n📊 Final Purchase Report:")
    show_purchase_status()

    print("\n⏸️ Bot completed. Browser will remain open for manual review...")
    input("Press Enter to close the browser...")
    driver.quit()
    print("🔚 Browser closed")