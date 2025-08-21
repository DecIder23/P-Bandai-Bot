from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver import ActionChains
from selenium.common.exceptions import NoSuchWindowException, ElementClickInterceptedException
import time
import config
from functions import setup_driver, login


def remove_blocking_elements(driver):
    try:
        js = r"""
        (function(){
            try{
                var sels = document.querySelectorAll('[class*="overlay"], [class*="modal"], [class*="popup"], .loading, .spinner, [data-testid="overlay"]');
                sels.forEach(function(e){ e.style.display='none'; e.style.pointerEvents='none'; });
            }catch(e){}
            try{
                var all = document.querySelectorAll('*');
                for(var i=0;i<all.length;i++){
                    var el = all[i];
                    var cs = window.getComputedStyle(el);
                    var z = parseInt(cs.zIndex) || 0;
                    if(z>999){ el.style.pointerEvents='none'; el.style.visibility='hidden'; }
                }
            }catch(e){}
        })();
        """
        driver.execute_script(js)
        time.sleep(0.15)
    except Exception:
        pass


def find_and_switch_to_checkout_frame(driver, timeout=2):
    try:
        frames = driver.find_elements(By.TAG_NAME, 'iframe')
        for idx, fr in enumerate(frames):
            try:
                driver.switch_to.default_content()
                driver.switch_to.frame(fr)
                # quick check for a known field
                try:
                    driver.find_element(By.XPATH, "//*[@id='CheckoutData_BillingFirstName']")
                    print(f"Switched to iframe index {idx} (checkout form detected)")
                    return True
                except Exception:
                    continue
            except Exception:
                continue
        driver.switch_to.default_content()
    except Exception:
        pass
    return False


def safe_click(driver, el):
    try:
        el.click()
        return True
    except ElementClickInterceptedException:
        try:
            remove_blocking_elements(driver)
            time.sleep(0.1)
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            time.sleep(0.05)
            driver.execute_script("arguments[0].click();", el)
            return True
        except Exception:
            try:
                actions = ActionChains(driver)
                actions.move_to_element(el).click().perform()
                return True
            except Exception:
                return False
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", el)
            return True
        except Exception:
            return False


def safe_set_value(driver, el, value):
    try:
        remove_blocking_elements(driver)
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        time.sleep(0.08)
        try:
            el.click()
        except Exception:
            pass
        try:
            driver.execute_script("arguments[0].focus();", el)
        except Exception:
            pass
        time.sleep(0.05)

        # try human_type if available
        human_type = None
        try:
            from functions import human_type
        except Exception:
            human_type = None

        if human_type:
            try:
                human_type(driver, el, str(value))
            except Exception:
                try:
                    el.clear()
                    el.send_keys(str(value))
                except Exception:
                    pass
        else:
            try:
                el.clear()
                el.send_keys(str(value))
            except Exception:
                pass

        # verify
        try:
            val = el.get_attribute('value') or ''
            if str(value) == val:
                driver.execute_script("arguments[0].dispatchEvent(new Event('input')); arguments[0].dispatchEvent(new Event('change'));", el)
                return True
        except Exception:
            pass

        # js fallback
        try:
            driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input')); arguments[0].dispatchEvent(new Event('change'));", el, str(value))
            time.sleep(0.05)
            val = el.get_attribute('value') or ''
            if str(value) == val:
                return True
        except Exception:
            pass

        # final char-by-char
        try:
            el.clear()
            for ch in str(value):
                el.send_keys(ch)
                time.sleep(0.02)
            val = el.get_attribute('value') or ''
            if str(value) == val:
                return True
        except Exception:
            pass

    except Exception:
        pass
    return False


