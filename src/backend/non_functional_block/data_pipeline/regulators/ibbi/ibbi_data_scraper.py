from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
from src.backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper
from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import get_driver
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


class IbbiDataScraper(AbstractDataScraper):
    def __init__(self, config, doc_type, link):
        self.config = config
        self.doc_type = doc_type
        self.link = link
        self.incremental = self.config.get("INCREMENTAL", False)
        self.pages = int(self.config.get("PAGES", 1))
        self.circular_dict = self.config.get('REGULATOR_DOC_TYPE', {})
        self.regulator = self.config['REGULATOR']
        self.metadata_column = ['subject', 'short_description', 'date', 'circular_number', 
                               'document', 'pdf_link', 'pdf_link_hindi', 'html_link']
        
        # Time slicing configuration (optional)
        self.pipeline_type = self.config.get('PIPELINE_TYPE', '')
        self.from_year = int(self.config.get('FROMYEAR', 0)) if self.config.get('FROMYEAR') else None
        self.to_year = int(self.config.get('TOYEAR', 9999)) if self.config.get('TOYEAR') else None
        
        logger.bind(phase="data_scrapping").info(
            f"IBBI Scraper initialized - DocType: {doc_type}, Link: {link}"
        )

    def __is_date_in_range(self, date_str: str) -> bool:
        """
        Checks if the year in the given date falls within the specified range.
        
        Args:
            date_str (str): The date in "dd-mm-YYYY" format.
        
        Returns:
            bool: True if the date is within the range, False otherwise.
        """
        if not self.from_year or not self.to_year:
            return True
            
        try:
            # Parse the date
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Check if the year falls within the range
            return self.from_year <= date_obj.year <= self.to_year
        except ValueError:
            logger.bind(phase="data_scrapping").error(f"Date parsing error for: {date_str}")
            return False

    @trace_datapipeline(phase="data_scrapping")
    def __scrape_table(self, html):
        try:
            bs = BeautifulSoup(html, 'html.parser')
            table = bs.find("table", class_="cols-4")
            
            if not table:
                logger.bind(phase="data_scrapping").warning("Table with class 'cols-4' not found")
                return [], [], [], [], [], [], [], []
            
            rows = table.find_all("tr")[1:]  # Skip the header row
            
            subjects = []
            short_descriptions = []
            dates = []
            circular_numbers = []
            documents = []
            pdf_links = []
            pdf_links_hindi = []
            html_links = []
            
            for row in rows:
                try:
                    cells = row.find_all('td')
                    
                    if len(cells) < 2:
                        continue
                    
                    # Extract and format date
                    date_cell = cells[0].get_text(strip=True)
                    formatted_date = "NA"
                    
                    if date_cell not in ["--", "NA", ""]:
                        try:
                            # Parse date in format '23 Mar, 2023'
                            date_obj = datetime.strptime(date_cell, "%d %b, %Y")
                            formatted_date = date_obj.strftime("%d-%m-%Y")
                            
                            # Check if date is in range for time slicing
                            if (self.pipeline_type == 'TIMESLICING' and 
                                not self.__is_date_in_range(formatted_date)):
                                logger.bind(phase="data_scrapping").debug(
                                    f"Skipping row - date {formatted_date} not in range"
                                )
                                continue
                        except ValueError as e:
                            logger.bind(phase="data_scrapping").error(
                                f"Date parsing error for '{date_cell}': {e}"
                            )
                            formatted_date = "NA"
                    
                    dates.append(formatted_date)
                    
                    # Extract subject
                    subject_cell = cells[1]
                    subject = subject_cell.get_text(strip=True) if subject_cell else "NA"
                    subjects.append(subject if subject and subject != "--" else "NA")
                    
                    # Extract English PDF link from subject cell
                    pdf_link_eng = ""
                    if subject_cell.find('a'):
                        onclick_value = subject_cell.find('a').get('onclick', '')
                        if "newwindow1('" in onclick_value:
                            pdf_link_eng = onclick_value.split("newwindow1('")[1].split("')")[0]
                    
                    # Fallback to third column for PDF link if not found
                    if not pdf_link_eng and len(cells) > 2:
                        pdf_cell = cells[2]
                        if pdf_cell and pdf_cell.find('a'):
                            onclick_value = pdf_cell.find('a').get('onclick', '')
                            if "newwindow1('" in onclick_value:
                                pdf_link_eng = onclick_value.split("newwindow1('")[1].split("')")[0]
                    
                    pdf_links.append(pdf_link_eng if pdf_link_eng else "NA")
                    
                    # Extract Hindi PDF link
                    pdf_link_hindi = "NA"
                    if len(cells) > 3:
                        pdf_cell_hindi = cells[3]
                        if pdf_cell_hindi and pdf_cell_hindi.find('a'):
                            onclick_value = pdf_cell_hindi.find('a').get('onclick', '')
                            if "newwindow1('" in onclick_value:
                                pdf_link_hindi = onclick_value.split("newwindow1('")[1].split("')")[0]
                    
                    pdf_links_hindi.append(pdf_link_hindi)
                    
                    # Placeholder values for fields not in the table
                    short_descriptions.append("NA")
                    circular_numbers.append("NA")
                    documents.append("NA")
                    html_links.append("NA")
                    
                except Exception as row_error:
                    logger.bind(phase="data_scrapping").error(f"Error processing row: {row_error}")
                    continue
            
            return (subjects, short_descriptions, dates, circular_numbers, 
                   documents, pdf_links, pdf_links_hindi, html_links)
                   
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"scrape_table error: {e}")
            return [], [], [], [], [], [], [], []

    @trace_datapipeline(phase="data_scrapping")
    def __scrape_all_pages(self, link, regulator_doc_type, regulator):
        driver = get_driver(self.config)
        next_page = True
        count = 0
        dic = {}
        current_url = link
        page_count = 1
        
        while next_page:
            try:
                logger.bind(phase="data_scrapping").info(
                    f"Scraping page {page_count}: {current_url}"
                )
                driver.get(current_url)
                source = driver.page_source
                
                # Scrape the current page
                (subjects, short_descriptions, dates, circular_numbers, 
                 documents, pdf_links, pdf_links_hindi, html_links) = self.__scrape_table(source)
                
                # Check if we got any data
                if not subjects:
                    logger.bind(phase="data_scrapping").warning(
                        f"No data found on page {page_count}"
                    )
                
                lis = list(zip(subjects, short_descriptions, dates, circular_numbers,
                             documents, pdf_links, pdf_links_hindi, html_links))
                dic[count] = lis
                count += 1
                
                # Check if incremental scraping limit reached
                if self.incremental and page_count == self.pages:
                    logger.bind(phase="data_scrapping").info(
                        f"Reached incremental page limit: {self.pages}"
                    )
                    break
                
                # Find next page
                try:
                    bs = BeautifulSoup(source, 'html.parser')
                    pagination_div = bs.find("div", class_="clearfix lfr-pagination")
                    
                    if not pagination_div:
                        logger.bind(phase="data_scrapping").info(
                            "No pagination controls found. Stopping."
                        )
                        break
                    
                    # Look for Next button
                    next_button = pagination_div.find("a", string=lambda text: text and "Next" in text)
                    
                    if next_button:
                        next_url = next_button.get('href', '')
                        if not next_url.startswith("http"):
                            logger.bind(phase="data_scrapping").info(
                                "Invalid next page URL. Stopping."
                            )
                            break
                        current_url = next_url
                        page_count += 1
                    else:
                        logger.bind(phase="data_scrapping").info(
                            "No 'Next' button found. Reached the last page."
                        )
                        break
                        
                except Exception as pagination_error:
                    logger.bind(phase="data_scrapping").error(
                        f"Pagination error: {pagination_error}"
                    )
                    break
                    
            except Exception as page_error:
                logger.bind(phase="data_scrapping").error(
                    f"Error scraping page {page_count}: {page_error}"
                )
                break
        
        # Close driver
        try:
            driver.quit()
        except Exception:
            pass
        
        # Aggregate all scraped data
        all_subjects = []
        all_short_descriptions = []
        all_dates = []
        all_circular_numbers = []
        all_documents = []
        all_pdf_links = []
        all_pdf_links_hindi = []
        all_html_links = []
        
        for page, items in dic.items():
            all_subjects.extend(item[0] for item in items)
            all_short_descriptions.extend(item[1] for item in items)
            all_dates.extend(item[2] for item in items)
            all_circular_numbers.extend(item[3] for item in items)
            all_documents.extend(item[4] for item in items)
            all_pdf_links.extend(item[5] for item in items)
            all_pdf_links_hindi.extend(item[6] for item in items)
            all_html_links.extend(item[7] for item in items)
        
        # Create DataFrame
        data_dic = dict(zip(
            self.metadata_column,
            [all_subjects, all_short_descriptions, all_dates, all_circular_numbers,
             all_documents, all_pdf_links, all_pdf_links_hindi, all_html_links]
        ))
        
        df = pd.DataFrame(data_dic)
        df['regulator'] = regulator
        df['regulator_document_type'] = regulator_doc_type
        
        logger.bind(phase="data_scrapping").info(
            f"Total scraped: {len(df)} records from {count} pages"
        )
        
        return df

    @trace_datapipeline(phase="data_scrapping")
    def get_new_df(self):
        combined_df = self.__scrape_all_pages(
            link=self.link,
            regulator_doc_type=self.doc_type,
            regulator=self.regulator
        )
        return combined_df