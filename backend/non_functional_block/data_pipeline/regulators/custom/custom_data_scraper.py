from bs4 import BeautifulSoup 
import time
import pandas as pd
from urllib.request import urlopen
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import ElementClickInterceptedException


from backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper

from backend.non_functional_block.data_pipeline.core.datascraper_utils import convert_date_format, get_driver

class CustomDataScraper(AbstractDataScraper):
    def __init__(self,config,doc_type, link):
        
        self.config = config
        self.doc_type = doc_type
        self.link = link
        self.incremental = bool(self.config["INCREMENTAL"])
        self.pages = int(self.config["PAGES"])
        self.circular_dict = self.config['REGULATOR_DOC_TYPE']
        self.regulator = self.config['REGULATOR']
        
    
    def scrape_rbi_table(self,html):
        try:
            # bs = get_bs_object(html)
            bs = BeautifulSoup(html, 'html.parser')
            table = bs.find_all('div', class_="notification-row-each-inner")
            subject = [row.find('span', class_='mtm_list_item_heading truncatedContent font-resized').get_text(strip=True) for row in table]
            html_links = [row.find('a').get('href') for row in table]
            dates = [convert_date_format(row.find('span').get_text(strip=True)) for row in table]
            pdf_links = [row.find('a', class_='matomo_download').get('href') for row in table]
            # print('dates:',table[0].find('span').get_text(strip=True),flush=True)

            return subject, html_links, dates, pdf_links
        except Exception as e:
            print(f"scrape table error {e}")
            return [], [], [], []
    
    def scrape_circulars_rbi_table(self,html):
        try:
            # bs = get_bs_object(html)
            bs = BeautifulSoup(html, 'html.parser')
            row = bs.find_all('td', class_="font-resized")
            subject = [row[i].get_text() for i in range(3, len(row), 5)]
            html_links = [row[i].find('a').attrs['href'] for i in range(0, len(row), 5)]
            dates = [convert_date_format(row[i].get_text()) for i in range(1, len(row), 5)]
            pdf_links = [self.get_pdf_circular_link(i) for i in html_links]
            
            return subject, html_links, dates, pdf_links
        except Exception as e:
            print(f"scrape table error {e}")
            return [], [], [], []
    
    def get_pdf_circular_link(self,html_link):
        circular_source = urlopen(html_link)
        bs = BeautifulSoup(circular_source, 'html.parser')
        pdf_link = bs.find_all('div', class_ = 'download-pdf-wrapper')[0].find('a').attrs['href']
        return pdf_link
    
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
                
              

#                 try: next_button = driver.find_element(by = By.CSS_SELECTOR, value = 'span[title = Next]')
#                 try: next_button = next_button = driver.find_element(By.ID, 'fehs____')
#                 except: break
                
                
                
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
        
    def get_new_df(self):
        # dataframes = []
        # for doc_type, link in tqdm(self.circular_dict.items(),desc="Scraping data", unit=self.regulator):
            # print(doc_type,link)
        combined_df = self.scrape_all_pages(link=self.link, regulator_doc_type=self.doc_type,regulator=self.regulator)
        # combined_df = pd.concat(dataframes, ignore_index=True)
        return combined_df

    # def download_pdf(self,df_to_process,destination_path,id_list):
    #     df_to_process = df_to_process.reset_index(drop=True)
        
    #     pdf_link = df_to_process['pdf_link'][0]
        
    #     id = generate_pdf_id_from_url(pdf_link)
    #     if id in id_list:
    #         id = generate_id_from_name_date_html_link(date_str=df_to_process['date'][0],circular_name=df_to_process['subject'][0],html_link=df_to_process['html_link'][0])
    #     df_to_process.loc[:, 'id'] = ''
    #     df_to_process.loc[0, 'id'] = id
    #     pdf_save_location = destination_path + "/" + id + ".pdf"
    #     download_pdf_from_url(pdf_link, pdf_save_location)
 
    #     return df_to_process
            