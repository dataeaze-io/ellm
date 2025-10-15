import cchardet
from bs4 import BeautifulSoup 
import time
import pandas as pd
from urllib.request import urlopen
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import ElementClickInterceptedException
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

from src.backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper
from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import convert_date_format, get_driver
from datetime import datetime


class NfraDataScraper(AbstractDataScraper):
    def __init__(self, config, doc_type, link):
        self.config = config
        self.doc_type = doc_type
        self.link = link
        self.incremental = bool(self.config.get("INCREMENTAL", False))
        self.pages = int(self.config.get("PAGES", 1))
        self.circular_dict = self.config.get('REGULATOR_DOC_TYPE', {})
        self.regulator = self.config.get('REGULATOR', 'nfra')
        self.metadata_column = ["subject", "html_link", "date", "pdf_link", "regulator", "regulator_document_type"]
        
    @trace_datapipeline(phase="data_scrapping")
    def scrape_nfra_table(self, html):
        """
        Scrapes NFRA table with class 'data-table-1 doc-table'
        Uses your original working parsing logic
        """
        try:
            bs = BeautifulSoup(html, 'html.parser')
            
            # Try to find the table - use multiple strategies
            table = bs.find("table", class_="data-table-1 doc-table")
            
            if not table:
                # Try alternative selectors
                table = bs.find("table", class_="data-table-1")
            
            if not table:
                table = bs.find("table", class_="doc-table")
            
            if not table:
                # Log the HTML structure for debugging
                tables = bs.find_all("table")
                logger.bind(phase="data_scrapping").warning(f"Table not found. Found {len(tables)} tables in HTML")
                if tables:
                    for idx, t in enumerate(tables):
                        logger.bind(phase="data_scrapping").info(f"Table {idx}: classes={t.get('class')}")
                return [], [], [], []
            
            subject = []
            html_links = []
            dates = []
            pdf_links = []
            
            # Extract header cells (for debugging)
            headers = [th.text.strip() for th in table.find_all("th")]
            logger.bind(phase="data_scrapping").info(f"Table headers: {headers}")
            
            # Skip header row, process data rows
            rows = table.find_all("tr")[1:]
            logger.bind(phase="data_scrapping").info(f"Found {len(rows)} data rows")
            
            for row in rows:
                cells = row.find_all("td")
                
                if len(cells) < 2:
                    continue
                
                # Extract title/subject from first cell
                title_cell = cells[0]
                title_link = title_cell.find("a") if title_cell else None
                subject_text = title_link.get_text(strip=True) if title_link else title_cell.get_text(strip=True)
                subject.append(subject_text)
                
                # Extract HTML link (usually not provided, so empty)
                html_links.append("")
                
                # Extract date from second cell
                date_cell = cells[1] if len(cells) > 1 else None
                date_text = date_cell.get_text(strip=True) if date_cell else ""
                
                if date_text and date_text not in ["--", "NA", ""]:
                    try:
                        # NFRA date format: "dd/mm/yyyy"
                        date_obj = datetime.strptime(date_text, "%d/%m/%Y")
                        formatted_date = date_obj.strftime("%d-%m-%Y")
                        dates.append(formatted_date)
                    except ValueError as e:
                        logger.bind(phase="data_scrapping").warning(f"Date parsing error for '{date_text}': {e}")
                        dates.append("")
                else:
                    dates.append("")
                
                # Extract PDF link from last cell
                pdf_cell = cells[-1] if cells else None
                if pdf_cell:
                    download_link = pdf_cell.find("a", class_="download")
                    if download_link and download_link.get('href'):
                        pdf_href = download_link.get('href')
                        # Convert relative URL to absolute if needed
                        if pdf_href.startswith('/'):
                            pdf_href = 'https://nfra.gov.in' + pdf_href
                        pdf_links.append(pdf_href)
                    else:
                        # Try any link in the cell
                        any_link = pdf_cell.find("a")
                        if any_link and any_link.get('href'):
                            pdf_href = any_link.get('href')
                            if pdf_href.startswith('/'):
                                pdf_href = 'https://nfra.gov.in' + pdf_href
                            pdf_links.append(pdf_href)
                        else:
                            pdf_links.append("")
                else:
                    pdf_links.append("")
            
            logger.bind(phase="data_scrapping").info(f"Scraped {len(subject)} items from table")
            return subject, html_links, dates, pdf_links
            
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape_nfra_table error: {e}")
            import traceback
            logger.bind(phase="data_scrapping").error(traceback.format_exc())
            return [], [], [], []
    
    @trace_datapipeline(phase="data_scrapping")
    def scrape_all_pages(self, link, regulator_doc_type, regulator):
        """
        Scrapes all pages using Selenium for NFRA website
        """
        next_page = True
        count = 0
        dic = {}
        driver = get_driver(config=self.config)
        
        try:
            driver.get(link)
            logger.bind(phase="data_scrapping").info(f"Loaded URL: {link}")
            
            # Wait for page to load
            time.sleep(2)
            
            cur_url = None
            
            # Try to close any popup if exists
            try:
                close_button = driver.find_element(By.CSS_SELECTOR, ".close, .popup-close, button[aria-label='Close']")
                close_button.click()
                time.sleep(1)
            except Exception:
                pass
            
            previous_content = None
            
            while next_page:
                # Check if URL changed
                if cur_url == driver.current_url:
                    logger.bind(phase="data_scrapping").info("URL unchanged, ending pagination")
                    next_page = False
                    break
                else:
                    cur_url = driver.current_url
                
                source = driver.page_source
                
                # Check if content changed
                if source == previous_content:
                    logger.bind(phase="data_scrapping").info("No more pages or content unchanged")
                    break
                
                previous_content = source
                
                # Wait for table to load - try multiple strategies
                try:
                    # Wait for table with specific class
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "table.data-table-1, table.doc-table, table"))
                    )
                    logger.bind(phase="data_scrapping").info("Table found on page")
                except Exception as e:
                    logger.bind(phase="data_scrapping").warning(f"Table wait timeout: {e}")
                
                # Additional wait for dynamic content
                time.sleep(1)
                
                # Scrape the current page
                subject, html_links, dates, pdf_links = self.scrape_nfra_table(source)
                
                if subject:  # Only add if data was found
                    lis = list(zip(subject, html_links, dates, pdf_links))
                    dic[count] = lis
                    logger.bind(phase="data_scrapping").info(f"Page {count + 1}: Scraped {len(subject)} items")
                    count += 1
                else:
                    logger.bind(phase="data_scrapping").warning(f"No data found on page {count + 1}")
                
                # Check if incremental mode and reached page limit
                if self.incremental:
                    if count >= self.pages:
                        logger.bind(phase="data_scrapping").info(f"Reached page limit: {self.pages}")
                        next_page = False
                        break
                
                # Try to find and click next button
                try:
                    next_button = None
                    
                    # Strategy 1: Look for "Next" link
                    try:
                        next_button = driver.find_element(By.LINK_TEXT, "Next")
                        logger.bind(phase="data_scrapping").info("Found Next button by link text")
                    except:
                        pass
                    
                    # Strategy 2: Look for arrow symbol
                    if not next_button:
                        try:
                            next_button = driver.find_element(By.LINK_TEXT, "›")
                            logger.bind(phase="data_scrapping").info("Found Next button by arrow")
                        except:
                            pass
                    
                    # Strategy 3: Look for pagination next button by class
                    if not next_button:
                        try:
                            next_button = driver.find_element(By.CSS_SELECTOR, ".next:not(.disabled)")
                            logger.bind(phase="data_scrapping").info("Found Next button by class")
                        except:
                            pass
                    
                    # Strategy 4: Look for page number buttons
                    if not next_button:
                        try:
                            current_page_num = count + 1
                            next_page_num = current_page_num + 1
                            next_button = driver.find_element(By.LINK_TEXT, str(next_page_num))
                            logger.bind(phase="data_scrapping").info(f"Found next page number: {next_page_num}")
                        except:
                            pass
                    
                    # Strategy 5: Look in pagination container
                    if not next_button:
                        try:
                            pagination = driver.find_element(By.CLASS_NAME, "pagination")
                            links = pagination.find_elements(By.TAG_NAME, "a")
                            for link in links:
                                link_text = link.text.strip().lower()
                                if "next" in link_text or "›" in link_text or ">" in link_text:
                                    next_button = link
                                    logger.bind(phase="data_scrapping").info("Found Next button in pagination")
                                    break
                        except:
                            pass
                    
                    if next_button:
                        # Check if button is enabled
                        if "disabled" in next_button.get_attribute("class"):
                            logger.bind(phase="data_scrapping").info("Next button is disabled")
                            break
                        
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                        time.sleep(0.5)
                        
                        try:
                            next_button.click()
                            logger.bind(phase="data_scrapping").info("Clicked Next button")
                        except ElementClickInterceptedException:
                            driver.execute_script("arguments[0].click();", next_button)
                            logger.bind(phase="data_scrapping").info("Clicked Next button via JavaScript")
                        
                        time.sleep(2)  # Wait for next page to load
                    else:
                        logger.bind(phase="data_scrapping").info("Next button not found, ending pagination")
                        break
                        
                except Exception as e:
                    logger.bind(phase="data_scrapping").info(f"Pagination ended: {e}")
                    break
            
        finally:
            # Close the driver
            try:
                driver.quit()
                logger.bind(phase="data_scrapping").info("Driver closed")
            except:
                pass
        
        # Combine all scraped data
        all_subjects = []
        all_html_links = []
        all_dates = []
        all_pdf_links = []
        
        for page, items in dic.items():
            all_subjects.extend(item[0] for item in items)
            all_html_links.extend(item[1] for item in items)
            all_dates.extend(item[2] for item in items)
            all_pdf_links.extend(item[3] for item in items)
        
        logger.bind(phase="data_scrapping").info(f"Total items scraped: {len(all_subjects)}")
        
        # Create DataFrame
        cols = ['subject', 'html_link', 'date', 'pdf_link']
        data_dic = dict(zip(cols, [all_subjects, all_html_links, all_dates, all_pdf_links]))
        df = pd.DataFrame(data_dic)
        df['regulator'] = regulator
        df['regulator_document_type'] = regulator_doc_type
        
        return df
    
    @trace_datapipeline(phase="data_scrapping")
    def get_new_df(self):
        """
        Main entry point to scrape NFRA data
        """
        combined_df = self.scrape_all_pages(
            link=self.link, 
            regulator_doc_type=self.doc_type,
            regulator=self.regulator
        )
        return combined_df