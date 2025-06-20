from bs4 import BeautifulSoup 
import pandas as pd


from src.backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper

from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import get_driver
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class IrdaiDataScraper(AbstractDataScraper):
    def __init__(self,config,doc_type, link):
        self.config = config
        self.doc_type = doc_type
        self.link = link
        self.incremental = self.config["INCREMENTAL"]
        self.pages = int(self.config["PAGES"])
        self.circular_dict = self.config['REGULATOR_DOC_TYPE']
        self.regulator = self.config['REGULATOR']
        self.metadata_column = ['subject', 'sub_title', 'circular_number', 'date','pdf_link','html_link']

    @trace_datapipeline(phase="data_scrapping")
    def __scrape_table(self, html):
        try:
            bs = BeautifulSoup(html, 'html.parser')
            table = bs.find("table", class_="table table-bordered table-hover table-striped")
            rows = table.find_all("tr")[1:]  # Skip the header row
            dates = []
            titles = []
            circular_numbers = []
            documents = []
            pdf_links = []
            html_links = []
            Short_Description=[]
            
            for row in rows:
                short_desc = row.find("td", class_="table-col-shortDesc")
                if short_desc:  # Check if the element exists
                    # Short_Description.append(short_desc.get_text(strip=True))
                    Short_Description.append(short_desc.get_text(strip=True) if short_desc and short_desc.get_text(strip=True) != "--" else "NA")
                date_cell = row.find("td", class_="table-col-lastUpdated")
                title_cell = row.find("td", class_="table-col-subTitle")
                circular_number_cell = row.find("td", class_="table-col-referenceNumber")
                document_cell = row.find("td", class_="table-col-documents")
                
                #dates.append(date_cell.get_text(strip=True) if date_cell else "")
                dates.append(date_cell.get_text(strip=True) if date_cell and date_cell.get_text(strip=True) != "--" else "NA")
                # titles.append(title_cell.get_text(strip=True) if title_cell else "")
                titles.append(title_cell.get_text(strip=True) if title_cell and title_cell.get_text(strip=True) != "--" else "NA")
                # circular_numbers.append(circular_number_cell.get_text(strip=True) if circular_number_cell else "")
                circular_numbers.append(circular_number_cell.get_text(strip=True) if circular_number_cell and circular_number_cell.get_text(strip=True) != "--" else "NA")
                documents.append(document_cell.get_text(strip=True) if document_cell else "")
            
                pdf_link = document_cell.find("a")["href"] if document_cell and document_cell.find("a") else ""
                html_link = title_cell.find("a")["href"] if title_cell and title_cell.find("a") else ""
                
                pdf_links.append(pdf_link)
                html_links.append(html_link)
            return Short_Description, titles, circular_numbers, dates, pdf_links, html_links
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape table error: {e}")
            return [], [], [], [], [], []

    @trace_datapipeline(phase="data_scrapping")
    def __scrape_all_pages(self, link,regulator_doc_type,regulator):
        driver = get_driver(self.config)
        next_page = True

        count = 0
        dic = {}
        driver = driver
        current_url = link
        page_count = 1
        while next_page:
            # print(page_count)
            driver.get(current_url)
            source = driver.page_source
            try:
                Short_Description, titles, circular_numbers, dates, pdf_links, html_links = self.__scrape_table(source)
                lis = list(zip(Short_Description, titles, circular_numbers, dates, pdf_links, html_links))
                dic[count] = lis
                count += 1
                if self.incremental.lower()=='true' and page_count==self.pages:
                    break

                try: 

                    bs = BeautifulSoup(source, 'html.parser')
                    pagination_div = bs.find("div", class_="clearfix lfr-pagination")
                    # print(pagination_div)
                    if not pagination_div:
                        print("No pagination controls found. Stopping.")
                        break
                    
                    next_button = pagination_div.find("a", string="""
					
						
							Next
						
					
				""")

                    
                    if next_button:
                        next_url = next_button['href']
                        current_url = next_url
                        # print(current_url)
                        if not current_url.startswith("http"):
                            break
                        page_count += 1
                    else:
                        print("No 'Next' button found. Reached the last page.")
                        break
                except Exception as e:
                    print(e)
                    break
            except Exception as e:
                print(e)
                break


        all_Short_Description = []
        all_titles = []
        all_circular_numbers = []
        all_dates = []
        all_pdf_links=[]
        all_html_links=[]
        for page, items in dic.items():
            all_Short_Description.extend(item[0] for item in items)
            all_titles.extend(item[1] for item in items)
            all_circular_numbers.extend(item[2] for item in items)
            all_dates.extend(item[3] for item in items)
            all_pdf_links.extend(item[4] for item in items)
            all_html_links.extend(item[5] for item in items)
        cols = self.metadata_column#['short_description', 'titles', 'circular_number', 'date','pdf_link','html_link']
        data_dic = dict(zip(cols, [all_Short_Description, all_titles, all_circular_numbers, all_dates, all_pdf_links, all_html_links]))
        df = pd.DataFrame(data_dic)
        df['regulator'] = regulator
        df['regulator_document_type'] = regulator_doc_type
        return df
    
    @trace_datapipeline(phase="data_scrapping")
    def get_new_df(self):
        combined_df = self.__scrape_all_pages(link=self.link, regulator_doc_type=self.doc_type,regulator=self.regulator)
        return combined_df