def find_element_in_frames(driver, xpath, timeout=3):
    """Try to find element in main document or inside any iframe (recursively).
    If found inside an iframe, switch to that frame and return the element.
    Returns the element (already in correct frame) or raises if not found.
    """
    end = time.time() + timeout
    last_exc = None

    def _search_in_current_context():
        # try root document
        try:
            el = driver.find_element(By.XPATH, xpath)
            return el
        except Exception:
            pass
        return None

    def _search_frames_recursively(depth=0):
        nonlocal last_exc
        # limit recursion depth to avoid infinite loops
        if depth > 8:
            return None
        frames = []
        try:
            frames = driver.find_elements(By.TAG_NAME, 'iframe')
        except Exception as e:
            last_exc = e
            return None

        for fr in frames:
            try:
                driver.switch_to.default_content()
                driver.switch_to.frame(fr)
                try:
                    el = driver.find_element(By.XPATH, xpath)
                    return el
                except Exception:
                    # search deeper inside nested iframes
                    el = _search_frames_recursively(depth + 1)
                    if el:
                        return el
            except Exception as e:
                last_exc = e
                # continue to next frame
                continue
        return None

    while time.time() < end:
        try:
            driver.switch_to.default_content()
            el = _search_in_current_context()
            if el:
                return el
            el = _search_frames_recursively(0)
            if el:
                return el
        except Exception as e:
            last_exc = e
        time.sleep(0.25)

    try:
        driver.switch_to.default_content()
    except Exception:
        pass
    if last_exc:
        raise last_exc
    raise Exception(f"Element not found: {xpath}")


def try_select_by_visible_or_value(driver, el, value):
    """Try to select an option robustly by visible text, value, or fuzzy match."""
    try:
        sel = Select(el)
    except Exception as e:
        raise e

    val = str(value).strip()
    # direct visible text
    try:
        sel.select_by_visible_text(val)
        return True
    except Exception:
        pass

    # direct value
    try:
        sel.select_by_value(val)
        return True
    except Exception:
        pass

    # try fuzzy matching against option.text
    try:
        options = sel.options
        lower_val = val.lower()
        for opt in options:
            text = (opt.text or '').strip()
            if not text:
                continue
            ltext = text.lower()
            if ltext == lower_val or lower_val in ltext or ltext in lower_val:
                try:
                    sel.select_by_visible_text(text)
                    return True
                except Exception:
                    try:
                        sel.select_by_value(opt.get_attribute('value'))
                        return True
                    except Exception:
                        continue
    except Exception:
        pass

    # special handling: phone prefixes like +1 vs 1
    if val.startswith('+'):
        alt = val[1:]
        try:
            sel.select_by_visible_text(alt)
            return True
        except Exception:
            try:
                sel.select_by_value(alt)
                return True
            except Exception:
                pass

    # last resort: JS set and dispatch change
    try:
        driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'))", el, val)
        return True
    except Exception:
        pass

    return False


