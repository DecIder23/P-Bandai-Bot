import csv
import json
import time
import os
import pandas as pd
import os
from datetime import datetime
import logging
import random

# Human typing helper for input fields
def human_type(driver, el, text, min_delay=0.05, max_delay=0.16):
    for ch in text:
        try:
            el.send_keys(ch)
        except Exception:
            driver.execute_script("arguments[0].value = arguments[0].value + arguments[1];", el, ch)
        time.sleep(random.uniform(min_delay, max_delay))
    driver.execute_script("""
        arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
        arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
    """, el)
from config import *
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC
import time
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
from selenium.webdriver.common.keys import Keys
import threading


def remove_blocking_elements(driver):
    try:
        js = r"""
        (function(){
            try{ var sels = document.querySelectorAll('[class*="overlay"], [class*="modal"], [class*="popup"], .loading, .spinner, [data-testid="overlay"]'); sels.forEach(function(e){ e.style.display='none'; e.style.pointerEvents='none'; }); }catch(e){}
            try{ var all = document.querySelectorAll('*'); for(var i=0;i<all.length;i++){ var el = all[i]; var cs = window.getComputedStyle(el); var z = parseInt(cs.zIndex) || 0; if(z>999){ el.style.pointerEvents='none'; el.style.visibility='hidden'; } } }catch(e){}
        })();
        """
        driver.execute_script(js)
        time.sleep(0.12)
    except Exception:
        pass


def safe_click(driver, el):
    try:
        el.click()
        return True
    except Exception:
        try:
            remove_blocking_elements(driver)
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            time.sleep(0.08)
            driver.execute_script("arguments[0].click();", el)
            return True
        except Exception:
            try:
                actions = ActionChains(driver)
                actions.move_to_element(el).click().perform()
                return True
            except Exception:
                return False


def safe_set_value(driver, el, value):
    try:
        remove_blocking_elements(driver)
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        except Exception:
            pass
        time.sleep(0.06)
        try:
            el.click()
        except Exception:
            pass
        try:
            driver.execute_script("arguments[0].focus();", el)
        except Exception:
            pass
        time.sleep(0.04)

        # try human_type from module if present
        try:
            from functions import human_type as _human_type
        except Exception:
            _human_type = None

        if _human_type:
            try:
                _human_type(driver, el, str(value))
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

        try:
            val = el.get_attribute('value') or ''
            if str(value) == val:
                driver.execute_script("arguments[0].dispatchEvent(new Event('input')); arguments[0].dispatchEvent(new Event('change'));", el)
                return True
        except Exception:
            pass

        try:
            driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input')); arguments[0].dispatchEvent(new Event('change'));", el, str(value))
            time.sleep(0.05)
            val = el.get_attribute('value') or ''
            if str(value) == val:
                return True
        except Exception:
            pass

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
    end = time.time() + timeout
    last_exc = None

    def _search_in_current_context():
        try:
            el = driver.find_element(By.XPATH, xpath)
            return el
        except Exception:
            return None

    def _search_frames_recursively(depth=0):
        nonlocal last_exc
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
                    el = _search_frames_recursively(depth + 1)
                    if el:
                        return el
            except Exception as e:
                last_exc = e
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
    try:
        sel = Select(el)
    except Exception as e:
        raise e

    val = str(value).strip()
    try:
        sel.select_by_visible_text(val)
        return True
    except Exception:
        pass
    try:
        sel.select_by_value(val)
        return True
    except Exception:
        pass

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

    try:
        driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'))", el, val)
        return True
    except Exception:
        pass

    return False


def setup_driver(driver_path):
    """Setup Chrome WebDriver"""
    try:
        service = Service(driver_path)
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        wait = WebDriverWait(driver, 20)
        print("✅ WebDriver initialized successfully")
        return driver, wait
    except Exception as e:
        print(f"❌ Error setting up driver: {str(e)}")
        return None, None

def save_cookies(driver, cookies_file):
    """Save current session cookies to file"""
    try:
        cookies = driver.get_cookies()
        with open(cookies_file, 'w') as f:
            json.dump(cookies, f, indent=2)
        print("✅ Cookies saved successfully")
        return True
    except Exception as e:
        print(f"❌ Error saving cookies: {str(e)}")
        return False

def load_cookies(driver, wait, base_url, cookies_file):
    """Load cookies from file"""
    try:
        if os.path.exists(cookies_file):
            with open(cookies_file, 'r') as f:
                cookies = json.load(f)
            driver.get(base_url)
            time.sleep(2)
            for cookie in cookies:
                try:
                    driver.add_cookie(cookie)
                except Exception as e:
                    print(f"⚠️ Could not add cookie: {cookie.get('name', 'Unknown')} - {str(e)}")
            driver.refresh()
            time.sleep(3)
            print("✅ Cookies loaded successfully")
            return True
        else:
            print("ℹ️ No cookies file found, will need to login")
            return False
    except Exception as e:
        print(f"❌ Error loading cookies: {str(e)}")
        return False

def is_user_logged_in(driver, wait):
    """Check if user is truly logged in with comprehensive verification"""
    print("🔍 Verifying login status...")
    
    try:
        # Method 1: Check current URL patterns
        current_url = driver.current_url.lower()
        print(f"   📍 Current URL: {current_url}")
        
        # If we're on login page, definitely not logged in
        if any(keyword in current_url for keyword in ['login', 'signin', 'sign-in', 'auth']):
            print("   ❌ Still on login/auth page")
            return False
        
        # Method 2: Look for logout/account elements (strong indicators of being logged in)
        logged_in_indicators = [
            # MOST IMPORTANT: P-Bandai specific "MY PAGE" button (replaces Sign In when logged in)
            "//*[@id='app']/div/div[1]/header/div[1]/div[1]/div/div[2]/ul/li[1]/a/p[contains(text(), 'MY PAGE')]",
            "//p[contains(text(), 'MY PAGE') or contains(text(), 'My Page') or contains(text(), 'MYPAGE')]",
            
            # Logout buttons/links
            "//a[contains(@href, 'logout') or contains(text(), 'Logout') or contains(text(), 'LOGOUT') or contains(text(), 'Sign Out') or contains(text(), 'SIGN OUT')]",
            "//button[contains(text(), 'Logout') or contains(text(), 'LOGOUT') or contains(text(), 'Sign Out') or contains(text(), 'SIGN OUT')]",
            
            # Account/Profile links
            "//a[contains(@href, 'account') or contains(@href, 'profile') or contains(@href, 'mypage')]",
            "//a[contains(text(), 'Account') or contains(text(), 'Profile') or contains(text(), 'My Account')]",
            
            # User name/avatar displays
            "//div[contains(@class, 'user-info') or contains(@class, 'account-info') or contains(@class, 'profile')]",
            "//span[contains(@class, 'username') or contains(@class, 'user-name')]",
            
            # P-Bandai specific indicators
            "//div[contains(@class, 'header-user')]",
            "//div[contains(@class, 'user-menu')]"
        ]
        
        for indicator in logged_in_indicators:
            try:
                elements = driver.find_elements(By.XPATH, indicator)
                for element in elements:
                    if element.is_displayed() and element.is_enabled():
                        element_text = element.text.strip()
                        element_href = element.get_attribute('href') or ''
                        print(f"   ✅ Found login indicator: {element_text} | {element_href}")
                        return True
            except Exception as e:
                continue
        
        # Method 3: Look for "Sign In" button/text (indicates NOT logged in)
        # If "Sign In" is still visible, user is NOT logged in
        sign_in_indicators = [
            "//p[contains(text(), 'Sign In') or contains(text(), 'SIGN IN') or contains(text(), 'sign in')]",
            "//*[@id='app']/div/div[1]/header/div[1]/div[1]/div/div[2]/ul/li[1]/a/p[contains(text(), 'Sign In') or contains(text(), 'SIGN IN')]",
            "//a[contains(text(), 'Sign In') or contains(text(), 'SIGN IN') or contains(text(), 'Login') or contains(text(), 'LOGIN')]",
            "//button[contains(text(), 'Sign In') or contains(text(), 'SIGN IN') or contains(text(), 'Login') or contains(text(), 'LOGIN')]"
        ]
        
        for indicator in sign_in_indicators:
            try:
                elements = driver.find_elements(By.XPATH, indicator)
                for element in elements:
                    if element.is_displayed():
                        element_text = element.text.strip()
                        print(f"   ❌ Found 'Sign In' button - not logged in: {element_text}")
                        return False
            except Exception:
                continue
        
        # Method 4: Look for login form (indicates NOT logged in)
        login_form_indicators = [
            "//input[@type='email']",
            "//input[@type='password']",
            "//form[contains(@class, 'login') or contains(@class, 'signin')]"
        ]
        
        for indicator in login_form_indicators:
            try:
                elements = driver.find_elements(By.XPATH, indicator)
                for element in elements:
                    if element.is_displayed():
                        print(f"   ❌ Found login form element - not logged in")
                        return False
            except Exception:
                continue
        
        # Method 5: Try to access account-specific content
        print("   🔍 Testing access to account-specific areas...")
        
        # Try to find cart/wishlist (usually requires login)
        account_specific_elements = [
            "//*[@id='app']/div/div[1]/header/div[1]/div[2]/div/div[2]/ul/li[2]",
            "//a[contains(@href, 'cart') or contains(@href, 'wishlist')]",
            "//div[contains(@class, 'cart') and contains(@class, 'count')]",
            "//span[contains(@class, 'cart-count') or contains(@class, 'cart-items')]"
        ]
        
        account_elements_found = 0
        for element_xpath in account_specific_elements:
            try:
                elements = driver.find_elements(By.XPATH, element_xpath)
                for element in elements:
                    if element.is_displayed():
                        account_elements_found += 1
                        print(f"   ✅ Found account-specific element")
                        break
            except Exception:
                continue
        
        if account_elements_found >= 1:
            print("   ✅ Found account-specific elements - likely logged in")
            return True
        
        # Method 6: Check page title
        page_title = driver.title.lower()
        if any(keyword in page_title for keyword in ['login', 'signin', 'sign in', 'authentication']):
            print(f"   ❌ Page title indicates login page: {page_title}")
            return False
        
        # If we reach here, status is unclear - be conservative
        print("   ⚠️ Login status unclear - assuming NOT logged in for safety")
        return False
        
    except Exception as e:
        print(f"   ❌ Error checking login status: {e}")
        return False

