import cchardet
from bs4 import BeautifulSoup 
import time
import pandas as pd
from urllib.request import urlopen
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


from src.backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper

from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import convert_date_format, get_driver

class SebiDataScraper(AbstractDataScraper):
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
    def scrape_table(self, html):
        try:
            bs = BeautifulSoup(html, 'html.parser')
            table = bs.find("table", {"id": "sample_1"})
            
            # Check if table exists
            if table is None:
                logger.bind(phase="data_scrapping").error("No table found with id 'sample_1'")
                return [], [], [], []
            
            tbody = table.find("tbody")
            
            # Check if tbody exists, fallback to table if not
            if tbody is None:
                logger.bind(phase="data_scrapping").error("No tbody found, searching directly in table")
                rows = table.find_all("tr")
            else:
                rows = tbody.find_all("tr")
            
            # Check if rows exist
            if not rows:
                logger.bind(phase="data_scrapping").error("No rows found in table")
                return [], [], [], []
            
            # Extract data with additional safety checks
            a_tags = []
            html_links = []
            subject = []
            dates = []
            
            for row in rows:
                # Find anchor tag
                a_tag = row.find("a")
                if a_tag:
                    a_tags.append(a_tag)
                    html_links.append(a_tag.attrs.get('href', ''))
                    subject.append(a_tag.text.strip())
                    
                    # Find first td for date
                    first_td = row.find("td")
                    if first_td:
                        dates.append(convert_date_format(first_td.text.strip()))
                    else:
                        dates.append('')
                else:
                    # Skip rows without anchor tags
                    continue
            
            # Get PDF links
            pdf_links = []
            for link in html_links:
                try:
                    pdf_link = self.get_pdf_link(link) if link else ''
                    pdf_links.append(pdf_link)
                except Exception as pdf_error:
                    logger.bind(phase="data_scrapping").error(f"Error getting PDF link for {link}: {pdf_error}")
                    pdf_links.append('')
            
            logger.bind(phase="data_scrapping").info(f"Successfully scraped {len(subject)} items")
            return subject, html_links, dates, pdf_links
            
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape table error: {e}")
            # Optional: print more debug info
            logger.bind(phase="data_scrapping").error(f"HTML preview: {html[:200] if html else 'No HTML'}")
            return [], [], [], []

    @trace_datapipeline(phase="data_scrapping")
    def scrape_all_pages(self,link,regulator_doc_type,regulator):
        next_page = True

        count = 0
        dic = {}
        driver = get_driver(config=self.config)
        driver.get(link)
                
        while next_page:
            source = driver.page_source
            try:
                pagination = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CLASS_NAME, "pagination")))
                print(pagination)
            finally:
                subject, html_links, dates, pdf_links = self.scrape_table(source)
                lis = list(zip(subject, html_links, dates, pdf_links))
                dic[count] = lis
                count += 1
                if self.incremental:
                    if count  == self.pages:
                        next_page = False

                try: 
                    next_button = driver.find_element(by = By.CSS_SELECTOR, value = 'a[title = Next]')
                except Exception:
                    break
                next_button.click()
                time.sleep(1)

        all_subjects = []
        all_html_links = []
        all_dates = []
        all_pdf_links = []
        for page, items in dic.items():
            all_subjects.extend(item[0] for item in items)
            all_html_links.extend(item[1] for item in items)
            all_dates.extend(item[2] for item in items)
            all_pdf_links.extend(item[3] for item in items)
        cols = ['subject', 'html_link', 'date', 'pdf_link']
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
        # combined_df = pd.concat(dataframes, ignore_index=True)
        return combined_df
    
    @trace_datapipeline(phase="data_scrapping")
    def get_pdf_link(self, html_link):

        def fix_sebi_url_scheme(url):
            """Functions corrects the sebi pdf url if not in proper format"""
            base_url = "https://www.sebi.gov.in"

            # Add base URL if missing
            if not url.startswith("http"):
                url = base_url + url
                return url
            else:
                # Scheme exists, return the original URL
                return url
            
        try:
            circular_source = urlopen(html_link)
            raw_html = circular_source.read()

            # Detect encoding using cchardet
            encoding = cchardet.detect(raw_html)['encoding'] or 'utf-8'

            # Decode bytes using detected encoding
            decoded_html = raw_html.decode(encoding, errors='ignore')

            bs_ = BeautifulSoup(decoded_html, 'html.parser')
            pdf_link = bs_.find("iframe")

            if pdf_link is None or 'src' not in pdf_link.attrs:
                logger.bind(phase="data_scrapping").error(f"No PDF link found in the iframe for {html_link}")
                return html_link
                
            pdf_link = pdf_link['src'].replace("../../../web/?file=", "")
            pdf_link = fix_sebi_url_scheme(pdf_link)
            return pdf_link
            
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"Error getting PDF link: {e}")
            return html_link