def fill_checkout_form(driver, timeout=8):
    try:
        import config
        print("Filling billing information...")

        # prefer visible text configs, fall back to older naming
        country_text = getattr(config, 'BILLING_COUNTRY_TEXT', None) or getattr(config, 'BILLING_COUNTRY', None) or getattr(config, 'BILLING_COUNTRY_ID', '')
        state_text = getattr(config, 'BILLING_STATE_TEXT', None) or getattr(config, 'BILLING_STATE', None) or getattr(config, 'BILLING_STATE_ID', '')
        phone_prefix_text = getattr(config, 'BILLING_PHONE_PREFIX_TEXT', None) or getattr(config, 'BILLING_PHONE_PREFIX', '')

        form_fields = [
            ("//*[@id='CheckoutData_BillingFirstName']", getattr(config, 'FIRST_NAME', ''), 'input'),
            ("//*[@id='CheckoutData_BillingLastName']", getattr(config, 'LAST_NAME', ''), 'input'),
            ("//*[@id='CheckoutData_Email']", getattr(config, 'EMAIL', ''), 'input'),
            ("//*[@id='BillingCountryID']", country_text, 'select'),
            ("//*[@id='CheckoutData_BillingAddress1']", getattr(config, 'BILLING_ADDRESS1', ''), 'input'),
            ("//*[@id='CheckoutData_BillingAddress2']", getattr(config, 'BILLING_ADDRESS2', ''), 'input'),
            ("//*[@id='BillingCity']", getattr(config, 'BILLING_CITY', ''), 'input'),
            ("//*[@id='BillingZIP']", getattr(config, 'BILLING_ZIP', ''), 'input'),
            ("//*[@id='BillingStateID']", state_text, 'select'),
            ("//*[@id='BillingPhonePrefix']", phone_prefix_text, 'select'),
            ("//*[@id='CheckoutData_BillingPhoneNational']", getattr(config, 'BILLING_PHONE_NATIONAL', ''), 'input')
        ]

        for xpath, value, field_type in form_fields:
            if not value:
                print(f"Skipping field {xpath} - no value provided")
                continue
            try:
                el = find_element_in_frames(driver, xpath, timeout=timeout)
                # ensure we are in the right frame context
                remove_blocking_elements(driver)
                if field_type == 'select':
                    try:
                        sel = Select(el)
                        try:
                            sel.select_by_visible_text(str(value))
                            print(f"Selected '{value}' for {xpath}")
                        except Exception:
                            # fallback to value
                            try:
                                sel.select_by_value(str(value))
                                print(f"Selected value '{value}' for {xpath}")
                            except Exception as se:
                                print(f"Select failed for {xpath}: {se}")
                                # try JS set
                                driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'))", el, value)
                    except Exception as e:
                        print(f"Select handling failed for {xpath}: {e}")
                else:
                    ok = safe_set_value(driver, el, value)
                    print(f"Field {xpath} filled: {ok}")
                time.sleep(0.18)
            except Exception as e:
                print(f"Could not fill field {xpath}: {e}")
                continue

        # click the billing address radio (use provided xpath)
        try:
            addr_radio_xpath = "(//*[@id='addressRadiosContainer']/fieldset/div[1]/label)[1]"
            try:
                addr_el = find_element_in_frames(driver, addr_radio_xpath, timeout=2)
                safe_click(driver, addr_el)
                print("Clicked billing address radio")
            except Exception:
                # try direct xpath without index
                try:
                    addr_el = find_element_in_frames(driver, "//*[@id='addressRadiosContainer']/fieldset/div[1]/label", timeout=2)
                    safe_click(driver, addr_el)
                    print("Clicked billing address radio (fallback)")
                except Exception as e:
                    print(f"Could not click billing address radio: {e}")
        except Exception as e:
            print(f"Billing address radio step failed: {e}")

        # fill card details
        print("Filling card information...")
        # card inputs are often inside payment provider iframes or use different ids
        card_fields = [
            ({"xpaths": ["//*[@id='cardNum']", "//input[@name='cardnumber']", "//input[contains(@id,'cardNumber') or contains(@name,'cardNumber')]"], "value": getattr(config, 'CARD_NUMBER', ''), "type": 'input'}),
            ({"xpaths": ["//*[@id='cardExpiryMonth']", "//*[@id='cardExpiry']", "//select[contains(@id,'Expiry') or contains(@name,'expiry')]"], "value": getattr(config, 'CARD_EXPIRY_MONTH', ''), "type": 'select'}),
            ({"xpaths": ["//*[@id='cardExpiryYear']", "//select[contains(@id,'Year') or contains(@name,'year')]"] , "value": getattr(config, 'CARD_EXPIRY_YEAR', ''), "type": 'select'}),
            ({"xpaths": ["//*[@id='cvdNumber']", "//input[@name='cvc']", "//input[contains(@id,'cvv') or contains(@name,'cvv') or contains(@id,'cvc') or contains(@name,'cvc') ]"], "value": getattr(config, 'CVD_NUMBER', ''), "type": 'input'})
        ]

        for spec in card_fields:
            xpaths = spec.get('xpaths', [])
            value = spec.get('value', '')
            field_type = spec.get('type', 'input')
            if not value:
                print(f"Skipping card field {xpaths} - no value provided")
                continue

            el = None
            for xp in xpaths:
                try:
                    el = find_element_in_frames(driver, xp, timeout=2)
                    if el:
                        break
                except Exception:
                    el = None
                    continue

            if not el:
                print(f"Could not locate any card field for xpaths {xpaths}")
                continue

            remove_blocking_elements(driver)
            try:
                if field_type == 'select':
                    try:
                        ok = try_select_by_visible_or_value(driver, el, value)
                        if not ok:
                            # try js fallback
                            driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'))", el, value)
                        print(f"Selected '{value}' for {xpaths}")
                    except Exception as e:
                        print(f"Could not set card select {xpaths}: {e}")
                else:
                    ok = safe_set_value(driver, el, value)
                    print(f"Card field {xpaths} filled: {ok}")
                time.sleep(0.18)
            except Exception as e:
                print(f"Could not fill card field {xpaths}: {e}")
                continue

        # click TnC
        try:
            tnc_xpath = "//*[@id='CheckoutData_TnCConsent0']"
            tnc_el = find_element_in_frames(driver, tnc_xpath, timeout=2)
            if not safe_click(driver, tnc_el):
                driver.execute_script("arguments[0].click();", tnc_el)
            print("Clicked terms and conditions checkbox")
            time.sleep(0.6)
        except Exception as e:
            print(f"Could not click terms and conditions checkbox: {e}")

        # click pay
        try:
            pay_xpath = "//*[@id='btnPay']"
            pay_el = find_element_in_frames(driver, pay_xpath, timeout=3)
            if not safe_click(driver, pay_el):
                driver.execute_script("arguments[0].click();", pay_el)
            print("Clicked pay button - form submission completed!")
            time.sleep(2)
            return True
        except Exception as e:
            print(f"Could not click pay button: {e}")
            return False

    except Exception as e:
        print(f"Form filling failed: {e}")
        return False