import pyperclip
from selenium.webdriver.common.action_chains import ActionChains

def login(driver, wait, base_url, email, password):
    """Enhanced login with clipboard method to avoid typing issues

    Note: parameter renamed to `email` (was `username`).
    """
    max_login_attempts = 3
    attempt = 0
    
    while attempt < max_login_attempts:
        attempt += 1
        print(f"\n🔐 Login Attempt {attempt}/{max_login_attempts}")
        print("=" * 50)
        
        try:
            # First check if already logged in
            if is_user_logged_in(driver, wait):
                print("✅ User is already logged in!")
                try:
                    save_cookies(driver, COOKIES_FILE)
                    print("✅ Cookies saved/updated for existing session")
                except Exception:
                    pass
                return True
            
            print("🔐 Starting login process...")
            
            # Navigate to main website first
            print("🌐 Navigating to base URL...")
            driver.get(base_url)
            time.sleep(3)
            
            # Check again if we're logged in after navigation
            if is_user_logged_in(driver, wait):
                print("✅ Already logged in after navigation!")
                try:
                    save_cookies(driver, COOKIES_FILE)
                    print("✅ Cookies saved/updated for existing session")
                except Exception:
                    pass
                return True
            
            # Click the Sign In button using specific xpath
            print("🖱️ Looking for Sign In button...")
            sign_in_clicked = False
            
            sign_in_xpaths = [
                # P-Bandai specific Sign In button
                "//*[@id='app']/div/div[1]/header/div[1]/div[1]/div/div[2]/ul/li[1]/a/p",
                "//div[@id='app']/div/div/header/div/div/div/div[2]/ul/li/a/p",
                
                # Generic sign in selectors
                "//a[contains(text(), 'Sign In') or contains(text(), 'SIGN IN') or contains(text(), 'Login') or contains(text(), 'LOGIN')]",
                "//button[contains(text(), 'Sign In') or contains(text(), 'SIGN IN') or contains(text(), 'Login') or contains(text(), 'LOGIN')]",
                "//div[contains(@class, 'sign-in') or contains(@class, 'login')]//a",
                "//nav//a[contains(@href, 'login') or contains(@href, 'signin')]"
            ]
            
            for i, xpath in enumerate(sign_in_xpaths, 1):
                try:
                    print(f"   Trying sign-in xpath {i}...")
                    sign_in_button = wait.until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    driver.execute_script("arguments[0].scrollIntoView(true);", sign_in_button)
                    time.sleep(1)
                    sign_in_button.click()
                    print(f"✅ Sign In button clicked using xpath {i}")
                    sign_in_clicked = True
                    break
                except Exception as e:
                    print(f"   ❌ Xpath {i} failed: {e}")
                    continue
            
            if not sign_in_clicked:
                print("❌ Could not find Sign In button")
                time.sleep(5)  # Wait and try again
                continue
            
            # Wait for login page to load
            print("⏳ Waiting for login page to load...")
            time.sleep(5)
            
            # Verify we're on login page
            current_url = driver.current_url.lower()
            if 'login' not in current_url and 'signin' not in current_url:
                print("⚠️ May not be on login page, but continuing...")
            
            # HUMAN-TYPING FIRST APPROACH to avoid Chrome profile autofill
            print(f"📧 Entering email using human-typing method: {email}")
            email_entered = False
            email_selectors = [
                ("xpath", "//input[@id='e-mail_address']"),
                ("xpath", "//div[@id='app']/div/main/div[2]/div/div[2]/div/div/div/div/div/form/div/input"),
                ("id", "e-mail_address"),
                ("id", "email"),
                ("xpath", "//input[@type='email']"),
                ("xpath", "//input[@name='email']"),
                ("css", "input[type='email']"),
                ("css", "input[name='email']")
            ]

            # helper: human-like typing to avoid autofill/autocomplete replacing value
            def human_type(el, text, min_delay=0.05, max_delay=0.16):
                for ch in text:
                    try:
                        el.send_keys(ch)
                    except Exception:
                        driver.execute_script("arguments[0].value = arguments[0].value + arguments[1];", el, ch)
                    time.sleep(random.uniform(min_delay, max_delay))
                # dispatch events
                driver.execute_script("""
                    arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
                    arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                """, el)

            for i, (selector_type, selector) in enumerate(email_selectors, 1):
                try:
                    print(f"   Trying email selector {i} ({selector_type}): {selector}")
                    if selector_type == "xpath":
                        email_field = wait.until(EC.presence_of_element_located((By.XPATH, selector)))
                    elif selector_type == "id":
                        email_field = wait.until(EC.presence_of_element_located((By.ID, selector)))
                    elif selector_type == "css":
                        email_field = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))

                    # Scroll to field
                    driver.execute_script("arguments[0].scrollIntoView(true);", email_field)
                    time.sleep(0.3)

                    # Disable autofill/autocomplete on element and form
                    try:
                        driver.execute_script("""
                            var el = arguments[0];
                            try { el.setAttribute('autocomplete','off'); } catch(e){}
                            try { el.setAttribute('autocorrect','off'); } catch(e){}
                            try { el.setAttribute('autocapitalize','off'); } catch(e){}
                            try { el.setAttribute('spellcheck','false'); } catch(e){}
                            var frm = el.form || el.closest('form');
                            if(frm) { try { frm.setAttribute('autocomplete','off'); } catch(e){} }
                        """, email_field)
                    except Exception:
                        pass

                    # Dismiss any browser autofill popup (escape) then clear value
                    try:
                        email_field.click()
                        time.sleep(0.15)
                        email_field.send_keys(Keys.ESCAPE)
                        time.sleep(0.1)
                        driver.execute_script("arguments[0].value = '';", email_field)
                        time.sleep(0.15)
                    except Exception:
                        try:
                            email_field.clear()
                        except Exception:
                            pass

                    # Human-type the email slowly
                            human_type(email_field, str(email))
                    time.sleep(0.2)
                    entered_value = driver.execute_script("return arguments[0].value;", email_field)
                    print(f"   Typing result: '{entered_value}'")
                    if entered_value == str(email):
                        print(f"✅ Email correctly entered via human-typing: {email}")
                        email_entered = True
                        break

                    # if typing failed (site overwrote), fall back to clipboard/JS methods
                    print(f"   ❌ Human-typing did not stick for selector {i}, falling back...")

                    # CLIPBOARD fallback
                    try:
                        pyperclip.copy(str(email))
                        time.sleep(0.3)
                        email_field.click()
                        time.sleep(0.2)
                        actions = ActionChains(driver)
                        actions.key_down(Keys.CONTROL).send_keys('a').key_up(Keys.CONTROL).perform()
                        time.sleep(0.15)
                        actions.send_keys(Keys.DELETE).perform()
                        time.sleep(0.15)
                        actions.key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
                        time.sleep(0.5)
                        entered_value = driver.execute_script("return arguments[0].value;", email_field)
                        if entered_value == str(email):
                            print(f"✅ Email entered via clipboard fallback: {email}")
                            email_entered = True
                            break
                    except Exception:
                        pass

                    # JS direct set fallback
                    try:
                        driver.execute_script("arguments[0].value = ''; arguments[0].focus();", email_field)
                        time.sleep(0.1)
                        driver.execute_script(f"arguments[0].value = '{email}';", email_field)
                        driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true })); arguments[0].dispatchEvent(new Event('change', { bubbles: true }));", email_field)
                        time.sleep(0.2)
                        entered_value = driver.execute_script("return arguments[0].value;", email_field)
                        if entered_value == str(email):
                            print(f"✅ Email entered via JS fallback: {email}")
                            email_entered = True
                            break
                    except Exception:
                        pass

                except Exception as e:
                    print(f"   ❌ Email selector {i} failed: {e}")
                    continue
            
            if not email_entered:
                print("❌ Could not enter email with any method")
                print("🔧 Trying MANUAL TYPING as last resort...")
                
                # LAST RESORT: Slow manual typing
                for i, (selector_type, selector) in enumerate(email_selectors[:3], 1):  # Try top 3 selectors
                    try:
                        if selector_type == "xpath":
                            email_field = driver.find_element(By.XPATH, selector)
                        elif selector_type == "id":
                            email_field = driver.find_element(By.ID, selector)
                        elif selector_type == "css":
                            email_field = driver.find_element(By.CSS_SELECTOR, selector)
                        
                        # Ultra slow manual typing
                        email_field.click()
                        time.sleep(1)
                        
                        # Clear field
                        email_field.send_keys(Keys.CONTROL + "a")
                        time.sleep(0.5)
                        email_field.send_keys(Keys.DELETE)
                        time.sleep(1)
                        
                        # Type very slowly
                        print(f"   ⌨️ Ultra-slow typing email...")
                        for j, char in enumerate(str(email)):
                            email_field.send_keys(char)
                            time.sleep(0.2)  # Very slow typing
                            if (j + 1) % 5 == 0:  # Every 5 characters, check
                                current = driver.execute_script("return arguments[0].value;", email_field)
                                print(f"     Progress: '{current}'")
                        
                        final_value = driver.execute_script("return arguments[0].value;", email_field)
                        if final_value == str(email):
                            print(f"✅ Email entered via ultra-slow typing: {email}")
                            email_entered = True
                            break
                            
                    except Exception:
                        continue
            
            if not email_entered:
                print("❌ ALL EMAIL INPUT METHODS FAILED!")
                time.sleep(5)
                continue
            
            # Enter password using similar approach
            print("🔒 Entering password using clipboard method...")
            password_entered = False
            password_selectors = [
                ("xpath", "//input[@id='password']"),
                ("xpath", "//div[@id='app']/div/main/div[2]/div/div[2]/div/div/div/div/div/form/div[2]/div/input"),
                ("xpath", "//div[2]/div/input"),
                ("id", "password"),
                ("xpath", "//input[@type='password']"),
                ("xpath", "//input[@name='password']"),
                ("css", "input[type='password']"),
                ("css", "input[name='password']")
            ]
            
            for i, (selector_type, selector) in enumerate(password_selectors, 1):
                try:
                    if selector_type == "xpath":
                        password_field = driver.find_element(By.XPATH, selector)
                    elif selector_type == "id":
                        password_field = driver.find_element(By.ID, selector)
                    elif selector_type == "css":
                        password_field = driver.find_element(By.CSS_SELECTOR, selector)
                    
                    # Try clipboard method for password
                    try:
                        pyperclip.copy(str(password))
                        time.sleep(0.5)
                        
                        password_field.click()
                        time.sleep(0.5)
                        
                        # Clear and paste
                        actions = ActionChains(driver)
                        actions.key_down(Keys.CONTROL).send_keys('a').key_up(Keys.CONTROL).perform()
                        time.sleep(0.3)
                        actions.send_keys(Keys.DELETE).perform()
                        time.sleep(0.5)
                        actions.key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
                        time.sleep(1)
                        
                        # Verify password (by length since it's hidden)
                        entered_length = len(driver.execute_script("return arguments[0].value;", password_field))
                        if entered_length == len(str(password)):
                            print(f"✅ Password entered via clipboard (length: {entered_length})")
                            password_entered = True
                            break
                        else:
                            raise Exception("Password length mismatch")
                            
                    except Exception:
                        # Fallback to JavaScript for password
                        driver.execute_script(f"arguments[0].value = '{password}';", password_field)
                        driver.execute_script("""
                            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
                            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                        """, password_field)
                        
                        entered_length = len(driver.execute_script("return arguments[0].value;", password_field))
                        if entered_length == len(str(password)):
                            print(f"✅ Password entered via JavaScript (length: {entered_length})")
                            password_entered = True
                            break
                            
                except Exception as e:
                    print(f"   ❌ Password selector {i} failed: {e}")
                    continue
            
            if not password_entered:
                print("❌ Could not enter password")
                time.sleep(5)
                continue
            
            # Clear clipboard for security
            try:
                pyperclip.copy("")
            except:
                pass
            
            # Click sign in button - comprehensive search
            print("🖱️ Looking for sign in submit button...")
            signin_clicked = False
            signin_selectors = [
                ("xpath", "//button[@id='sign-in']"),
                ("xpath", "//*[@id='sign-in']"),
                ("xpath", "//div[@id='app']/div/main/div[2]/div/div[2]/div/div/div/div/div/form/button"),
                ("xpath", "(.//*[normalize-space(text()) and normalize-space(.)='Required'])[2]/following::button[3]"),
                ("xpath", "(.//*[normalize-space(text()) and normalize-space(.)='Hide'])[1]/following::button[3]"),
                ("xpath", "//button[contains(text(), 'Sign In') or contains(text(), 'SIGN IN') or contains(text(), 'Login') or contains(text(), 'LOGIN')]"),
                ("xpath", "//form//button[@type='submit']"),
                ("xpath", "//form//input[@type='submit']"),
                ("css", "button[type='submit']"),
                ("css", "input[type='submit']")
            ]
            
            for i, (selector_type, selector) in enumerate(signin_selectors, 1):
                try:
                    print(f"   Trying signin selector {i} ({selector_type})...")
                    
                    if selector_type == "xpath":
                        signin_button = driver.find_element(By.XPATH, selector)
                    elif selector_type == "css":
                        signin_button = driver.find_element(By.CSS_SELECTOR, selector)
                    
                    # Scroll to button and try to click
                    driver.execute_script("arguments[0].scrollIntoView(true);", signin_button)
                    time.sleep(1)
                    
                    # Try regular click first
                    try:
                        signin_button.click()
                        print(f"✅ Sign in button clicked using selector {i}")
                        signin_clicked = True
                        break
                    except Exception:
                        # Try JavaScript click
                        try:
                            driver.execute_script("arguments[0].click();", signin_button)
                            print(f"✅ Sign in button clicked with JavaScript using selector {i}")
                            signin_clicked = True
                            break
                        except Exception:
                            continue
                            
                except Exception as e:
                    print(f"   ❌ Selector {i} failed: {e}")
                    continue
            
            if not signin_clicked:
                print("❌ Could not click sign in button")
                time.sleep(5)
                continue
            
            # Wait for login to process
            print("⏳ Waiting for login to complete...")
            time.sleep(8)
            
            # COMPREHENSIVE LOGIN VERIFICATION
            print("🔍 Verifying login success...")
            login_verification_attempts = 0
            max_verification_attempts = 6
            
            while login_verification_attempts < max_verification_attempts:
                login_verification_attempts += 1
                print(f"   Verification attempt {login_verification_attempts}/{max_verification_attempts}")
                
                if is_user_logged_in(driver, wait):
                    print("🎉 LOGIN SUCCESSFUL - USER IS VERIFIED AS LOGGED IN!")
                    try:
                        save_cookies(driver, COOKIES_FILE)
                        print("✅ Cookies saved after successful login")
                    except Exception:
                        pass
                    return True
                
                print(f"   ❌ Not logged in yet, waiting 3 seconds...")
                time.sleep(3)
            
            print(f"❌ Login attempt {attempt} failed verification")
            time.sleep(5)
            
        except Exception as e:
            print(f"❌ Login attempt {attempt} error: {str(e)}")
            time.sleep(5)
    
    print("❌ All login attempts failed!")
    print("🔧 MANUAL LOGIN REQUIRED!")
    print("=" * 50)
    print("Please login manually in the browser window.")
    print("The bot will wait and verify your manual login.")
    print("=" * 50)
    
    # Wait for manual login with continuous verification
    manual_login_timeout = 10  # 5 minutes
    start_time = time.time()
    
    while (time.time() - start_time) < manual_login_timeout:
        print("🔍 Checking for manual login...")
        if is_user_logged_in(driver, wait):
            print("🎉 MANUAL LOGIN DETECTED AND VERIFIED!")
            try:
                save_cookies(driver, COOKIES_FILE)
                print("✅ Cookies saved after manual login")
            except Exception:
                pass
            return True
        
        print("⏳ Waiting for manual login... (Press Ctrl+C to skip)")
        try:
            time.sleep(10)
        except KeyboardInterrupt:
            print("\n⛔ Manual login wait cancelled by user")
            break
    
    print("❌ LOGIN FAILED - Bot cannot proceed without login")
    return False


