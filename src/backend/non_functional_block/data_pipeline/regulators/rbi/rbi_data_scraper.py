import cchardet
from bs4 import BeautifulSoup 
import time
import pandas as pd
from urllib.request import urlopen
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import ElementClickInterceptedException
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


from src.backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper

from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import convert_date_format, get_driver

class RbiDataScraper(AbstractDataScraper):
    def __init__(self,config,doc_type, link):
        
        self.config = config
        self.doc_type = doc_type
        self.link = link
        self.incremental = bool(self.config["INCREMENTAL"])
        self.pages = int(self.config["PAGES"])
        self.circular_dict = self.config['REGULATOR_DOC_TYPE']
        self.regulator = self.config['REGULATOR']
        self.metadata_column = ["subject","html_link","date","pdf_link","regulator","regulator_document_type"]
        
    @trace_datapipeline(phase="data_scrapping")
    def scrape_rbi_table(self, html):
        try:
            bs = BeautifulSoup(html, 'html.parser')
            table = bs.find_all('div', class_="notification-row-each-inner")
            
            subject = []
            html_links = []
            dates = []
            pdf_links = []
            
            for row in table:
                # Handle subject with error checking
                subject_elem = row.find('span', class_='mtm_list_item_heading truncatedContent font-resized')
                subject.append(subject_elem.get_text(strip=True) if subject_elem else '')
                
                # Handle html links with error checking
                link_elem = row.find('a')
                html_link = link_elem.get('href') if link_elem and link_elem.get('href') else ''
                html_links.append(html_link)
                
                # Handle dates with error checking
                date_elem = row.find('span')
                if date_elem:
                    try:
                        dates.append(convert_date_format(date_elem.get_text(strip=True)))
                    except ValueError:
                        dates.append('')
                else:
                    dates.append('')
                
                # Handle pdf links with error checking
                pdf_elem = row.find('a', class_='matomo_download')
                if pdf_elem and pdf_elem.get('href'):
                    pdf_href = pdf_elem.get('href')
                    # Check if it's a relative URL
                    if pdf_href.startswith('/'):
                        pdf_href = 'https://website.rbi.org.in' + pdf_href
                    pdf_links.append(pdf_href)
                elif html_link:
                    # If no direct PDF link, try to extract from the HTML page
                    try:
                        extracted_pdf = self.get_pdf_circular_link(html_link)
                        pdf_links.append(extracted_pdf if extracted_pdf else '')
                    except Exception as e:
                        logger.bind(phase="data_scrapping").error(f"Error extracting PDF link from HTML page {html_link}: {e}")
                        pdf_links.append('')
                else:
                    pdf_links.append('')
            
            return subject, html_links, dates, pdf_links
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape table error: {e}")
            return [], [], [], []
        
    
    @trace_datapipeline(phase="data_scrapping")
    def scrape_circulars_rbi_table(self, html):
        try:
            bs = BeautifulSoup(html, 'html.parser')
            rows = bs.find_all('td', class_="font-resized")
            
            subject = []
            html_links = []
            dates = []
            pdf_links = []
            
            # Process in groups of 5 as per the original logic
            for i in range(0, len(rows), 5):
                # Extract HTML links with error checking
                try:
                    link_elem = rows[i].find('a') if i < len(rows) else None
                    if link_elem and link_elem.get('href'):
                        html_links.append(link_elem.get('href'))
                    else:
                        html_links.append('')
                except Exception as e:
                    logger.bind(phase="data_scrapping").error(f"Error extracting HTML link at index {i}: {e}")
                    html_links.append('')
                
                # Extract dates with error checking
                try:
                    date_elem = rows[i+1] if i+1 < len(rows) else None
                    if date_elem:
                        try:
                            dates.append(convert_date_format(date_elem.get_text(strip=True)))
                        except ValueError:
                            dates.append('')
                    else:
                        dates.append('')
                except Exception as e:
                    logger.bind(phase="data_scrapping").error(f"Error extracting date at index {i+1}: {e}")
                    dates.append('')
                
                # Extract subjects with error checking
                try:
                    subject_elem = rows[i+3] if i+3 < len(rows) else None
                    print("subject", subject_elem,flush=True)
                    if subject_elem:
                        subject.append(subject_elem.get_text(strip=True))
                    else:
                        subject.append('')
                except Exception as e:
                    logger.bind(phase="data_scrapping").error(f"Error extracting subject at index {i+3}: {e}")
                    subject.append('')
            
            # Process PDF links after HTML links are extracted
            for link in html_links:
                try:
                    if link:
                        pdf_links.append(self.get_pdf_circular_link(link))
                    else:
                        pdf_links.append('')
                except Exception as e:
                    print(f"Error getting PDF link for {link}: {e}", flush=True)
                    pdf_links.append('')
            
            return subject, html_links, dates, pdf_links
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape_circulars_rbi_table error: {e}")
            return [], [], [], []
    
    @trace_datapipeline(phase="data_scrapping")
    def get_pdf_circular_link(self, html_link):
        try:
            circular_source = urlopen(html_link)
            # bs = BeautifulSoup(circular_source, 'html.parser')
            raw_html = circular_source.read()

            # Use cchardet to detect encoding
            detected_encoding = cchardet.detect(raw_html)['encoding']

            # Decode bytes and parse with BeautifulSoup
            bs = BeautifulSoup(raw_html.decode(detected_encoding, errors='ignore'), 'html.parser')
            download_wrapper = bs.find_all('div', class_='download-pdf-wrapper')
            
            if download_wrapper and len(download_wrapper) > 0:
                pdf_link_elem = download_wrapper[0].find('a')
                if pdf_link_elem and pdf_link_elem.attrs.get('href'):
                    pdf_href = pdf_link_elem.attrs['href']
                    
                    # FIX: Convert relative URL to absolute URL
                    if pdf_href.startswith('/'):
                        pdf_href = 'https://website.rbi.org.in' + pdf_href
                    return pdf_href
            
            # If we get here, something is missing
            logger.bind(phase="data_scrapping").error(f"PDF link not found in the circular page: {html_link}")
            return None
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"Error getting PDF link from {html_link}: {e}")
            return None

    
    @trace_datapipeline(phase="data_scrapping")
    def scrape_all_pages(self,link,regulator_doc_type,regulator):
        next_page = True
        count = 0
        dic = {}
        driver = get_driver(config=self.config)
        driver.get(link)
        cur_url = None
        
        try:
            close_button = driver.find_element(By.CSS_SELECTOR, "selector_for_close_button")
            close_button.click()
            time.sleep(1)
        except Exception:
            pass 
        
        previous_content = None
        while next_page:
            if cur_url == driver.current_url:
                next_page = False
                break
            else:
                cur_url = driver.current_url
            # current_content = driver.page_source
            source = driver.page_source
            
            if source == previous_content:
                # print("No more pages or content has not changed.")
                break
            try:
                pagination = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, "pagination")))
                print(pagination)
            finally:
                if regulator_doc_type == 'circulars':
                    subject, html_links, dates, pdf_links = self.scrape_circulars_rbi_table(source)
                else:
                    subject, html_links, dates, pdf_links = self.scrape_rbi_table(source)
                lis = list(zip(subject, html_links, dates, pdf_links))
                dic[count] = lis
                count += 1
                if self.incremental:
                    if count  == self.pages:
                        next_page = False
                
                
                try:
                    if regulator_doc_type in ['circulars','notifications']:
                        next_button = driver.find_element(By.ID, 'uvlz____')
                    else:
                        next_button = driver.find_element(By.ID, 'fehs____')
                        
                    driver.execute_script("arguments[0].scrollIntoView();", next_button)
                    next_button.click()
                    time.sleep(1)

                              
                except ElementClickInterceptedException:
                    driver.execute_script("arguments[0].click();", next_button)  # JavaScript click as fallback
                except Exception:
                    break
                           
        all_subjects = []
        all_html_links = []
        all_dates = []
        all_pdf_links = []
        for page, items in dic.items():
            all_subjects.extend(item[0] for item in items)
            all_html_links.extend(item[1] for item in items)
            all_dates.extend(item[2] for item in items)
            all_pdf_links.extend(item[3] for item in items)
        cols = ['subject', 'html_link', 'date','pdf_link']
        data_dic = dict(zip(cols, [all_subjects, all_html_links, all_dates, all_pdf_links]))
        df = pd.DataFrame(data_dic)
        df['regulator'] = regulator
        df['regulator_document_type'] = regulator_doc_type
        return df
        
    @trace_datapipeline(phase="data_scrapping")
    def get_new_df(self):
        # dataframes = []
        # for doc_type, link in tqdm(self.circular_dict.items(),desc="Scraping data", unit=self.regulator):
            # print(doc_type,link)
        combined_df = self.scrape_all_pages(link=self.link, regulator_doc_type=self.doc_type,regulator=self.regulator)
        return combined_df