def try_cart_buttons_sequence(driver, cart_button_xpath, attempts=None, timeout=10):
    """Iterate over cart buttons (or a limited number when attempts is provided), click each by index, run form fill, then return to cart via UI link between iterations."""
    idx = 0
    processed = 0
    while True:
        remove_blocking_elements(driver)
        try:
            buttons = driver.find_elements(By.XPATH, cart_button_xpath)
        except Exception as e:
            print(f"Error finding cart buttons: {e}")
            break
        if idx >= len(buttons):
            print("No more cart buttons to process")
            break
        if attempts is not None and processed >= attempts:
            print(f"Processed requested number of attempts: {processed}")
            break
        print(f"Clicking cart button index {idx} of {len(buttons)-1}")
        btn = buttons[idx]
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
            time.sleep(0.2)
            if not safe_click(driver, btn):
                print(f"Failed to click cart button index {idx}")
                idx += 1
                continue
            time.sleep(2.5)
        except Exception as e:
            print(f"Error clicking cart button index {idx}: {e}")
            idx += 1
            continue

        # wait for form
        found = False
        start = time.time()
        while time.time() - start < timeout:
            try:
                driver.switch_to.default_content()
            except Exception:
                pass
            try:
                if driver.find_elements(By.XPATH, "//*[@id='CheckoutData_BillingFirstName']"):
                    found = True
                    break
            except Exception:
                pass
            if find_and_switch_to_checkout_frame(driver, timeout=1):
                found = True
                break
            time.sleep(0.4)

        if not found:
            try:
                driver.get("https://p-bandai.com/us/orderdetails")
                time.sleep(2)
                find_and_switch_to_checkout_frame(driver, timeout=1)
            except Exception as e:
                print(f"Fallback navigation error: {e}")

        # fill and submit
        ok = fill_checkout_form(driver, timeout)
        if ok:
            print(f"Purchase attempt for button index {idx} completed")
        else:
            print(f"Purchase attempt for button index {idx} failed")
            # save debug artifacts
            try:
                driver.save_screenshot(f"debug_checkout_index_{idx}.png")
                with open(f"debug_checkout_index_{idx}.html", 'w', encoding='utf-8') as f:
                    f.write(driver.page_source)
            except Exception:
                pass

        # return to cart using the provided link if present
        try:
            driver.switch_to.default_content()
            ret_links = driver.find_elements(By.XPATH, '//*[@id="app"]/div/main/div/section/div/div/a')
            if ret_links:
                try:
                    remove_blocking_elements(driver)
                    safe_click(driver, ret_links[0])
                    time.sleep(2.5)
                except Exception:
                    driver.get("https://p-bandai.com/us/cart")
                    time.sleep(2.5)
            else:
                driver.get("https://p-bandai.com/us/cart")
                time.sleep(2.5)
        except Exception:
            try:
                driver.get("https://p-bandai.com/us/cart")
                time.sleep(2.5)
            except Exception:
                pass

        # increment index to click next button
        idx += 1
        processed += 1
        # small wait to allow cart to refresh
        time.sleep(1.0)

    print("All cart buttons processed")
    return True


