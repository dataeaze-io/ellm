import requests
import time
import pandas as pd
from bs4 import BeautifulSoup 
from backend.non_functional_block.data_pipeline.core.abstract_datascraper import AbstractDataScraper


class NpciDataScraper(AbstractDataScraper):
    def __init__(self,config,doc_type, link) -> None:
        print("doc_type", doc_type, type(doc_type), flush=True)
        self.config = config
        self.year_list = config["YEAR_LIST"]
        self.link = link
        self.regulator = self.config['REGULATOR']
        self.regulator_doc_type = doc_type.split("_")[1]
        self.category = doc_type.split("_")[0]
        self.metadata_column = ["pdf_link"]


    def __get_html_to_process(self):
        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        max_retries = 12
        retry_delay = 2  # seconds between retries

        for attempt in range(1, max_retries + 1):
            try:
                print(f"Attempt {attempt}...")
                response = requests.get(self.link, headers=headers, timeout=10)
                soup = BeautifulSoup(response.content, 'html.parser')
                html = soup.find("div", class_="col-sm-9")
                print("Request successful!")
                break  # Exit the loop if the request is successful
            except requests.exceptions.RequestException as e:
                print(f"Attempt {attempt} failed: {e}")
                if attempt < max_retries:
                    print(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                else:
                    print("All attempts failed.")
                    html = None
        return html

    def __scrape_all_data(self, html):
        titles=[]
        pdf_links=[]
        for i in self.year_list:
            doc_2024 = html.find("div", class_="hideDD", id=f"year{i}")
            if doc_2024 is not None:
                all_pdf=doc_2024.find_all(class_="pdf-item")
                print("all_pdf")
                for j in all_pdf:
                    # p_tag = j.find("p")
                    # if p_tag:  # Ensure <p> tag exists
                    #     title = self.__preprocess_title(p_tag.get_text(strip=True))
                    # else:
                    #     title = "NA"  # Set a default value if no <p> tag is found
                    # titles.append(title)
                    
                    pdf_link = j.find("a", href=True)
                    if pdf_link:  # Ensure the tag exists
                        pdf_link = "https://www.npci.org.in"+pdf_link['href']
                    else:
                        pdf_link="NA"
                    pdf_links.append(pdf_link)
            else:
                continue
        cols = self.metadata_column
        data_dic = dict(zip(cols, [pdf_links]))
        df = pd.DataFrame(data_dic)
        df['regulator'] = self.regulator
        df['regulator_document_type'] = self.regulator_doc_type
        df['category'] = self.category
        return df

    def __preprocess_title(self, title):
        keywords = ["circular", "upi"]
        if "|" in title:  # Use em dash
            text=title.split("|")[-1].strip()
            if text[0:2].lower()=='fy':
                text = text.split("–", 1)[-1]
            if text[0:2].lower()=='fy':
                text = text.split("-", 2)[-1]
            print(text)
        elif any(keyword in title[0:10].lower() for keyword in keywords):
            dash_index = title.find('-')
            minus_index = title.find('–')
        
            # Determine which character comes first
            first_char_index = min(dash_index if dash_index != -1 else float('inf'),
                                minus_index if minus_index != -1 else float('inf'))
        
            if first_char_index != float('inf'):
                text = title[first_char_index + 1:]
            else:
                text = title
        else:
            text = title
        return text.strip()

    def get_new_df(self):
        html = self.__get_html_to_process()
        if html is not None:
            df = self.__scrape_all_data(html=html)
            df = df[df["pdf_link"] != "NA"]
        else:
            df = pd.DataFrame(columns=self.metadata_column)
        return df