def search_product(driver, wait, product_url):
    """Navigate to product page"""
    try:
        if product_url.startswith('http'):
            print(f"🔍 Navigating to product: {product_url}")
            driver.get(product_url)
        else:
            print(f"🔍 Searching for product: {product_url}")
            # Try to find search box
            search_selectors = [
                "input[type='search']",
                ".search-input", 
                "#search",
                "input[name='search']"
            ]
            
            search_box = None
            for selector in search_selectors:
                try:
                    search_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    break
                except TimeoutException:
                    continue
            
            if not search_box:
                print("❌ Could not find search box")
                return False
            
            search_box.clear()
            search_box.send_keys(product_url)
            search_box.send_keys(Keys.RETURN)
            
            time.sleep(3)
            
            # Click first search result
            try:
                first_result = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".product-item a, .search-result a, .product a"))
                )
                first_result.click()
            except TimeoutException:
                print("❌ No search results found")
                return False
        
        time.sleep(3)
        print("✅ Product page loaded")
        return True
        
    except Exception as e:
        print(f"❌ Error loading product: {str(e)}")
        return False

def read_products_csv(csv_file):
    """Read products from CSV file"""
    try:
        products = []
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                products.append({
                    'product_url': row.get('product_url', '').strip(),
                    'quantity': int(row.get('quantity', 1))
                })
        
        print(f"✅ Loaded {len(products)} products from CSV")
        return products
        
    except Exception as e:
        print(f"❌ Error reading CSV: {str(e)}")
        return []
# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def init_csv_files():
    """Initialize CSV files with headers if they don't exist"""
    
    # Quantity tracking CSV
    if not os.path.exists(QUANTITY_CSV):
        quantity_df = pd.DataFrame(columns=[
            'product_url', 'product_name', 'demand_quantity', 
            'available_quantity', 'quantity_purchased', 'remaining_quantity', 
            'timestamp', 'status'
        ])
        quantity_df.to_csv(QUANTITY_CSV, index=False)
        logger.info(f"Created new file: {QUANTITY_CSV}")
    else:
        logger.info(f"File exists: {QUANTITY_CSV}")
    
    # Product bought CSV
    if not os.path.exists(PRODUCT_BOUGHT_CSV):
        bought_df = pd.DataFrame(columns=[
            'product_url', 'product_name', 'quantity_purchased', 
            'timestamp', 'status'
        ])
        bought_df.to_csv(PRODUCT_BOUGHT_CSV, index=False)
        logger.info(f"Created new file: {PRODUCT_BOUGHT_CSV}")
    else:
        logger.info(f"File exists: {PRODUCT_BOUGHT_CSV}")
    
    # Remaining products CSV
    if not os.path.exists(REMAINING_PRODUCTS_CSV):
        remaining_df = pd.DataFrame(columns=[
            'product_url', 'product_name', 'demand_quantity', 
            'reason', 'timestamp', 'retry_count'
        ])
        remaining_df.to_csv(REMAINING_PRODUCTS_CSV, index=False)
        logger.info(f"Created new file: {REMAINING_PRODUCTS_CSV}")
    else:
        logger.info(f"File exists: {REMAINING_PRODUCTS_CSV}")
    
    # Log existing data counts
    try:
        bought_df = pd.read_csv(PRODUCT_BOUGHT_CSV)
        remaining_df = pd.read_csv(REMAINING_PRODUCTS_CSV)
        logger.info(f"Found {len(bought_df)} already bought products")
        logger.info(f"Found {len(remaining_df)} remaining products")
    except Exception as e:
        logger.error(f"Error reading existing CSV files: {e}")

def get_current_quantity(driver):
    """Get current quantity from the quantity display element"""
    try:
        wait = WebDriverWait(driver, 10)
        quantity_element = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".c-input-quantity__num"))
        )
        return int(quantity_element.text.strip())
    except (TimeoutException, ValueError):
        logger.error("Could not get current quantity")
        return 1  # Default quantity

def adjust_quantity(driver, target_quantity):
    """Adjust product quantity using plus/minus buttons"""
    wait = WebDriverWait(driver, 10)
    current_quantity = get_current_quantity(driver)
    logger.info(f"Current quantity: {current_quantity}, Target: {target_quantity}")
    
    max_attempts = 50  # Prevent infinite loop
    attempts = 0
    
    while current_quantity != target_quantity and attempts < max_attempts:
        try:
            if current_quantity < target_quantity:
                # Click plus button
                plus_button = wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//*[@id='app']/div/div[2]/div/div[1]/div[2]/div/div/form/div[1]/div/button[2]"))
                )
                plus_button.click()
                time.sleep(0.5)  # Small delay between clicks
                
            elif current_quantity > target_quantity:
                # Click minus button
                minus_button = wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//*[@id='app']/div/div[2]/div/div[1]/div[2]/div/div/form/div[1]/div/button[1]"))
                )
                minus_button.click()
                time.sleep(0.5)  # Small delay between clicks
            
            # Update current quantity
            time.sleep(0.3)  # Wait for UI update
            new_quantity = get_current_quantity(driver)
            
            # Check if quantity changed (hit maximum limit)
            if new_quantity == current_quantity and current_quantity < target_quantity:
                logger.info(f"Hit maximum quantity limit at: {current_quantity}")
                return current_quantity
            
            current_quantity = new_quantity
            attempts += 1
            
        except (TimeoutException, ElementClickInterceptedException) as e:
            logger.error(f"Error adjusting quantity: {e}")
            break
    
    logger.info(f"Final quantity set to: {current_quantity}")
    return current_quantity

