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
import os
import re

# -------------------------------
# SET UP OUTPUT FOLDER
# -------------------------------
OUTPUT_FOLDER = "Output"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
print(f"✓ Output folder created: {OUTPUT_FOLDER}\n")

# -------------------------------
# SET UP CHROME WITH DOWNLOAD PREFERENCES
# -------------------------------
chrome_options = Options()
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)

# Set download preferences
prefs = {
    "download.default_directory": os.path.abspath(OUTPUT_FOLDER),
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True
}
chrome_options.add_experimental_option("prefs", prefs)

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
# HELPER FUNCTIONS
# -------------------------------
def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    return re.sub(r'[<>:"/\\|?*]', '_', filename)


def wait_for_new_download_and_rename(folder, before_set, target_name, timeout=30):
    """Wait for a new file to appear in `folder` that wasn't in `before_set`,
    then rename it to `target_name`. Returns the final path or None on timeout.
    """
    end_time = time.time() + timeout
    while time.time() < end_time:
        current_files = set(os.listdir(folder))
        new_files = current_files - before_set

        # Ignore temporary Chrome download files
        candidates = [f for f in new_files if not f.endswith('.crdownload') and f.lower().endswith('.pdf')]
        if candidates:
            # Pick the most recently modified candidate
            candidates_paths = [os.path.join(folder, f) for f in candidates]
            latest = max(candidates_paths, key=os.path.getmtime)

            # Construct final path and ensure no name collision
            final_path = os.path.join(folder, target_name)
            if os.path.exists(final_path):
                # append timestamp to avoid overwriting
                base, ext = os.path.splitext(final_path)
                final_path = f"{base}_{int(time.time())}{ext}"

            try:
                os.rename(latest, final_path)
                return final_path
            except Exception:
                try:
                    # fallback: copy then remove
                    import shutil
                    shutil.copy2(latest, final_path)
                    os.remove(latest)
                    return final_path
                except Exception:
                    return None

        # If there are any .crdownload files that correspond to our new_files, wait until they finish
        partials = [f for f in new_files if f.endswith('.crdownload')]
        if partials:
            time.sleep(0.5)
            continue

        time.sleep(0.5)

    return None


