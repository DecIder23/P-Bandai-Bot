
import os
import dotenv

dotenv.load_dotenv()

# config.py
DRIVER_PATH = "D:/user/chromedriver.exe"  # Update this path

QUANTITY_CSV = "quantity_of_products.csv"
PRODUCT_BOUGHT_CSV = "product_bought.csv"
REMAINING_PRODUCTS_CSV = "remaining_products.csv"


EMAIL = os.getenv("EMAIL") 
PASSWORD = os.getenv("PASSWORD")
COOKIES_FILE = os.getenv("COOKIES_FILE")
BASE_URL = os.getenv("BASE_URL")

# Billing / Checkout fields (used by proceed_to_checkout)
# Set these in your .env or environment, e.g. FIRST_NAME=John
FIRST_NAME = os.getenv("FIRST_NAME", "")
LAST_NAME = os.getenv("LAST_NAME", "")
BILLING_COUNTRY_ID = os.getenv("BILLING_COUNTRY_ID", "")
BILLING_ADDRESS1 = os.getenv("BILLING_ADDRESS1", "")
BILLING_ADDRESS2 = os.getenv("BILLING_ADDRESS2", "")
BILLING_CITY = os.getenv("BILLING_CITY", "")
BILLING_ZIP = os.getenv("BILLING_ZIP", "")
BILLING_STATE_ID = os.getenv("BILLING_STATE_ID", "")
BILLING_PHONE_PREFIX = os.getenv("BILLING_PHONE_PREFIX", "")
BILLING_PHONE_NATIONAL = os.getenv("BILLING_PHONE_NATIONAL", "")

# Existing billing info
FIRST_NAME = "John"
LAST_NAME = "Doe"
BILLING_COUNTRY_ID = "United States"
BILLING_ADDRESS1 = "123 Main St"
BILLING_ADDRESS2 = "Apt 1"
BILLING_CITY = "New York"
BILLING_ZIP = "10001"
BILLING_STATE_ID = "NY"
BILLING_PHONE_PREFIX = "+1"
BILLING_PHONE_NATIONAL = "1234567890"

# ADD THESE NEW CARD FIELDS
CARD_NUMBER = "4111111111111111"
CARD_EXPIRY_MONTH = "12"  # or "December" depending on dropdown format
CARD_EXPIRY_YEAR = "2025"
CVD_NUMBER = "123"