def check_product_status(driver):
    """Check if product is in stock, pre-order, or out of stock"""
    try:
        # Check for stock status element
        status_element = driver.find_element(By.XPATH, "//*[@id='app']/div/div[2]/div/div[1]/div[2]/div/div/ul/li")
        status_text = status_element.text.lower()
        
        if "out of stock" in status_text or "sold out" in status_text:
            return "out_of_stock"
        elif "pre-order" in status_text:
            return "pre_order"
        else:
            return "in_stock"
            
    except NoSuchElementException:
        # If no status element, assume in stock
        return "in_stock"

def add_to_cart(driver):
    """Add product to cart"""
    try:
        wait = WebDriverWait(driver, 10)
        add_to_cart_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//*[@id='app']/div/div[2]/div/div[1]/div[2]/div/div/form/div[2]/button"))
        )
        
        # Check if button is disabled or has specific text indicating unavailability
        button_text = add_to_cart_button.text.lower()
        if "disabled" in add_to_cart_button.get_attribute("class") or "coming soon" in button_text:
            return False
        
        add_to_cart_button.click()
        time.sleep(2)  # Wait for cart update
        return True
        
    except (TimeoutException, ElementClickInterceptedException) as e:
        logger.error(f"Could not add to cart: {e}")
        return False

def get_product_name(driver):
    """Extract product name from page"""
    try:
        # Try common selectors for product title
        selectors = ["h1", ".product-title", ".product-name", "h2"]
        for selector in selectors:
            try:
                element = driver.find_element(By.CSS_SELECTOR, selector)
                if element.text.strip():
                    return element.text.strip()
            except NoSuchElementException:
                continue
        return "Unknown Product"
    except:
        return "Unknown Product"

def save_to_csv(csv_path, data):
    """Save data to CSV file"""
    try:
        # Only keep product_url and retry_count for remaining_products.csv
        if csv_path == REMAINING_PRODUCTS_CSV:
            product_url = data.get('product_url')
            retry_count = data.get('retry_count', 0)
            columns = ['product_url', 'retry_count']
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                if product_url in df['product_url'].values:
                    # Increment retry_count for existing product_url
                    df.loc[df['product_url'] == product_url, 'retry_count'] += 1
                else:
                    new_row = pd.DataFrame([{'product_url': product_url, 'retry_count': retry_count}])
                    df = pd.concat([df, new_row], ignore_index=True)
                df = df[columns]
                df.to_csv(csv_path, index=False)
            else:
                pd.DataFrame([{'product_url': product_url, 'retry_count': retry_count}], columns=columns).to_csv(csv_path, index=False)
            logger.info(f"Data saved to {csv_path}")
            return
        # Only keep product_url and quantity_purchased for quantity_of_products.csv
        elif csv_path == QUANTITY_CSV:
            data = {
                'product_url': data.get('product_url'),
                'quantity_purchased': data.get('quantity_purchased', 0)
            }
            columns = ['product_url', 'quantity_purchased']
        # Only keep product_url and quantity_purchased for product_bought.csv
        elif csv_path == PRODUCT_BOUGHT_CSV:
            data = {
                'product_url': data.get('product_url'),
                'quantity_purchased': data.get('quantity_purchased', 0)
            }
            columns = ['product_url', 'quantity_purchased']
        else:
            columns = None
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            new_row = pd.DataFrame([data])
            df = pd.concat([df, new_row], ignore_index=True)
            if columns:
                df = df[columns]
            df.to_csv(csv_path, index=False)
        else:
            pd.DataFrame([data], columns=columns).to_csv(csv_path, index=False)
        logger.info(f"Data saved to {csv_path}")
    except Exception as e:
        logger.error(f"Error saving to CSV {csv_path}: {e}")

def is_product_already_bought(product_url):
    """Check if product is already in bought products CSV"""
    try:
        if os.path.exists(PRODUCT_BOUGHT_CSV):
            df = pd.read_csv(PRODUCT_BOUGHT_CSV)
            return product_url in df['product_url'].values
        return False
    except:
        return False

def process_single_product(driver, product_url, demand_quantity, product_name=None):
    """Process a single product through the purchase flow"""
    logger.info(f"Processing product: {product_url}")
    
    # Check if already bought
    if is_product_already_bought(product_url):
        logger.info(f"Product already bought, skipping: {product_url}")
        return "already_bought"
    
    try:
        # Navigate to product
        driver.get(product_url)
        time.sleep(3)  # Wait for page load
        
        # Get product name if not provided
        if not product_name:
            product_name = get_product_name(driver)
        
        # Check product status
        status = check_product_status(driver)
        logger.info(f"Product status: {status}")
        
        if status == "out_of_stock":
            # Save to remaining products
            remaining_data = {
                'product_url': product_url,
                'retry_count': 0
            }
            save_to_csv(REMAINING_PRODUCTS_CSV, remaining_data)
            return "out_of_stock"
        
        # Adjust quantity
        available_quantity = adjust_quantity(driver, demand_quantity)
        quantity_purchased = min(available_quantity, demand_quantity)
        remaining_quantity = demand_quantity - quantity_purchased
        
        # Save quantity information
        quantity_data = {
            'product_url': product_url,
            'product_name': product_name,
            'demand_quantity': demand_quantity,
            'available_quantity': available_quantity,
            'quantity_purchased': quantity_purchased,
            'remaining_quantity': remaining_quantity,
            'timestamp': datetime.now().isoformat(),
            'status': status
        }
        save_to_csv(QUANTITY_CSV, quantity_data)
        
        # Try to add to cart
        if status == "pre_order":
            # For pre-order products, check if add to cart works
            cart_success = add_to_cart(driver)
            if not cart_success:
                remaining_data = {
                    'product_url': product_url,
                    'product_name': product_name,
                    'demand_quantity': demand_quantity,
                    'reason': 'pre_order_not_available',
                    'timestamp': datetime.now().isoformat(),
                    'retry_count': 0
                }
                save_to_csv(REMAINING_PRODUCTS_CSV, remaining_data)
                return "pre_order_failed"
        else:
            cart_success = add_to_cart(driver)
        
        if cart_success:
            # Save to bought products
            bought_data = {
                'product_url': product_url,
                'product_name': product_name,
                'quantity_purchased': quantity_purchased,
                'timestamp': datetime.now().isoformat(),
                'status': 'added_to_cart'
            }
            save_to_csv(PRODUCT_BOUGHT_CSV, bought_data)
            
            # If remaining quantity > 0, add to remaining products
            if remaining_quantity > 0:
                remaining_data = {
                    'product_url': product_url,
                    'retry_count': 0
                }
                save_to_csv(REMAINING_PRODUCTS_CSV, remaining_data)
            
            return "success"
        else:
            # Add to cart failed
            remaining_data = {
                'product_url': product_url,
                'retry_count': 0
            }
            save_to_csv(REMAINING_PRODUCTS_CSV, remaining_data)
            return "cart_failed"
            
    except Exception as e:
        logger.error(f"Error processing product {product_url}: {e}")
        # Save to remaining products with error
        remaining_data = {
            'product_url': product_url,
            'retry_count': 0
        }
        save_to_csv(REMAINING_PRODUCTS_CSV, remaining_data)
        return "error"

def filter_already_bought_products(products_df):
    """Filter out products that are already bought"""
    if not os.path.exists(PRODUCT_BOUGHT_CSV):
        logger.info("No bought products file found, processing all products")
        return products_df
    
    try:
        bought_df = pd.read_csv(PRODUCT_BOUGHT_CSV)
        if bought_df.empty:
            logger.info("No products have been bought yet, processing all products")
            return products_df
        
        bought_urls = set(bought_df['product_url'].values)
        
        # Filter out already bought products
        original_count = len(products_df)
        filtered_df = products_df[~products_df['product_url'].isin(bought_urls)]
        skipped_count = original_count - len(filtered_df)
        
        logger.info(f"Total products: {original_count}")
        logger.info(f"Already bought (skipped): {skipped_count}")
        logger.info(f"Products to process: {len(filtered_df)}")
        
        if skipped_count > 0:
            skipped_products = products_df[products_df['product_url'].isin(bought_urls)]
            for _, product in skipped_products.iterrows():
                logger.info(f"Skipping already bought: {product['product_url']}")
        
        return filtered_df
        
    except Exception as e:
        logger.error(f"Error filtering bought products: {e}")
        return products_df
    
