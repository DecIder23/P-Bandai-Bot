# P-Bandai Selenium Bot

This bot automates purchasing products from P-Bandai using Selenium. It handles login (cookies, credentials, manual), product selection, cart/checkout navigation, form filling, and CSV tracking. 

## Features
- Robust login: tries cookies, credentials, manual login, and saves cookies after success
- Product processing: reads products from CSV, checks stock, adjusts quantity, adds to cart
- Checkout automation: navigates cart, clicks checkout, fills billing/shipping forms using multiple selectors
- Error handling: retries failed products, logs errors, skips already bought items
- CSV tracking: tracks bought products, quantities, and remaining/retry products

## Folder Structure
```
pbandai_bot/
├── __init__.py
├── config.py           # Loads credentials and billing info from .env
├── cookies.json        # Stores session cookies
├── functions.py        # Main bot logic
├── main.py             # Entry point
├── product_bought.csv  # Tracks bought products
├── products.csv        # List of products to buy
├── quantity_of_products.csv # Tracks quantities processed
├── remaining_products.csv   # Tracks failed/retry products
```

## Requirements
- Python 3.8+
- Google Chrome (latest)
- ChromeDriver (matching your Chrome version)
- The following Python packages:
  - selenium
  - pandas
  - pyperclip

## Installation
1. Install Python and Chrome
2. Download ChromeDriver and place it in your PATH or project folder
3. Install required packages:
   ```powershell
   pip install selenium pandas pyperclip
   ```
4. Create a `.env` file with your credentials and billing info (see below)

## .env Example
```
EMAIL=your@email.com
PASSWORD=yourpassword
FIRST_NAME=John
LAST_NAME=Doe
BILLING_COUNTRY_ID=United States
BILLING_ADDRESS1=123 Main St
BILLING_ADDRESS2=Apt 4B
BILLING_CITY=New York
BILLING_ZIP=10001
BILLING_STATE_ID=NY
BILLING_PHONE_PREFIX=+1
BILLING_PHONE_NATIONAL=5551234567
```

## How the Bot Works
1. **Login Flow**
   - Loads cookies if available
   - If not logged in, tries credentials
   - If still not logged in, waits for manual login
   - Saves cookies after any successful login
2. **Product Processing**
   - Reads products from `products.csv`
   - Skips already bought products
   - Navigates to product page, checks stock, adjusts quantity
   - Adds product to cart if available
   - Updates CSVs for bought, quantity, and remaining products
3. **Checkout Automation**
   - Navigates to cart
   - Clicks checkout using multiple selectors
   - Fills billing/shipping forms using all possible selectors for each field
   - Handles overlays/popups and click interception
   - Clicks terms and conditions, then pay button
4. **Error Handling & Retry**
   - If a product fails, adds to `remaining_products.csv` with retry count
   - Retries failed products up to a max limit
   - Logs all actions and errors

## CSV File Formats
- `products.csv`: `product_url,demand_quantity,product_name`
- `product_bought.csv`: `product_url,quantity_purchased`
- `quantity_of_products.csv`: `product_url,quantity_purchased`
- `remaining_products.csv`: `product_url,retry_count`

## Conditions & Logic
- Skips products already bought
- Retries failed products up to 5 times
- Handles out-of-stock and pre-order products
- Uses multiple selectors for all critical actions (login, cart, checkout, form fill)
- Waits for manual intervention if login fails
- Handles overlays/popups during checkout

## Running the Bot
1. Update your `.env` and `products.csv`
2. Run the bot:
   ```powershell
   python main.py
   ```
3. Review logs and CSVs for status

## Troubleshooting
- If ChromeDriver version mismatch, update ChromeDriver
- If click intercepted errors, overlays/popups may need more selectors
- If login fails, check credentials and site status
- For manual review, browser remains open after completion

## Customization
- Add more selectors in `functions.py` if site changes
- Adjust retry limits and delays in config
- Update CSV formats as needed

## Support
For issues, provide error logs and details about your environment.
