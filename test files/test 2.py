from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from functions import setup_driver, login
from config import *
import config

# Function to load Chrome, login, and go to cart page
def test_login_and_cart():
   
    driver, wait = setup_driver(DRIVER_PATH)
    if driver is None:
        print("WebDriver setup failed.")
        return

    # Load base site
    print("Loading website...")
    driver.get(BASE_URL)
    time.sleep(2)

    # Login
    print("Attempting login...")
    login_success = login(driver, wait, BASE_URL, EMAIL, PASSWORD)
    if not login_success:
        print("Login failed. Please login manually.")
        input("Press Enter after manual login...")

    print("Login successful. Navigating to cart page...")
    driver.get("https://p-bandai.com/us/cart")
    time.sleep(3)
    print("On cart page. You can now test next functionality.")
    input("Press Enter to close browser...")
    driver.quit()

# Function to test checkout form filling
def proceed_to_checkout(driver, timeout=10):
    """
    Try both proceed buttons one by one - click first, fill form, pay, then go back and try second button.
    Returns True if any attempt succeeds, False otherwise.
    """
    proceed_xpath_base = "//button[@data-bs-text-key='msg.proceedToCheckout']"
    
    # Try first proceed button
    success_first = try_checkout_with_button(driver, f"({proceed_xpath_base})[1]", "first", timeout)
    
    if success_first:
        print("First proceed button attempt completed successfully!")
        return True
    
    # If first attempt didn't work, go back and try second button
    print("\nFirst button attempt finished. Going back to try second button...")
    
    # Go back to cart page
    driver.get("https://p-bandai.com/us/cart")
    time.sleep(5)
    print("Returned to cart page for second attempt")
    
    # Try second proceed button
    success_second = try_checkout_with_button(driver, f"({proceed_xpath_base})[2]", "second", timeout)
    
    if success_second:
        print("Second proceed button attempt completed successfully!")
        return True
    else:
        print("Both proceed button attempts failed")
        return False

def proceed_to_checkout(driver, timeout=10):
    """
    Try both proceed buttons one by one - click first, fill form, pay, then go back and try second button.
    Returns True if any attempt succeeds, False otherwise.
    """
    proceed_xpath_base = "//button[@data-bs-text-key='msg.proceedToCheckout']"
    
    # Try first proceed button
    success_first = try_checkout_with_button(driver, f"({proceed_xpath_base})[1]", "first", timeout)
    
    if success_first:
        print("First proceed button attempt completed successfully!")
        return True
    
    # If first attempt didn't work, go back and try second button
    print("\nFirst button attempt finished. Going back to try second button...")
    
    # Go back to cart page
    driver.get("https://p-bandai.com/us/cart")
    time.sleep(5)
    print("Returned to cart page for second attempt")
    
    # Try second proceed button
    success_second = try_checkout_with_button(driver, f"({proceed_xpath_base})[2]", "second", timeout)
    
    if success_second:
        print("Second proceed button attempt completed successfully!")
        return True
    else:
        print("Both proceed button attempts failed")
        return False

def try_checkout_with_button(driver, button_xpath, button_name, timeout=10):
    """
    Try checkout process with a specific proceed button.
    Returns True if successful, False otherwise.
    """
    try:
        print(f"\n=== Attempting checkout with {button_name} proceed button ===")
        
        # 1. Click the specified proceed button
        try:
            print(f"Trying to click {button_name} button: {button_xpath}")
            
            proceed_button = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, button_xpath))
            )
            
            if proceed_button.is_displayed() and proceed_button.is_enabled():
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", proceed_button)
                time.sleep(1)
                proceed_button.click()
                print(f"Successfully clicked {button_name} proceed button")
                time.sleep(3)
            else:
                print(f"{button_name} button not clickable")
                return False
        except Exception as e:
            print(f"Could not click {button_name} proceed button: {e}")
            return False
        
        # 2. Navigate to order details page
        driver.get("https://p-bandai.com/us/orderdetails")
        time.sleep(5)
        print("Navigated to order details page")
        
        # 3. Switch to frame index=2
        try:
            driver.switch_to.frame(2)
            print("Switched to frame index=2")
            time.sleep(2)
        except Exception as e:
            print(f"Could not switch to frame: {e}")
            return False
        
        # 4. Fill the form
        form_success = fill_checkout_form(driver, timeout)
        
        if form_success:
            print(f"{button_name} button checkout attempt completed!")
            return True
        else:
            print(f"{button_name} button checkout attempt failed during form filling")
            return False
            
    except Exception as e:
        print(f"{button_name} button checkout attempt failed: {e}")
        return False