def process_product_list(driver, products_df):
    """Process a list of products"""
    # Filter out already bought products
    filtered_df = filter_already_bought_products(products_df)
    
    if filtered_df.empty:
        logger.info("All products have already been bought!")
        return []
    
    results = []
    
    # Iterate through filtered products but be resilient to accidental navigation to cart
    total = len(filtered_df)
    idx = 0
    for index, row in filtered_df.iterrows():
        product_url = row['product_url']
        demand_quantity = int(row['demand_quantity'])
        product_name = row.get('product_name', None)

        logger.info(f"Processing {idx+1}/{total}: {product_url}")

        # Ensure we are not stuck on the cart/checkout page before attempting
        cur = ''
        try:
            cur = driver.current_url or ''
        except Exception:
            cur = ''

        if any(k in cur.lower() for k in ['/cart', 'orderdetails', '/checkout', 'checkout']):
            # If we accidentally landed on cart, move directly to the product page for this item
            try:
                print(f"Detected cart/checkout page while processing list (url: {cur}). Loading product page: {product_url}")
                driver.get(product_url)
                time.sleep(2)
            except Exception as e:
                print(f"Could not navigate back to product page: {e}")

        result = process_single_product(driver, product_url, demand_quantity, product_name)
        results.append({
            'product_url': product_url,
            'result': result
        })

        logger.info(f"Product processed: {product_url} - Result: {result}")
        idx += 1
        time.sleep(1.0)  # small delay between items
    
    # After processing all products, ensure we land on the cart page to continue to checkout
    try:
        print("All products processed; navigating to cart page now...")
        try:
            import config
            base = getattr(config, 'BASE_URL', 'https://p-bandai.com')
        except Exception:
            base = 'https://p-bandai.com'
        driver.get(base.rstrip('/') + '/us/cart')
        time.sleep(3)
    except Exception:
        pass

    return results

def process_remaining_products_with_retry(driver, max_retries=5, retry_delay=30):
    """Process remaining products with retry logic"""
    retry_count = 0
    
    while retry_count < max_retries:
        if not os.path.exists(REMAINING_PRODUCTS_CSV):
            logger.info("No remaining products to process")
            break
        
        remaining_df = pd.read_csv(REMAINING_PRODUCTS_CSV)
        
        # Filter products that haven't exceeded retry limit
        remaining_df = remaining_df[remaining_df['retry_count'] < max_retries]
        
        if remaining_df.empty:
            logger.info("All remaining products have been processed or exceeded retry limit")
            break
        
        logger.info(f"Retry attempt {retry_count + 1}: Processing {len(remaining_df)} remaining products")
        
        # Clear remaining products CSV for this retry
        remaining_df_backup = remaining_df.copy()
        pd.DataFrame(columns=remaining_df.columns).to_csv(REMAINING_PRODUCTS_CSV, index=False)
        
        # Process each remaining product
        for index, row in remaining_df_backup.iterrows():
            product_url = row['product_url']
            current_retry_count = row['retry_count']
            # You may need to pass dummy values for demand_quantity/product_name if process_single_product expects them, but only product_url and retry_count are tracked now
            result = process_single_product(driver, product_url, 1, "")
            # If still failed, increment retry count
            if result not in ['success', 'already_bought']:
                updated_remaining_data = {
                    'product_url': product_url,
                    'retry_count': current_retry_count + 1
                }
                save_to_csv(REMAINING_PRODUCTS_CSV, updated_remaining_data)
            
            time.sleep(2)  # Delay between products
        
        retry_count += 1
        
        if retry_count < max_retries:
            logger.info(f"Waiting {retry_delay} seconds before next retry...")
            time.sleep(retry_delay)

def run_full_process(driver, demand_csv_path):
    """Run the complete purchase process"""
    # Initialize CSV files
    init_csv_files()
    
    # Load demand products
    try:
        demand_df = pd.read_csv(demand_csv_path)
        logger.info(f"Loaded {len(demand_df)} products from demand list: {demand_csv_path}")
    except FileNotFoundError:
        logger.error(f"Demand CSV file not found: {demand_csv_path}")
        logger.info("Please ensure your demand CSV file exists with columns: product_url, demand_quantity, product_name")
        return
    except Exception as e:
        logger.error(f"Error reading demand CSV: {e}")
        return
    
    # Check if demand CSV has required columns
    required_columns = ['product_url', 'demand_quantity']
    missing_columns = [col for col in required_columns if col not in demand_df.columns]
    if missing_columns:
        logger.error(f"Missing required columns in demand CSV: {missing_columns}")
        logger.info("Required columns: product_url, demand_quantity (product_name is optional)")
        return
    
    # Process initial product list (already bought products will be skipped)
    logger.info("Starting initial product processing...")
    results = process_product_list(driver, demand_df)
    
    if not results:
        logger.info("No new products to process - all products already bought or list was empty")
    
    # Process remaining products with retries
    logger.info("Starting retry process for remaining products...")
    process_remaining_products_with_retry(driver)
    
    logger.info("Purchase process completed!")

# Example usage functions
def start_purchase_bot(driver, demand_csv_path):
    """Simple function to start the complete purchase process"""
    logger.info("=" * 60)
    logger.info("STARTING PURCHASE BOT")
    logger.info("=" * 60)
    
    # Check if demand CSV exists
    if not os.path.exists(demand_csv_path):
        logger.error(f"Demand CSV file not found: {demand_csv_path}")
        logger.info("Creating sample demand CSV file...")
        
        # Create sample CSV
        sample_df = pd.DataFrame({
            'product_url': ['https://example.com/product1', 'https://example.com/product2'],
            'demand_quantity': [5, 3],
            'product_name': ['Sample Product 1', 'Sample Product 2']
        })
        sample_df.to_csv(demand_csv_path, index=False)
        logger.info(f"Sample file created: {demand_csv_path}")
        logger.info("Please update this file with your actual product URLs and quantities")
        return
    
    run_full_process(driver, demand_csv_path)

def buy_single_product(driver, product_url, quantity, product_name=None):
    """Simple function to buy a single product"""
    init_csv_files()
    
    logger.info("=" * 50)
    logger.info(f"BUYING SINGLE PRODUCT: {product_url}")
    logger.info("=" * 50)
    
    return process_single_product(driver, product_url, quantity, product_name)

def retry_failed_products(driver, max_retries=5, delay_minutes=30):
    """Simple function to retry failed products"""
    logger.info("=" * 50)
    logger.info("RETRYING FAILED PRODUCTS")
    logger.info("=" * 50)
    
    init_csv_files()
    process_remaining_products_with_retry(driver, max_retries, delay_minutes * 60)

def check_if_product_bought(product_url):
    """Simple function to check if product is already bought"""
    init_csv_files()  # Ensure files exist
    is_bought = is_product_already_bought(product_url)
    
    if is_bought:
        logger.info(f"Product already bought: {product_url}")
    else:
        logger.info(f"Product not bought yet: {product_url}")
    
    return is_bought

def setup_csv_files():
    """Simple function to initialize all CSV files"""
    logger.info("=" * 50)
    logger.info("SETTING UP CSV FILES")
    logger.info("=" * 50)
    
    init_csv_files()
    
    logger.info("CSV files setup completed!")
    logger.info(f"Files created/verified:")
    logger.info(f"- {QUANTITY_CSV}")
    logger.info(f"- {PRODUCT_BOUGHT_CSV}")
    logger.info(f"- {REMAINING_PRODUCTS_CSV}")

def show_purchase_status():
    """Show current status of purchases"""
    logger.info("=" * 50)
    logger.info("PURCHASE STATUS REPORT")
    logger.info("=" * 50)
    
    init_csv_files()
    
    try:
        # Read all CSV files
        bought_df = pd.read_csv(PRODUCT_BOUGHT_CSV)
        remaining_df = pd.read_csv(REMAINING_PRODUCTS_CSV)
        quantity_df = pd.read_csv(QUANTITY_CSV)
        
        logger.info(f"Total products bought: {len(bought_df)}")
        logger.info(f"Products remaining to buy: {len(remaining_df)}")
        logger.info(f"Total processing records: {len(quantity_df)}")
        
        if not bought_df.empty:
            logger.info("\nRecently bought products:")
            for _, product in bought_df.tail(5).iterrows():
                logger.info(f"- {product['product_name']} (Qty: {product['quantity_purchased']})")
        
        if not remaining_df.empty:
            logger.info(f"\nProducts still to buy:")
            for _, product in remaining_df.tail(5).iterrows():
                logger.info(f"- {product['product_name']} (Qty: {product['demand_quantity']}) - Reason: {product['reason']}")
        
    except Exception as e:
        logger.error(f"Error reading status: {e}")

