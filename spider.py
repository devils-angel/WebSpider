from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.keys import Keys
import time
import json

# -------------------------------
# SET UP CHROME
# -------------------------------
chrome_options = Options()
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=chrome_options
)

wait = WebDriverWait(driver, 30)

driver.get("https://www.fsma.be/en/stori")
time.sleep(3)

# -------------------------------
# HANDLE COOKIE POPUP
# -------------------------------
cookie_buttons = [
    "#CybotCookiebotDialogBodyLevelButtonAccept",
    "#CybotCookiebotDialogBodyButtonAccept",
    "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowallSelection",
    "#CybotCookiebotDialogBodyButtonOnlyNecessary"
]

for sel in cookie_buttons:
    try:
        btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
        )
        btn.click()
        print("Cookie banner accepted with:", sel)
        time.sleep(1)
        break
    except:
        pass


# -------------------------------
# FUNCTION: OPEN A VUETIFY DROPDOWN
# -------------------------------
def open_dropdown(label_text, retry_count=3):
    """Open a Vuetify dropdown by clicking on it with retries."""
    
    print(f"  Opening '{label_text}' dropdown...")
    
    for attempt in range(retry_count):
        if attempt > 0:
            print(f"    Retry attempt {attempt + 1}/{retry_count}")
            time.sleep(2)
        
        time.sleep(0.5)
        
        xpath1 = f"//label[normalize-space(text())='{label_text}']/ancestor::div[contains(@class, 'v-input')]//div[contains(@class, 'v-field__field')]"
        xpath2 = f"//label[text()='{label_text}']/parent::*/parent::*"
        xpath3 = f"//div[contains(@class, 'v-select') and .//label[text()='{label_text}']]"
        xpath4 = f"//label[text()='{label_text}']/following-sibling::div[1]"
        xpath5 = f"//label[text()='{label_text}']/ancestor::div[contains(@class, 'v-field')]"
        
        xpaths = [xpath1, xpath2, xpath3, xpath4, xpath5]
        
        for idx, xpath in enumerate(xpaths, 1):
            try:
                dropdown_element = WebDriverWait(driver, 8).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
                
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", dropdown_element)
                time.sleep(0.5)
                
                WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                
                try:
                    dropdown_element.click()
                except:
                    driver.execute_script("arguments[0].click();", dropdown_element)
                
                time.sleep(1)
                
                try:
                    WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".v-list-item, .v-list-item-title"))
                    )
                    print(f"  ✓ Successfully opened '{label_text}' dropdown (strategy {idx})")
                    return True
                except:
                    continue
                
            except Exception as e:
                continue
        
        try:
            general_area = driver.find_element(By.XPATH, f"//label[text()='{label_text}']/ancestor::div[1]")
            driver.execute_script("arguments[0].click();", general_area)
            time.sleep(1)
            
            if len(driver.find_elements(By.CSS_SELECTOR, ".v-list-item, .v-list-item-title")) > 0:
                print(f"  ✓ Successfully opened '{label_text}' dropdown (last resort)")
                return True
        except:
            pass
    
    driver.save_screenshot(f"debug_{label_text.replace(' ', '_')}.png")
    print(f"  !!! Could not open '{label_text}' dropdown after {retry_count} attempts")
    return False