def fill_checkout_form(driver, timeout=10):
    """
    Fill the checkout form with billing info, card info, and complete payment.
    Returns True if successful, False otherwise.
    """
    try:
        # Import config for form data
        import config
        
        # 1. Fill billing information
        print("Filling billing information...")
        form_fields = [
            ("//*[@id='CheckoutData_BillingFirstName']", getattr(config, 'FIRST_NAME', ''), 'input'),
            ("//*[@id='CheckoutData_BillingLastName']", getattr(config, 'LAST_NAME', ''), 'input'),
            ("//*[@id='CheckoutData_Email']", getattr(config, 'EMAIL', ''), 'input'),
            ("//*[@id='BillingCountryID']", getattr(config, 'BILLING_COUNTRY_ID', ''), 'select'),
            ("//*[@id='CheckoutData_BillingAddress1']", getattr(config, 'BILLING_ADDRESS1', ''), 'input'),
            ("//*[@id='CheckoutData_BillingAddress2']", getattr(config, 'BILLING_ADDRESS2', ''), 'input'),
            ("//*[@id='BillingCity']", getattr(config, 'BILLING_CITY', ''), 'input'),
            ("//*[@id='BillingZIP']", getattr(config, 'BILLING_ZIP', ''), 'input'),
            ("//*[@id='BillingStateID']", getattr(config, 'BILLING_STATE_ID', ''), 'select'),
            ("//*[@id='BillingPhonePrefix']", getattr(config, 'BILLING_PHONE_PREFIX', ''), 'select'),
            ("//*[@id='CheckoutData_BillingPhoneNational']", getattr(config, 'BILLING_PHONE_NATIONAL', ''), 'input')
        ]
        
        # Fill billing information
        for xpath, value, field_type in form_fields:
            if not value:
                print(f"Skipping field {xpath} - no value provided")
                continue
                
            try:
                print(f"Attempting to fill field: {xpath}")
                
                # Wait for element to be present
                element = WebDriverWait(driver, timeout).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
                
                # Scroll element into view
                driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center'});", element)
                time.sleep(1)
                
                # Add focus to the element
                driver.execute_script("arguments[0].focus();", element)
                time.sleep(0.5)
                
                # Click to activate the field
                try:
                    element.click()
                except:
                    driver.execute_script("arguments[0].click();", element)
                time.sleep(0.5)
                
                if field_type == 'select':
                    # Handle dropdown fields with enhanced selection
                    from selenium.webdriver.support.ui import Select
                    select = Select(element)
                    try:
                        # First try by visible text
                        select.select_by_visible_text(str(value))
                        print(f"✓ Selected '{value}' by visible text in {xpath}")
                    except:
                        try:
                            # Then try by value
                            select.select_by_value(str(value))
                            print(f"✓ Selected '{value}' by value in {xpath}")
                        except:
                            try:
                                # Finally try by index if value is numeric
                                if str(value).isdigit():
                                    select.select_by_index(int(value))
                                    print(f"✓ Selected index '{value}' in {xpath}")
                                else:
                                    print(f"✗ Could not select '{value}' in dropdown {xpath}")
                            except Exception as sel_e:
                                print(f"✗ All selection methods failed for {xpath}: {sel_e}")
                                
                elif field_type == 'input':
                    # Enhanced input field handling
                    try:
                        # Clear field using multiple methods
                        element.clear()
                        time.sleep(0.3)
                        
                        # Clear with Ctrl+A and Delete
                        from selenium.webdriver.common.keys import Keys
                        element.send_keys(Keys.CONTROL + "a")
                        time.sleep(0.2)
                        element.send_keys(Keys.DELETE)
                        time.sleep(0.3)
                        
                        # Set value using JavaScript as backup
                        driver.execute_script("arguments[0].value = '';", element)
                        time.sleep(0.3)
                        
                        # Type the value
                        element.send_keys(str(value))
                        time.sleep(0.5)
                        
                        # Verify the value was entered
                        entered_value = element.get_attribute('value')
                        if entered_value == str(value):
                            print(f"✓ Successfully filled {xpath} with: {value}")
                        else:
                            # Try JavaScript method if normal typing failed
                            driver.execute_script(f"arguments[0].value = '{value}';", element)
                            # Trigger change event
                            driver.execute_script("arguments[0].dispatchEvent(new Event('change', { bubbles: true }));", element)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", element)
                            print(f"✓ Filled {xpath} using JavaScript with: {value}")
                            
                    except Exception as input_e:
                        print(f"✗ Could not fill input {xpath}: {input_e}")
                
                # Trigger blur event to ensure field is properly updated
                driver.execute_script("arguments[0].blur();", element)
                time.sleep(0.5)
                
            except Exception as e:
                print(f"✗ Failed to process field {xpath}: {e}")
                continue
        
        # 2. Fill card information
        print("Filling card information...")
        card_fields = [
            ("//*[@id='cardNum']", getattr(config, 'CARD_NUMBER', ''), 'input'),
            ("//*[@id='cardExpiryMonth']", getattr(config, 'CARD_EXPIRY_MONTH', ''), 'select'),
            ("//*[@id='cardExpiryYear']", getattr(config, 'CARD_EXPIRY_YEAR', ''), 'select'),
            ("//*[@id='cvdNumber']", getattr(config, 'CVD_NUMBER', ''), 'input')
        ]
        
        # Fill card information with enhanced methods
        for xpath, value, field_type in card_fields:
            if not value:
                print(f"Skipping card field {xpath} - no value provided")
                continue
                
            try:
                print(f"Attempting to fill card field: {xpath}")
                
                # Wait for element to be present
                element = WebDriverWait(driver, timeout).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
                
                # Scroll element into view
                driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center'});", element)
                time.sleep(1)
                
                # Add focus to the element
                driver.execute_script("arguments[0].focus();", element)
                time.sleep(0.5)
                
                # Click to activate the field
                try:
                    element.click()
                except:
                    driver.execute_script("arguments[0].click();", element)
                time.sleep(0.5)
                
                if field_type == 'select':
                    # Handle dropdown fields with enhanced selection
                    from selenium.webdriver.support.ui import Select
                    select = Select(element)
                    try:
                        select.select_by_visible_text(str(value))
                        print(f"✓ Selected '{value}' by visible text in card dropdown {xpath}")
                    except:
                        try:
                            select.select_by_value(str(value))
                            print(f"✓ Selected '{value}' by value in card dropdown {xpath}")
                        except:
                            try:
                                if str(value).isdigit():
                                    select.select_by_index(int(value))
                                    print(f"✓ Selected index '{value}' in card dropdown {xpath}")
                                else:
                                    print(f"✗ Could not select '{value}' in card dropdown {xpath}")
                            except Exception as sel_e:
                                print(f"✗ All selection methods failed for card dropdown {xpath}: {sel_e}")
                                
                elif field_type == 'input':
                    # Enhanced input field handling for card fields
                    try:
                        # Clear field using multiple methods
                        element.clear()
                        time.sleep(0.3)
                        
                        # Clear with Ctrl+A and Delete
                        from selenium.webdriver.common.keys import Keys
                        element.send_keys(Keys.CONTROL + "a")
                        time.sleep(0.2)
                        element.send_keys(Keys.DELETE)
                        time.sleep(0.3)
                        
                        # Set value using JavaScript as backup
                        driver.execute_script("arguments[0].value = '';", element)
                        time.sleep(0.3)
                        
                        # Type the value character by character for card fields (more reliable)
                        for char in str(value):
                            element.send_keys(char)
                            time.sleep(0.1)
                        
                        time.sleep(0.5)
                        
                        # Verify the value was entered
                        entered_value = element.get_attribute('value')
                        if str(value) in entered_value or entered_value == str(value):
                            print(f"✓ Successfully filled card field {xpath} with: {value}")
                        else:
                            # Try JavaScript method if normal typing failed
                            driver.execute_script(f"arguments[0].value = '{value}';", element)
                            # Trigger events for card fields
                            driver.execute_script("arguments[0].dispatchEvent(new Event('change', { bubbles: true }));", element)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", element)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('keyup', { bubbles: true }));", element)
                            print(f"✓ Filled card field {xpath} using JavaScript with: {value}")
                            
                    except Exception as input_e:
                        print(f"✗ Could not fill card input {xpath}: {input_e}")
                
                # Trigger blur event to ensure field is properly updated
                driver.execute_script("arguments[0].blur();", element)
                time.sleep(0.5)
                
            except Exception as e:
                print(f"✗ Failed to process card field {xpath}: {e}")
                continue
        
        # 3. Click terms and conditions checkbox
        try:
            checkbox_element = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, "//*[@id='CheckoutData_TnCConsent0']"))
            )
            checkbox_element.click()
            print("Clicked terms and conditions checkbox")
            time.sleep(1)
        except Exception as e:
            print(f"Could not click terms and conditions checkbox: {e}")
        
        # 4. Click pay button
        try:
            pay_button = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, "//*[@id='btnPay']"))
            )
            pay_button.click()
            print("Clicked pay button - form submission completed!")
            time.sleep(3)
            return True
            
        except Exception as e:
            print(f"Could not click pay button: {e}")
            return False
            
    except Exception as e:
        print(f"Form filling failed: {e}")
        return False
if __name__ == "__main__":
    test_login_and_cart()
    from functions import setup_driver, login
    from config import BASE_URL, EMAIL, PASSWORD
    driver_path = "chromedriver.exe"  # Update if needed
    driver, wait = setup_driver(driver_path)
    if driver is None:
        print("WebDriver setup failed.")
        exit(1)
    print("Loading website...")
    driver.get(BASE_URL)
    time.sleep(2)
    print("Attempting login...")
    login_success = login(driver, wait, BASE_URL, EMAIL, PASSWORD)
    if not login_success:
        print("Login failed. Please login manually.")
        input("Press Enter after manual login...")
    print("Login successful. Navigating to cart page...")
    driver.get("https://p-bandai.com/us/cart")
    time.sleep(3)
    print("On cart page. Proceeding to checkout...")
    # Directly test checkout code
    fill_checkout_form(driver)
    print("Test complete. You can now manually check the result.")
    input("Press Enter to close browser...")
    driver.quit()