def get_bought_products_list():
    """Get list of all bought products"""
    init_csv_files()
    
    try:
        bought_df = pd.read_csv(PRODUCT_BOUGHT_CSV)
        return bought_df['product_url'].tolist()
    except:
        return []

def get_remaining_products_list():
    """Get list of all remaining products"""
    init_csv_files()
    
    try:
        remaining_df = pd.read_csv(REMAINING_PRODUCTS_CSV)
        return remaining_df['product_url'].tolist()
    except:
        return []
def read_products_csv_enhanced(csv_file):
    """Enhanced CSV reader that handles both old and new format"""
    products = []
    try:
        with open(csv_file, 'r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                # Handle both old format (product_url, quantity) and new format (product_url, demand_quantity)
                product_data = {
                    'product_url': row.get('product_url', ''),
                    'demand_quantity': int(row.get('demand_quantity', row.get('quantity', 1))),
                    'product_name': row.get('product_name', '')
                }
                products.append(product_data)
        print(f"✅ Loaded {len(products)} products from {csv_file}")
        return products
    except FileNotFoundError:
        print(f"❌ CSV file not found: {csv_file}")
        return []
    except Exception as e:
        print(f"❌ Error reading CSV file: {e}")
        return []

def navigate_to_cart(driver, wait):
    """Navigate to shopping cart page"""
    try:
        print("\n🛒 Navigating to cart...")
        
        # Try to click the cart icon
        cart_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//*[@id='app']/div/div[1]/header/div[1]/div[2]/div/div[2]/ul/li[2]/div/a/img"))
        )
        cart_button.click()
        time.sleep(3)
        
        print("✅ Successfully navigated to cart")
        return True
        
    except Exception as e:
        print(f"❌ Failed to navigate to cart: {e}")
        # Alternative method - try direct URL navigation
        try:
            current_url = driver.current_url
            base_url = current_url.split('/')[0] + '//' + current_url.split('/')[2]
            cart_url = base_url + "/us/cart"  # Assuming cart URL pattern
            driver.get(cart_url)
            time.sleep(3)
            print("✅ Navigated to cart via URL")
            return True
        except:
            return False

def perform_checkout_process(driver, wait):
    """Perform checkout process (placeholder for now)"""
    print("\n💳 Starting checkout process...")
    print("🔄 Processing cart items...")
    time.sleep(2)
    
    # For now, just print message as requested
    print("=" * 60)
    print("🛒 CHECKOUT PROCESS PLACEHOLDER")
    print("=" * 60)
    print("ℹ️  Cart items are ready for checkout")
    print("ℹ️  Checkout automation will be implemented later")
    print("=" * 60)
    
    # Simulate checkout completion
    input("Press Enter to move to remaining products...")
    print("✅ Moving to process remaining products...")
    return True

def process_all_products_automated(driver, wait, csv_file="products.csv"):
    """Automated process for all products"""
    print("\n🤖 Starting Automated Product Processing...")
    print("=" * 60)
    
    # Initialize CSV files for purchase tracking
    setup_csv_files()
    
    # Load products from CSV
    products = read_products_csv_enhanced(csv_file)
    if not products:
        print("❌ No products to process")
        return
    
    print(f"📦 Processing {len(products)} products...")
    
    # Convert to DataFrame format for the purchase functions
    import pandas as pd
    products_df = pd.DataFrame(products)
    
    # Process all products (this will automatically skip already bought ones)
    print("\n🔍 Phase 1: Processing products and adding to cart...")
    results = process_product_list(driver, products_df)
    
    # Check if any products were added to cart
    successful_additions = [r for r in results if r['result'] == 'success']
    
    if successful_additions:
        print(f"\n✅ {len(successful_additions)} products added to cart!")
        
        # Navigate to cart
        if navigate_to_cart(driver, wait):
            # Perform checkout process using provided XPaths
            checkout_success = proceed_to_checkout(driver)
            
            if checkout_success:
                print("\n✅ Checkout phase completed!")
            else:
                print("\n❌ Checkout failed")
        else:
            print("\n❌ Could not access cart")
    else:
        print("\n ℹ️ No new products were added to cart")
    
    # Process remaining products
    print("\n🔄 Phase 2: Processing remaining products...")
    retry_failed_products(driver, max_retries=3, delay_minutes=5)
    
    # Show final status
    print("\n📊 Final Status Report:")
    show_purchase_status()
    
    print("\n🎉 Automated processing completed!")

def continuous_monitoring_loop(driver, wait, csv_file="products.csv"):
    """Continuous loop to monitor and purchase products"""
    max_cycles = 10  # Maximum number of monitoring cycles
    cycle_count = 0
    
    print(f"\n🔄 Starting continuous monitoring (max {max_cycles} cycles)...")
    
    while cycle_count < max_cycles:
        cycle_count += 1
        print(f"\n🔄 Monitoring Cycle {cycle_count}/{max_cycles}")
        print("=" * 50)
        
        # Check if there are any remaining products to process
        if os.path.exists(REMAINING_PRODUCTS_CSV):
            import pandas as pd
            remaining_df = pd.read_csv(REMAINING_PRODUCTS_CSV)
            
            if not remaining_df.empty:
                print(f"📦 Found {len(remaining_df)} products to retry")
                
                # Process remaining products
                retry_failed_products(driver, max_retries=1, delay_minutes=0)
                
                # Check for successful purchases
                successful_purchases = []
                for _, row in remaining_df.iterrows():
                    if not is_product_already_bought(row['product_url']):
                        # Product still not bought, keep it for next cycle
                        continue
                    else:
                        successful_purchases.append(row['product_url'])
                
                if successful_purchases:
                    print(f"✅ {len(successful_purchases)} products successfully purchased!")
                    
                    # Navigate to cart and checkout
                    if navigate_to_cart(driver, wait):
                        proceed_to_checkout(driver)
            else:
                print("✅ All products have been processed successfully!")
                break
        else:
            print("✅ No remaining products to process!")
            break
        
        # Wait before next cycle (30 seconds as requested in original requirements)
        if cycle_count < max_cycles:
            print(f"⏱️ Waiting 30 seconds before next monitoring cycle...")
            time.sleep(30)
    
    print(f"\n🏁 Monitoring completed after {cycle_count} cycles")