# -------------------------------
# FUNCTION: SET YEAR IN DATE FIELD
# -------------------------------
def set_year_field(label_text, year):
    """Set year in FSMA date field - VueDatePicker version"""
    print(f"  Setting '{label_text}' to year {year}...")

    try:
        input_xpath = f"//label[text()='{label_text}']/following::input[1]"
        
        inp = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, input_xpath))
        )
        
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", inp)
        time.sleep(0.5)
        
        driver.execute_script("arguments[0].value = '';", inp)
        time.sleep(0.3)
        
        driver.execute_script("arguments[0].click();", inp)
        print("    Opening date picker...")
        time.sleep(1.5)
        
        date_menu = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".dp__menu"))
        )
        print("    ✓ Date picker opened")
        time.sleep(0.5)
        
        year_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, ".dp__month_year_select:last-child, button.dp__btn.dp__month_year_select:nth-child(2)")
            )
        )
        driver.execute_script("arguments[0].click();", year_btn)
        print(f"    ✓ Clicked year button")
        time.sleep(0.8)
        
        year_xpath = f"//div[contains(@class,'dp__overlay_cell') and text()='{year}']"
        
        try:
            year_element = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, year_xpath))
            )
            
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", year_element)
            time.sleep(0.3)
            
            driver.execute_script("arguments[0].click();", year_element)
            print(f"    ✓ Selected year {year}")
            time.sleep(0.8)
            
        except Exception as e:
            print(f"    ! Could not find year {year}: {e}")
            driver.save_screenshot(f"error_year_{label_text.replace(' ', '_')}.png")
            return False
        
        try:
            time.sleep(1.0)
            month_selected = False
            
            jan_texts = ['Jan', 'January', '01', 'JAN', 'JANUARY']
            for text in jan_texts:
                try:
                    jan_btn = WebDriverWait(driver, 2).until(
                        EC.element_to_be_clickable(
                            (By.XPATH, f"//div[contains(@class,'dp__overlay_cell') and contains(text(),'{text}')]")
                        )
                    )
                    driver.execute_script("arguments[0].click();", jan_btn)
                    print(f"    ✓ Selected January (found as '{text}')")
                    month_selected = True
                    time.sleep(0.8)
                    break
                except:
                    continue
            
            if not month_selected:
                time.sleep(0.5)
                month_buttons = driver.find_elements(By.CSS_SELECTOR, ".dp__overlay_cell")
                if month_buttons and len(month_buttons) > 0:
                    driver.execute_script("arguments[0].click();", month_buttons[0])
                    print(f"    ✓ Selected first month (index 0)")
                    month_selected = True
                    time.sleep(0.8)
            
            if not month_selected:
                month_elements = driver.find_elements(By.CSS_SELECTOR, "[class*='month']")
                for elem in month_elements:
                    if elem.is_displayed() and ('jan' in elem.text.lower() or elem.text == '1'):
                        driver.execute_script("arguments[0].click();", elem)
                        print(f"    ✓ Selected January (month element)")
                        month_selected = True
                        time.sleep(0.8)
                        break
            
            if not month_selected:
                print(f"    ! Could not select month - continuing anyway")
                
        except Exception as e:
            print(f"    ! Could not select month: {e}")
        
        try:
            day_cells = WebDriverWait(driver, 5).until(
                EC.presence_of_all_elements_located(
                    (By.CSS_SELECTOR, ".dp__calendar_item:not(.dp__cell_disabled)")
                )
            )
            
            day_selected = False
            for cell in day_cells:
                if cell.text == "1":
                    driver.execute_script("arguments[0].click();", cell)
                    print(f"    ✓ Selected day 1")
                    day_selected = True
                    time.sleep(1.0)
                    break
            
            if not day_selected:
                print(f"    ! Could not find day 1, clicking first available day")
                if day_cells:
                    driver.execute_script("arguments[0].click();", day_cells[0])
                    time.sleep(1.0)
                    
        except Exception as e:
            print(f"    ! Could not select day: {e}")
        
        time.sleep(0.5)
        current_value = inp.get_attribute("value")
        if current_value and len(current_value.strip()) > 0:
            print(f"    ✓ Date picker auto-closed with value: {current_value}")
            print(f"  ✓ Successfully set {label_text} = {current_value}")
            return True
        
        try:
            ok_clicked = False
            
            ok_selectors = [
                "//button[text()='OK']",
                "//button[contains(text(), 'OK')]",
                "//button[contains(@class,'v-btn') and contains(., 'OK')]",
            ]
            
            for selector in ok_selectors:
                try:
                    ok_btn = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    driver.execute_script("arguments[0].click();", ok_btn)
                    print(f"    ✓ Clicked OK")
                    ok_clicked = True
                    time.sleep(0.8)
                    break
                except:
                    continue
            
            if not ok_clicked:
                all_buttons = driver.find_elements(By.TAG_NAME, "button")
                for btn in all_buttons:
                    if btn.is_displayed() and "OK" in btn.text.upper():
                        driver.execute_script("arguments[0].click();", btn)
                        print(f"    ✓ Clicked OK (found by text search)")
                        ok_clicked = True
                        time.sleep(0.8)
                        break
            
            if not ok_clicked:
                print(f"    ! Could not click OK button")
                
        except Exception as e:
            print(f"    ! Error with OK button: {e}")
        
        time.sleep(0.5)
        actual_value = inp.get_attribute("value")
        print(f"    Final field value: '{actual_value}'")
        
        if actual_value and len(actual_value.strip()) > 0:
            print(f"  ✓ Successfully set {label_text} = {actual_value}")
            return True
        else:
            print(f"  ✗ Field appears empty after all attempts")
            driver.save_screenshot(f"error_empty_{label_text.replace(' ', '_')}.png")
            return False

    except Exception as e:
        print(f"  ✗ Failed to set {label_text}: {e}")
        import traceback
        traceback.print_exc()
        
        try:
            driver.save_screenshot(f"error_exception_{label_text.replace(' ', '_')}.png")
        except:
            pass
        
        return False


# -------------------------------
# FUNCTION: GET DROPDOWN OPTIONS
# -------------------------------
def get_dropdown_options():
    """Returns ONLY the items from the actual Vuetify dropdown menu"""
    try:
        menu_list = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".v-overlay-container .v-list")
            )
        )

        options = menu_list.find_elements(By.CSS_SELECTOR, ".v-list-item-title")
        print(f"  Found {len(options)} dropdown options (real menu only)")
        return options

    except Exception as e:
        print(f"  Error fetching dropdown options: {e}")
        return []


