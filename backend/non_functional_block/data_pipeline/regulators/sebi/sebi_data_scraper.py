from bs4 import BeautifulSoup 
import time
import pandas as pd
from urllib.request import urlopen
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait
from backend.utils.tracer import trace_datapipeline
from backend.non_functional_block.data_pipeline.utils.logging_config import logger


from backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper

from backend.non_functional_block.data_pipeline.core.datascraper_utils import convert_date_format, get_driver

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
        
    
    def scrape_table(self,html):
        try:
            bs = BeautifulSoup(html, 'html.parser')
            table = bs.find("table", {"id" : "sample_1"})
            rows = table.find("tbody").find_all("tr")
            a_tags = [i.find("a") for i in rows]
            html_links = [i.attrs.get('href') for i in a_tags]
            subject = [i.text for i in a_tags]
            dates = [convert_date_format(i.find("td").text) for i in rows]
            pdf_links = [self.get_pdf_link(i) for i in html_links]
            return subject, html_links, dates, pdf_links
        except Exception:
            print("scrape table error")
            return [], [], [], []

    
    def scrape_all_pages(self,link,regulator_doc_type,regulator):
        next_page = True

        count = 0
        dic = {}
        driver = get_driver(config=self.config)
        driver.get(link)
        while next_page:
            source = driver.page_source
            try:
                pagination = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, "pagination")))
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
            bs_ = BeautifulSoup(circular_source, 'html.parser')
            pdf_link = bs_.find("iframe")
            pdf_link = pdf_link['src'].replace("../../../web/?file=","")
            pdf_link = fix_sebi_url_scheme(pdf_link)
            return pdf_link
        except Exception:
            return html_link
        
    
    # def download_pdf(self,df_to_process,destination_path,id_list)-> pd.DataFrame:
    #     df_to_process = df_to_process.reset_index(drop=True)
        
    #     url = df_to_process['html_link'][0]
    #     pdf_link = self.get_pdf_link(url)
    #     if pdf_link != 'NA':
    #         df_to_process.loc[:, 'pdf_link'] = ''
    #         df_to_process.loc[0, 'pdf_link'] = pdf_link
    #         id = generate_pdf_id_from_url(pdf_link)
    #         if id in id_list:
    #             id = generate_id_from_name_date_html_link(date_str=df_to_process['date'][0],circular_name=df_to_process['subject'][0],html_link=df_to_process['html_link'][0])
    #         df_to_process.loc[:, 'id'] = ''
    #         df_to_process.loc[0, 'id'] = id
    #         pdf_save_location = destination_path + "/" + id + ".pdf"
    #         download_pdf_from_url(pdf_link, pdf_save_location)
    #     else:
    #         df_to_process.loc[:, 'pdf_link'] = ''
    #         df_to_process.loc[0, 'pdf_link'] = df_to_process['html_link'][0]
    #         id = generate_id_from_name_date_html_link(date_str=df_to_process['date'][0],circular_name=df_to_process['subject'][0],html_link=df_to_process['html_link'][0])
    #         df_to_process.loc[:, 'id'] = ''
    #         df_to_process.loc[0, 'id'] = id
    #         pdf_save_location = destination_path + "/" + id + ".pdf"
    #         asyncio.get_event_loop().run_until_complete(download_pdf_from_html_text(url,pdf_save_location))
            
    #     return df_to_process
