import time
import pandas as pd
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper
from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import get_driver
from datetime import datetime
import json

class NpciDataScraper(AbstractDataScraper):
    def __init__(self, config, doc_type, link):
        self.config = config
        self.doc_type = doc_type
        self.regulator_doc_type = doc_type.split("_")[1]
        self.link = link
        self.incremental = bool(self.config.get("INCREMENTAL", False))
        self.pages = int(self.config.get("PAGES", 1))
        self.circular_dict = self.config.get('REGULATOR_DOC_TYPE', {})
        self.regulator = self.config.get('REGULATOR', 'NPCI')
        self.metadata_column = ["subject", "date", "pdf_link", "regulator", "regulator_document_type"]
        self.from_year = config.get('FROMYEAR', None)
        self.to_year = config.get('TOYEAR', None)
        self.pipeline_type = config.get('PIPELINE_TYPE', '')
        
    def is_date_in_range(self, date_str: str) -> bool:
        """Check if date is within configured year range (handles FY format)"""
        if not self.from_year or not self.to_year:
            return True
            
        try:
            if "FY" in date_str or "fy" in date_str.lower():
                year_part = date_str.upper().replace("FY", "").replace(" ", "").split("-")[0].strip()
                year = int("20" + year_part) if len(year_part) == 2 else int(year_part)
                return int(self.from_year) <= year <= int(self.to_year)
            
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            return int(self.from_year) <= date_obj.year <= int(self.to_year)
        except (ValueError, IndexError) as e:
            logger.bind(phase="data_scrapping").warning(f"Could not parse date: {date_str}, error: {e}")
            return True
    
    def extract_pdf_url_from_logs(self, driver):
        """Extract PDF URL from Chrome performance logs"""
        try:
            logs = driver.get_log('performance')
            for log in logs:
                try:
                    message = json.loads(log['message'])['message']
                    method = message.get('method')
                    
                    if method == 'Network.requestWillBeSent':
                        params = message.get('params', {})
                        request = params.get('request', {})
                        url = request.get('url', '')
                        
                        if any(indicator in url.lower() for indicator in ['.pdf', '/download', '/uploads', 'circular']):
                            if 'npci.org.in' in url or url.startswith('/'):
                                logger.bind(phase="data_scrapping").info(f"Found PDF request: {url}")
                                return url
                    
                    elif method == 'Network.responseReceived':
                        params = message.get('params', {})
                        response = params.get('response', {})
                        url = response.get('url', '')
                        mime_type = response.get('mimeType', '')
                        
                        if 'pdf' in mime_type.lower() or '.pdf' in url.lower():
                            logger.bind(phase="data_scrapping").info(f"Found PDF response: {url}")
                            return url
                            
                except (json.JSONDecodeError, KeyError):
                    continue
                    
        except Exception as e:
            logger.bind(phase="data_scrapping").debug(f"Could not extract from logs: {e}")
        
        return None
    
    @trace_datapipeline(phase="data_scrapping")
    def scrape_circulars(self, driver):
        """Scrape circulars from the current page"""
        try:
            # Wait for circulars to load
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "circulars-cell-container"))
            )
            time.sleep(3)
            
            # Close any overlays
            try:
                overlays = driver.find_elements(By.CSS_SELECTOR, ".modal, .popup, .overlay, .dropdown-menu")
                for overlay in overlays:
                    if overlay.is_displayed():
                        driver.execute_script("arguments[0].style.display = 'none';", overlay)
            except Exception:
                pass
            
            driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            circular_elements = driver.find_elements(By.CLASS_NAME, "circulars-cell-container")
            logger.bind(phase="data_scrapping").info(f"Found {len(circular_elements)} circular elements")
            
            subjects = []
            dates = []
            pdf_links = []
            
            for idx, element in enumerate(circular_elements):
                try:
                    # Extract date
                    try:
                        date_element = element.find_element(By.CLASS_NAME, "file-date")
                        date_text = date_element.text.strip()
                    except NoSuchElementException:
                        date_text = "Unknown"
                    
                    # Check date range
                    if self.pipeline_type == 'TIMESLICING' and not self.is_date_in_range(date_text):
                        logger.bind(phase="data_scrapping").info(f"Skipping circular dated {date_text}")
                        continue
                    
                    # Extract title
                    try:
                        title_element = element.find_element(By.CSS_SELECTOR, ".circulars-cell-body p")
                        subject_text = title_element.text.strip()
                    except NoSuchElementException:
                        subject_text = "Unknown"
                    
                    logger.bind(phase="data_scrapping").info(f"Processing: {subject_text[:50]}...")
                    
                    # Find button and click
                    try:
                        button = element.find_element(By.CSS_SELECTOR, ".circulars-cell-buttons button")
                        
                        # Scroll into view
                        driver.execute_script("""
                            var element = arguments[0];
                            var elementRect = element.getBoundingClientRect();
                            var absoluteElementTop = elementRect.top + window.pageYOffset;
                            var middle = absoluteElementTop - (window.innerHeight / 2);
                            window.scrollTo(0, middle);
                        """, button)
                        time.sleep(0.5)
                        
                        # Clear logs
                        try:
                            driver.get_log('performance')
                        except Exception:
                            pass
                        
                        # Click button
                        driver.execute_script("arguments[0].click();", button)
                        time.sleep(2)
                        
                        # Extract PDF URL from logs
                        pdf_url = self.extract_pdf_url_from_logs(driver)
                        
                        if pdf_url:
                            if pdf_url.startswith('/'):
                                pdf_url = f"https://www.npci.org.in{pdf_url}"
                            
                            subjects.append(subject_text)
                            dates.append(date_text)
                            pdf_links.append(pdf_url)
                            
                            logger.bind(phase="data_scrapping").info(f"✓ Item {idx}: {pdf_url}")
                        else:
                            logger.bind(phase="data_scrapping").warning(f"Item {idx}: Could not capture PDF URL")
                            
                    except Exception as button_error:
                        logger.bind(phase="data_scrapping").error(f"Item {idx}: Error with button: {button_error}")
                        continue
                
                except Exception as item_error:
                    logger.bind(phase="data_scrapping").error(f"Error processing item {idx}: {item_error}")
                    continue
            
            logger.bind(phase="data_scrapping").info(f"Successfully scraped {len(subjects)} circulars")
            return subjects, dates, pdf_links
            
        except TimeoutException:
            logger.bind(phase="data_scrapping").error("Timeout waiting for circulars")
            return [], [], []
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape_circulars error: {e}")
            return [], [], []
    
    @trace_datapipeline(phase="data_scrapping")
    def scrape_all_pages(self, link, regulator_doc_type, regulator):
        """Scrape all pages"""
        driver = get_driver(config=self.config)
        
        try:
            driver.get(link)
            logger.bind(phase="data_scrapping").info(f"Navigating to {link}")
            
            subjects, dates, pdf_links = self.scrape_circulars(driver)
            
            df = pd.DataFrame({
                'subject': subjects,
                'date': dates,
                'pdf_link': pdf_links
            })
            
            df['regulator'] = regulator
            df['regulator_document_type'] = self.regulator_doc_type
            
            logger.bind(phase="data_scrapping").info(f"Total circulars scraped: {len(df)}")
            return df
            
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape_all_pages error: {e}")
            return pd.DataFrame(columns=['subject', 'date', 'pdf_link', 'regulator', 'regulator_document_type'])
        finally:
            driver.quit()
    
    @trace_datapipeline(phase="data_scrapping")
    def get_new_df(self):
        """Main entry point"""
        combined_df = self.scrape_all_pages(
            link=self.link, 
            regulator_doc_type=self.doc_type,
            regulator=self.regulator
        )
        return combined_df