# -------------------------------
# FUNCTION: SELECT OPTION BY INDEX
# -------------------------------
def select_option_by_index(index):
    """Select dropdown option by index."""
    options = get_dropdown_options()
    if index >= len(options):
        print(f"  Warning: Index {index} out of range (only {len(options)} options)")
        return None
    
    option = options[index]
    text = option.text
    
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option)
    time.sleep(0.3)
    
    try:
        option.click()
    except:
        driver.execute_script("arguments[0].click();", option)
    
    time.sleep(0.8)
    print(f"  ✓ Selected option: {text}")
    return text


# -------------------------------
# SCRAPING LOGIC
# -------------------------------

results = []

try:
    print("\n=== Starting scraping process ===\n")
    print("Opening issuer dropdown...")
    open_dropdown("Issuer")

    issuer_options = get_dropdown_options()
    total_issuers = len(issuer_options)
    print(f"Total issuers found: {total_issuers}")

    # CONFIGURE LIMITS HERE
    max_issuers = min(2, total_issuers)  # Change to total_issuers for all
    current_year = 2024
    # years_to_search = range(2011, 2015)  # Change to range(2011, current_year + 1) for all years
    
    print(f"Processing {max_issuers} issuers for years ...\n")

    for i in range(max_issuers):
        print(f"\n{'='*50}")
        print(f"Processing issuer #{i+1}/{max_issuers}")
        print('='*50)

        if not open_dropdown("Issuer"):
            print(f"  Skipping issuer #{i} - could not open dropdown")
            continue
        
        issuer_name = select_option_by_index(i)
        if not issuer_name:
            print(f"  Skipping issuer #{i} - could not select")
            continue
            
        print(f"✓ Selected issuer: {issuer_name}")

        # Select "Annual Financial Report" from Type dropdown
        print(f"\n  Selecting document type...")
        if not open_dropdown("Type"):
            print(f"  Warning: Could not open Type dropdown, continuing anyway...")
        else:
            # Find and select "Annual Financial Report"
            try:
                type_options = get_dropdown_options()
                annual_report_index = None
                
                for idx, option in enumerate(type_options):
                    if "Annual Financial Report" in option.text or "annual financial report" in option.text.lower():
                        annual_report_index = idx
                        break
                
                if annual_report_index is not None:
                    select_option_by_index(annual_report_index)
                    print(f"  ✓ Selected: Annual Financial Report")
                else:
                    print(f"  ! Could not find 'Annual Financial Report' in Type dropdown")
                    print(f"  Available options: {[opt.text for opt in type_options]}")
            except Exception as e:
                print(f"  ! Error selecting Type: {e}")
            
            time.sleep(0.5)

        # for year in years_to_search:
        # print(f"\n  → Processing year: {year}")

        if not set_year_field("Published from", 2011):
            print(f"    Could not set Published from field")
            continue
        
        if not set_year_field("Published to", 2013):
            print(f"    Could not set Published to field")
            continue

        time.sleep(1)

        # Click the BLUE SEARCH button (v-btn with bg-primary)
        try:
            # Look for the blue elevated button with "SEARCH" text
            search_btn = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(@class, 'v-btn--elevated') and contains(@class, 'bg-primary') and contains(., 'SEARCH')]")
                )
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", search_btn)
            time.sleep(0.3)
            driver.execute_script("arguments[0].click();", search_btn)
            print(f"    ✓ Clicked SEARCH button")
            time.sleep(3)  # Wait for results to load
        except Exception as e:
            print(f"    Error clicking search: {e}")
            continue

        # Collect results
        try:
            filings = driver.find_elements(By.CSS_SELECTOR, ".stori-result__item a")
            print(f"    Found {len(filings)} filings")
            
            for f in filings:
                try:
                    results.append({
                        "issuer": issuer_name,
                        # "year": str(year),
                        "title": f.text.strip(),
                        "url": f.get_attribute("href")
                    })
                except:
                    pass
        except Exception as e:
            print(f"    Error collecting results: {e}")

        # Reset: click "Clear" button (also v-btn)
        try:
            clear_btn = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Clear') or contains(., 'CLEAR')]"))
            )
            driver.execute_script("arguments[0].click();", clear_btn)
            print(f"    ✓ Clicked Clear button")
            time.sleep(1)
        except Exception as e:
                print(f"    Error clicking clear: {e}")
                # Try to refresh the page if clear fails
                driver.refresh()
                time.sleep(3)

    print("\n\n=== SCRAPING COMPLETE ===\n")
    print(f"Total results collected: {len(results)}\n")

    # Save to JSON file
    with open('fsma_stori_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("✓ Results saved to: fsma_stori_results.json\n")

    # Print summary
    for idx, r in enumerate(results, 1):
        print(f"{idx}. [{r['issuer']}] {r['year']} - {r['title'][:60]}...")

except Exception as e:
    print(f"\n!!! Fatal error: {e}")
    import traceback
    traceback.print_exc()

finally:
    print("\nClosing browser...")
    driver.quit()
    
    if results:
        print(f"\n✓ Successfully scraped {len(results)} filings!")
        print(f"✓ Data saved to: fsma_stori_results.json")