def proceed_to_checkout(driver, first_name=None, last_name=None, email=None, wait_for_user=True, timeout=10):
    """
    Navigate to cart, click proceed to checkout, fill billing form and complete checkout.
    Uses exact xpaths from user's captured flow.
    Returns True if successful, False otherwise.
    """
    try:
        # 1. Go to cart page first
        driver.get("https://p-bandai.com/us/cart")
        time.sleep(5)
        print("Navigated to cart page")
        
        # 2. Click proceed buttons one by one (there are 2 with same xpath)
        proceed_xpath_base = "//button[@data-bs-text-key='msg.proceedToCheckout']"
        button_clicked = False
        
        # Try clicking the first button
        try:
            first_button_xpath = f"({proceed_xpath_base})[1]"
            print(f"Trying to click first button: {first_button_xpath}")
            
            first_button = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, first_button_xpath))
            )
            
            if first_button.is_displayed() and first_button.is_enabled():
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", first_button)
                time.sleep(1)
                first_button.click()
                print("Successfully clicked first proceed button")
                time.sleep(3)
                button_clicked = True
            else:
                print("First button not clickable, trying second button...")
        except Exception as e:
            print(f"Could not click first proceed button: {e}")
        
        # If first button didn't work, try the second button
        if not button_clicked:
            try:
                second_button_xpath = f"({proceed_xpath_base})[2]"
                print(f"Trying to click second button: {second_button_xpath}")
                
                second_button = WebDriverWait(driver, timeout).until(
                    EC.element_to_be_clickable((By.XPATH, second_button_xpath))
                )
                
                if second_button.is_displayed() and second_button.is_enabled():
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", second_button)
                    time.sleep(1)
                    second_button.click()
                    print("Successfully clicked second proceed button")
                    time.sleep(3)
                    button_clicked = True
                else:
                    print("Second button also not clickable")
            except Exception as e:
                print(f"Could not click second proceed button: {e}")
        
        # If neither button worked, try all buttons with this attribute
        if not button_clicked:
            try:
                print("Trying to click any proceed button found...")
                all_buttons = driver.find_elements(By.XPATH, proceed_xpath_base)
                print(f"Found {len(all_buttons)} total proceed buttons")
                
                for i, button in enumerate(all_buttons, 1):
                    try:
                        if button.is_displayed() and button.is_enabled():
                            print(f"Clicking button #{i}")
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                            time.sleep(1)
                            button.click()
                            print(f"Successfully clicked button #{i}")
                            time.sleep(3)
                            button_clicked = True
                            break
                    except Exception as e:
                        print(f"Failed to click button #{i}: {e}")
                        continue
            except Exception as e:
                print(f"Could not find any proceed buttons: {e}")
        
        if not button_clicked:
            print("Warning: Could not click any proceed button, continuing to form...")
            # Continue anyway, maybe we can still fill the form
        
        # 3. Navigate to order details page
        driver.get("https://p-bandai.com/us/orderdetails")
        time.sleep(5)
        print("Navigated to order details page")
        
        # 4. Switch to frame index=2
        try:
            driver.switch_to.frame(2)
            print("Switched to frame index=2")
            time.sleep(2)
        except Exception as e:
            print(f"Could not switch to frame: {e}")
            return False
        # 5. Import config for form data
        import config

        # allow overrides from parameters
        cfg_first = first_name or getattr(config, 'FIRST_NAME', '')
        cfg_last = last_name or getattr(config, 'LAST_NAME', '')
        cfg_email = email or getattr(config, 'EMAIL', '')

        # 6. Fill form fields using exact manually collected xpaths
        # Use robust helpers defined below to handle iframes and tricky inputs
        form_fields = [
            ("//*[@id='CheckoutData_BillingFirstName']", cfg_first, 'input'),
            ("//*[@id='CheckoutData_BillingLastName']", cfg_last, 'input'),
            ("//*[@id='CheckoutData_Email']", cfg_email, 'input'),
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
        print("Filling billing information...")
        for xpath, value, field_type in form_fields:
            if not value:
                print(f"Skipping field {xpath} - no value provided")
                continue
            try:
                el = find_element_in_frames(driver, xpath, timeout=timeout)
                remove_blocking_elements(driver)
                if field_type == 'select':
                    try:
                        ok = try_select_by_visible_or_value(driver, el, value)
                        print(f"Selected '{value}' for {xpath}: {ok}")
                    except Exception as se:
                        print(f"Select error for {xpath}: {se}")
                else:
                    ok = safe_set_value(driver, el, value)
                    print(f"Field {xpath} filled: {ok}")
                time.sleep(0.3)
            except Exception as e:
                print(f"Could not fill field {xpath}: {e}")
                continue

        # 7. Fill card information (use alternative xpaths and try to find hosted fields)
        print("Filling card information...")
        card_fields = [
            {'xpaths': ["//*[@id='cardNum']", "//input[@name='cardnumber']", "//input[contains(@id,'cardNumber') or contains(@name,'cardNumber')]"] , 'value': getattr(config, 'CARD_NUMBER', ''), 'type': 'input'},
            {'xpaths': ["//*[@id='cardExpiryMonth']", "//*[@id='cardExpiry']", "//select[contains(@id,'Expiry') or contains(@name,'expiry')]"] , 'value': getattr(config, 'CARD_EXPIRY_MONTH', ''), 'type': 'select'},
            {'xpaths': ["//*[@id='cardExpiryYear']", "//select[contains(@id,'Year') or contains(@name,'year')]"] , 'value': getattr(config, 'CARD_EXPIRY_YEAR', ''), 'type': 'select'},
            {'xpaths': ["//*[@id='cvdNumber']", "//input[@name='cvc']", "//input[contains(@id,'cvv') or contains(@name,'cvv') or contains(@id,'cvc') or contains(@name,'cvc')]"] , 'value': getattr(config, 'CVD_NUMBER', ''), 'type': 'input'}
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
                    ok = try_select_by_visible_or_value(driver, el, value)
                    if not ok:
                        driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'))", el, value)
                    print(f"Selected '{value}' for {xpaths}")
                else:
                    ok = safe_set_value(driver, el, value)
                    print(f"Card field {xpaths} filled: {ok}")
                time.sleep(0.18)
            except Exception as e:
                print(f"Could not fill card field {xpaths}: {e}")
                continue

        # 8. Click terms and conditions checkbox
        try:
            checkbox_element = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, "//*[@id='CheckoutData_TnCConsent0']"))
            )
            checkbox_element.click()
            print("Clicked terms and conditions checkbox")
            time.sleep(1)
        except Exception as e:
            print(f"Could not click terms and conditions checkbox: {e}")

        # Pause for user verification before final submission
        print("\n✅ All details filled. You have 2 minutes to verify the form and press Enter to submit early.")
        print("If you do nothing, the bot will wait 1 minute and then continue automatically for the remaining flow.")

        # timed input: wait up to 120 seconds, but resume after 60 seconds automatically
        user_confirmed = {'value': False}

        def _wait_for_enter():
            try:
                input("Press Enter to submit now (or wait): ")
                user_confirmed['value'] = True
            except Exception:
                pass

        t = threading.Thread(target=_wait_for_enter, daemon=True)
        t.start()

        # wait 60 seconds, if no early confirm, continue; if confirm happened earlier, proceed
        waited = 0
        while waited < 60:
            if user_confirmed['value']:
                break
            time.sleep(1)
            waited += 1

        if user_confirmed['value']:
            print("User confirmed early. Submitting now.")
        else:
            print("No early confirmation detected. Continuing after 60 seconds automatic wait.")

        # 9. Click pay button
        try:
            pay_button = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, "//*[@id='btnPay']"))
            )
            try:
                pay_button.click()
            except Exception:
                try:
                    driver.execute_script("arguments[0].click();", pay_button)
                except Exception:
                    print("Could not click pay button using any method")
                    return False

            print("Clicked pay button - checkout submitted")
            time.sleep(2)
            return True
        except Exception as e:
            print(f"Could not click pay button: {e}")
            return False

    except Exception as e:
        print(f"Checkout process failed: {e}")
        return False

# Alternative function if you want to skip the cart page entirely
def proceed_to_checkout_direct(driver, timeout=10):
    """
    Skip cart page and go directly to checkout form.
    """
    try:
        # Go directly to order details page
        driver.get("https://p-bandai.com/us/orderdetails")
        time.sleep(5)
        print("Navigated directly to order details page")
        
        # Switch to frame index=2
        try:
            driver.switch_to.frame(2)
            print("Switched to frame index=2")
            time.sleep(2)
        except Exception as e:
            print(f"Could not switch to frame: {e}")
            return False
        
        # Continue with form filling (same as above)
        # ... rest of the form filling code
        
    except Exception as e:
        print(f"Direct checkout failed: {e}")
        return False
    """
    Skip cart page and go directly to checkout form.
    """
    try:
        # Go directly to order details page
        driver.get("https://p-bandai.com/us/orderdetails")
        time.sleep(5)
        print("Navigated directly to order details page")
        
        # Switch to frame index=2
        try:
            driver.switch_to.frame(2)
            print("Switched to frame index=2")
            time.sleep(2)
        except Exception as e:
            print(f"Could not switch to frame: {e}")
            return False
        
        # Continue with form filling (same as above)
        # ... rest of the form filling code
        
    except Exception as e:
        print(f"Direct checkout failed: {e}")
        return False