def extract_lei_from_expanded_row():
    """Extract LEI from the expanded detail row"""
    try:
        # Wait for the expanded detail row to appear
        time.sleep(2)
        
        # Try primary method: Look for LEI in the expanded section
        lei_element = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//dt[contains(text(), 'LEI:')]/following-sibling::dd[1]"))
        )
        lei = lei_element.text.strip()
        
        if lei and len(lei) == 20:
            print(f"      ✓ Extracted LEI: {lei}")
            return lei
        else:
            print(f"      ! Invalid LEI length: {lei}")
            return "LEI_UNKNOWN"
            
    except Exception as e:
        print(f"      ! Could not extract LEI: {e}")
        
        # Fallback: try to find LEI in any dd element that looks like an LEI (20 alphanumeric chars)
        try:
            all_dd_elements = driver.find_elements(By.TAG_NAME, "dd")
            for dd in all_dd_elements:
                text = dd.text.strip()
                # LEI is exactly 20 characters, alphanumeric
                if len(text) == 20 and text.isalnum():
                    print(f"      ✓ Extracted LEI (fallback): {text}")
                    return text
        except:
            pass
        
        return "LEI_UNKNOWN"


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
        time.sleep(1.5)
        
        date_menu = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".dp__menu"))
        )
        time.sleep(0.5)
        
        year_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, ".dp__month_year_select:last-child, button.dp__btn.dp__month_year_select:nth-child(2)")
            )
        )
        driver.execute_script("arguments[0].click();", year_btn)
        time.sleep(0.8)
        
        year_xpath = f"//div[contains(@class,'dp__overlay_cell') and text()='{year}']"
        
        year_element = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, year_xpath))
        )
        
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", year_element)
        time.sleep(0.3)
        
        driver.execute_script("arguments[0].click();", year_element)
        time.sleep(0.8)
        
        # Select first month
        time.sleep(0.5)
        month_buttons = driver.find_elements(By.CSS_SELECTOR, ".dp__overlay_cell")
        if month_buttons:
            driver.execute_script("arguments[0].click();", month_buttons[0])
            time.sleep(0.8)
        
        # Select day 1
        day_cells = WebDriverWait(driver, 5).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, ".dp__calendar_item:not(.dp__cell_disabled)")
            )
        )
        
        for cell in day_cells:
            if cell.text == "1":
                driver.execute_script("arguments[0].click();", cell)
                time.sleep(1.0)
                break
        
        time.sleep(0.5)
        print(f"  ✓ Successfully set {label_text}")
        return True

    except Exception as e:
        print(f"  ✗ Failed to set {label_text}: {e}")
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
        print(f"  Found {len(options)} dropdown options")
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
        print(f"  Warning: Index {index} out of range")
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
    open_dropdown("Issuer")

    issuer_options = get_dropdown_options()
    total_issuers = len(issuer_options)
    print(f"Total issuers found: {total_issuers}")

    # CONFIGURE LIMITS HERE
    max_issuers_to_process = 2  # Change this number to process more issuers
    
    # Start from index 1 to skip the first empty option
    start_index = 1
    end_index = min(start_index + max_issuers_to_process, total_issuers)
    
    print(f"Processing issuers from index {start_index} to {end_index-1}...\n")

    for i in range(start_index, end_index):
        print(f"\n{'='*60}")
        print(f"Processing issuer #{i-start_index+1}/{end_index-start_index} (dropdown index {i})")
        print('='*60)

        if not open_dropdown("Issuer"):
            print(f"  Skipping issuer #{i} - could not open dropdown")
            continue
        
        issuer_name = select_option_by_index(i)
        
        # Skip if issuer name is empty or None
        if not issuer_name or len(issuer_name.strip()) == 0:
            print(f"  ! Issuer #{i} has empty name, skipping...")
            continue
            
        print(f"✓ Selected issuer: {issuer_name}")

        # Select "Annual Financial Report" from Type dropdown
        print(f"\n  Selecting document type...")
        if not open_dropdown("Type"):
            print(f"  Warning: Could not open Type dropdown")
        else:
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
                    print(f"  ! 'Annual Financial Report' not found")
            except Exception as e:
                print(f"  ! Error selecting Type: {e}")
            
            time.sleep(0.5)

        # Set date range
        if not set_year_field("Published from", 2011):
            print(f"    Could not set Published from")
            continue
        
        if not set_year_field("Published to", 2013):
            print(f"    Could not set Published to")
            continue

        time.sleep(1)

        # Click SEARCH
        try:
            search_btn = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(@class, 'v-btn--elevated') and contains(@class, 'bg-primary') and contains(., 'SEARCH')]")
                )
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", search_btn)
            time.sleep(0.3)
            driver.execute_script("arguments[0].click();", search_btn)
            print(f"    ✓ Clicked SEARCH")
            time.sleep(4)
        except Exception as e:
            print(f"    Error clicking search: {e}")
            continue

        # Collect and download results
        try:
            time.sleep(3)  # Wait for results table to fully load
            
            # Check if there's a "no results" message
            no_results = driver.find_elements(By.XPATH, "//*[contains(text(), 'No results') or contains(text(), 'no results') or contains(text(), '0 document')]")
            if no_results:
                print(f"    ! No results found for this search")
                print(f"    Skipping to next issuer...")
                try:
                    clear_btn = driver.find_element(By.XPATH, "//button[contains(., 'Clear') or contains(., 'CLEAR')]")
                    driver.execute_script("arguments[0].click();", clear_btn)
                    time.sleep(1)
                except:
                    driver.refresh()
                    time.sleep(3)
                continue
            
            # Get all filing rows from the v-data-table
            filings = driver.find_elements(By.CSS_SELECTOR, ".v-data-table tbody tr")
            
            print(f"    Found {len(filings)} filings in results table\n")
            
            if len(filings) == 0:
                print(f"    ! No filing rows found in table")
                try:
                    clear_btn = driver.find_element(By.XPATH, "//button[contains(., 'Clear') or contains(., 'CLEAR')]")
                    driver.execute_script("arguments[0].click();", clear_btn)
                    time.sleep(1)
                except:
                    driver.refresh()
                    time.sleep(3)
                continue
            
            for idx in range(len(filings)):
                try:
                    # Re-fetch filings list (to avoid stale element reference)
                    filings = driver.find_elements(By.CSS_SELECTOR, ".v-data-table tbody tr")
                    if idx >= len(filings):
                        break
                    
                    filing = filings[idx]
                    
                    # Get the text from the row
                    title = filing.text.strip().replace('\n', ' ')[:100]
                    
                    print(f"    [{idx+1}/{len(filings)}] Processing: {title}...")
                    
                    # FIXED: Click the chevron-down icon to expand the row
                    # The chevron is at the END of the row (last column)
                    try:
                        # First, try to find chevron icon specifically
                        expand_icon = filing.find_element(By.CSS_SELECTOR, "i.fa-chevron-down")
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", expand_icon)
                        time.sleep(0.5)
                        driver.execute_script("arguments[0].click();", expand_icon)
                        print(f"      ✓ Clicked expand chevron icon")
                    except:
                        try:
                            # Fallback: find the span/button containing the chevron at the end of row
                            expand_button = filing.find_element(By.XPATH, ".//td[last()]//i[contains(@class, 'fa-chevron-down')]")
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", expand_button)
                            time.sleep(0.5)
                            driver.execute_script("arguments[0].click();", expand_button)
                            print(f"      ✓ Clicked expand button (fallback)")
                        except Exception as e:
                            print(f"      ! Could not find expand button: {e}")
                            continue
                    time.sleep(3)  # Wait for expanded section to load
                    
                    # Verify expanded section is visible before proceeding
                    try:
                        WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.XPATH, "//dt[contains(text(), 'Date of deposit') or contains(text(), 'Company number') or contains(text(), 'LEI')]"))
                        )
                        print(f"      ✓ Expanded section is visible")
                    except:
                        print(f"      ! Expanded section did not appear")
                        driver.save_screenshot(f"debug_no_expand_{sanitize_filename(issuer_name)}_{idx}.png")
                        continue
                    
                    # Extract LEI from expanded row
                    lei = extract_lei_from_expanded_row()
                    
                    # Extract publication date from expanded row
                    try:
                        pub_date_element = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.XPATH, "//dt[contains(text(), 'Date of deposit')]/following-sibling::dd[1]"))
                        )
                        pub_date_text = pub_date_element.text.strip()
                        # Convert format (e.g., "26/02/2025 07:28" -> "2025-02-26")
                        pub_date = pub_date_text.split()[0]
                        date_parts = pub_date.split('/')
                        if len(date_parts) == 3:
                            pub_date = f"{date_parts[2]}-{date_parts[1]}-{date_parts[0]}"
                        print(f"      Publication date: {pub_date}")
                    except Exception as date_error:
                        print(f"      ! Could not extract date: {date_error}")
                        pub_date = "UNKNOWN_DATE"
                    
                    # Find and download ONLY the English (EN) attachment from expanded row
                    try:
                        time.sleep(1)

                        # Look for the Attachments section in the expanded detail row
                        attachment_section = driver.find_element(By.XPATH, "//dt[contains(text(), 'Attachments')]/following-sibling::dd[1]")

                        # Find all PDF links/buttons inside the attachments area
                        # Prefer anchors with hrefs (real file links), fallback to buttons/icons
                        pdf_links = attachment_section.find_elements(By.XPATH, ".//a[contains(translate(@href, 'PDF', 'pdf'), '.pdf')]")

                        # If no anchor links found, look for any button/icon that appears to be a PDF
                        if not pdf_links:
                            pdf_links = attachment_section.find_elements(By.XPATH, ".//*[self::a or self::button][.//i[contains(@class,'icon-file') or contains(@class,'icon-file pdf')]]")

                        en_attachment = None
                        # Heuristics: prefer link whose href contains language markers like '/en/' or 'lang=en',
                        # or whose visible text contains 'EN'. Case-insensitive checks.
                        for el in pdf_links:
                            try:
                                href = (el.get_attribute('href') or '').lower()
                            except:
                                href = ''
                            text = el.text.strip()

                            if href and ("/en/" in href or "lang=en" in href or "/eng" in href or "english" in href):
                                en_attachment = el
                                break
                            if re.search(r"\bEN\b", text, flags=re.IGNORECASE):
                                en_attachment = el
                                break

                        # Fallback: if no clear EN marker, try to pick the last PDF link (often EN is last)
                        if not en_attachment and pdf_links:
                            en_attachment = pdf_links[-1]

                        if en_attachment:
                            print(f"      ✓ Found English (EN) attachment (heuristic)")

                            # Create filename: IssuerName_LEI_AnnualReport_PublicationDate_EN.pdf
                            safe_issuer = sanitize_filename(issuer_name)
                            filename = f"{safe_issuer}_{lei}_AnnualReport_{pub_date}_EN.pdf"

                            # Prepare to detect new download, click element to start download,
                            # then rename the downloaded file to our desired filename
                            before_files = set(os.listdir(OUTPUT_FOLDER))

                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", en_attachment)
                            time.sleep(0.5)
                            try:
                                en_attachment.click()
                            except:
                                driver.execute_script("arguments[0].click();", en_attachment)

                            # Wait for download to complete and rename
                            final_path = wait_for_new_download_and_rename(OUTPUT_FOLDER, before_files, filename, timeout=30)
                            if final_path:
                                actual_filename = os.path.basename(final_path)
                                results.append({
                                    "issuer": issuer_name,
                                    "lei": lei,
                                    "title": title,
                                    "publication_date": pub_date,
                                    "language": "EN",
                                    "filename": actual_filename
                                })
                                print(f"      ✓ Downloaded and renamed to: {actual_filename}")
                            else:
                                # Could not detect/rename download; still record expected name
                                results.append({
                                    "issuer": issuer_name,
                                    "lei": lei,
                                    "title": title,
                                    "publication_date": pub_date,
                                    "language": "EN",
                                    "filename": filename
                                })
                                print(f"      ✓ Clicked download, but could not verify/rename file. Expected: {filename}")
                        else:
                            print(f"      ! No English (EN) attachment found")

                    except Exception as e:
                        print(f"      ! Error finding attachments: {e}")
                    
                    # Close the expanded row by clicking the chevron icon again
                    try:
                        filings = driver.find_elements(By.CSS_SELECTOR, ".v-data-table tbody tr")
                        if idx < len(filings):
                            # Find chevron-up to close
                            collapse_icon = filings[idx].find_element(By.CSS_SELECTOR, "i.fa-chevron-up")
                            driver.execute_script("arguments[0].click();", collapse_icon)
                            print(f"      ✓ Collapsed row")
                            time.sleep(0.5)
                    except:
                        # If can't find chevron-up, press ESC key to close
                        try:
                            driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                            time.sleep(0.5)
                        except:
                            pass
                    
                except Exception as e:
                    print(f"      ! Error processing filing {idx+1}: {e}")
                    
        except Exception as e:
            print(f"    Error collecting results: {e}")

        # Clear form for next issuer
        try:
            clear_btn = driver.find_element(By.XPATH, "//button[contains(., 'Clear') or contains(., 'CLEAR')]")
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", clear_btn)
            time.sleep(0.3)
            driver.execute_script("arguments[0].click();", clear_btn)
            print(f"\n    ✓ Clicked Clear")
            time.sleep(2)
        except Exception as e:
            print(f"    ! Could not click clear: {e}")
            driver.refresh()
            time.sleep(3)
            try:
                cookie_btn = driver.find_element(By.CSS_SELECTOR, "#CybotCookiebotDialogBodyLevelButtonAccept")
                cookie_btn.click()
                time.sleep(1)
            except:
                pass

    print("\n\n" + "="*60)
    print("SCRAPING COMPLETE")
    print("="*60)
    print(f"Total results collected: {len(results)}")

    # Save metadata to JSON
    with open('fsma_stori_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"✓ Metadata saved to: fsma_stori_results.json")
    print(f"✓ PDFs saved to: {OUTPUT_FOLDER}/")

except Exception as e:
    print(f"\n!!! Fatal error: {e}")
    import traceback
    traceback.print_exc()

finally:
    print("\nClosing browser...")
    driver.quit()
    
    if results:
        print(f"\n✓ Successfully processed {len(results)} filings!")
    else:
        print("\n! No results were collected")