def ensure_driver_alive(driver, driver_path):
    try:
        _ = driver.current_url
        return driver
    except Exception as e:
        print(f"Driver window appears closed or unusable: {e}. Reinitializing WebDriver...")
        try:
            driver.quit()
        except Exception:
            pass
        new_driver, new_wait = setup_driver(driver_path)
        if new_driver is None:
            print("Failed to reinitialize WebDriver.")
            return None
        return new_driver


if __name__ == "__main__":
    driver_path = getattr(config, 'DRIVER_PATH', 'chromedriver.exe')
    driver, wait = setup_driver(driver_path)
    if driver is None:
        print("WebDriver setup failed.")
        exit(1)

    print("Loading website...")
    driver.get(getattr(config, 'BASE_URL', 'https://p-bandai.com/us/'))
    time.sleep(2)

    print("Attempting login...")
    login_success = login(driver, wait, getattr(config, 'BASE_URL', ''), getattr(config, 'EMAIL', ''), getattr(config, 'PASSWORD', ''))
    if not login_success:
        print("Login failed. Please login manually.")
        input("Press Enter after manual login...")

    driver = ensure_driver_alive(driver, driver_path)
    if driver is None:
        print("Could not obtain a working WebDriver. Exiting.")
        exit(1)

    try:
        print("Login successful. Navigating to cart page...")
        driver.get("https://p-bandai.com/us/cart")
    except NoSuchWindowException:
        print("Browser window closed during login flow. Restarting browser and asking for manual login.")
        try:
            driver.quit()
        except Exception:
            pass
        driver, wait = setup_driver(driver_path)
        if driver is None:
            print("WebDriver setup failed on restart. Exiting.")
            exit(1)
        driver.get(getattr(config, 'BASE_URL', 'https://p-bandai.com/us/'))
        input("Please login manually in the new browser window, then press Enter to continue...")
        try:
            driver.get("https://p-bandai.com/us/cart")
        except Exception as e:
            print(f"Failed to navigate to cart after restart: {e}")
            exit(1)

    time.sleep(3)
    print("On cart page. Proceeding to click cart buttons sequence...")
    CART_BUTTON_XPATH = '//*[@id="app"]/div/main/div/section/div/section[1]/div/div[2]/div[2]/form/button'

    try:
        try_cart_buttons_sequence(driver, CART_BUTTON_XPATH, attempts=2)
    except Exception as e:
        print(f"Error running cart buttons sequence: {e}")

    print("Sequence finished. Press Enter to close the browser.")
    input("Press Enter to close browser...")
    try:
        driver.quit()
    except Exception:
        pass
