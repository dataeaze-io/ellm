import importlib
from tqdm import tqdm
import pandas as pd
import asyncio
import os

import logging

from backend.non_functional_block.data_pipeline.core.datascraper_utils import handle_gracefully, generate_pdf_id_from_url,\
      download_pdf_from_url, download_pdf_from_html_text, generate_id_from_html_text

from backend.non_functional_block.data_pipeline.utils.logging_config import logger


from backend.utils.tracer import trace_datapipeline

class DataPullManager():
    def __init__(self,config:dict, textdb, doc_type, link):
        self.config = config
        self.textdb = textdb
        self.doc_type = doc_type
        self.link = link
        results = self.textdb.execute_query("SELECT id FROM docmeta where meta->>'doc_type' = 'document'")
        self.textdb_doc_ids = [i['id'] for i in results]
        
    @trace_datapipeline(phase="data_scrapping")
    def get_scraper(self)->object:
        try:
            logger.bind(phase="data_scrapping").info(f"In Data Pull Manager get_scraper method for {self.config['REGULATOR']}")
            full_import_path = f"backend.non_functional_block.data_pipeline.regulators.{self.config['REGULATOR'].lower()}.{self.config['REGULATOR'].lower()}_data_scraper"
            
            scraper_class_name = f"{self.config['REGULATOR'].capitalize()}DataScraper"
            scraper_class = getattr\
                (importlib.import_module(full_import_path), scraper_class_name)
            # print(scraper_class)
            return scraper_class(config=self.config, doc_type=self.doc_type, link=self.link)
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"Failed to get scraper for {self.config['REGULATOR']}: {e}")
            handle_gracefully(e)
            return False

    

    @trace_datapipeline(phase="data_scrapping")
    def generate_id_and_download_pdf(self,df_to_process,connector, metadata_column):
        try:
            pdf_folder_path = connector.get_destination_pdf_folder_path()
            logger.bind(phase="data_scrapping").info(f"Dataframe to process {df_to_process}")
            logger.bind(phase="data_scrapping").info(f"Dataframe shape {df_to_process.shape}")
            print("df_to_process!!", df_to_process, flush=True)

            # Initialize CSV path and check if it exists
            csv_path = connector.get_csv_file_path()
            if connector.path_exists(csv_path):
                df_existing = connector.read_csv()
                # id_list = df_existing['id'].tolist()
            else:
                # Initialize an empty DataFrame with column names
                columns = metadata_column.append('id')#['short_description', 'titles', 'circular_number', 'date','pdf_link','html_link',"id"]
                df_existing = pd.DataFrame(columns=columns)

            for i in tqdm(range(len(df_to_process)), desc="Updating new data"):
                print("$$$", i, flush=True)
                df_row = df_to_process.iloc[i:i+1].reset_index(drop=True)
                pdf_link = df_row['pdf_link'][0]

                if pdf_link.endswith('.pdf') or pdf_link.endswith('.PDF') or pdf_link.endswith('download=true'):
                    doc_id = generate_pdf_id_from_url(pdf_link)
                    if  doc_id is None or doc_id in self.textdb_doc_ids:
                        # id = generate_id_from_name_date_html_link(date_str=df_row['date'][0], circular_name=df_row['subject'][0], html_link=df_row['html_link'][0])
                        continue
                    df_row.loc[:, 'id'] = doc_id

                    pdf_save_location = self.config[self.config["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"]+ "/"+self.config[self.config["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]+"/"+ f"{doc_id}.pdf"
                    print("$$$$5", pdf_link, pdf_save_location, flush=True)
                    download_pdf_from_url(pdf_link, pdf_save_location, connector)

                if pdf_link.endswith('.html') or pdf_link.endswith('.HTML'):
                    doc_id = generate_id_from_html_text(pdf_link)
                    if doc_id in self.textdb_doc_ids:
                        continue
                    df_row.loc[:, 'id'] = doc_id

                    pdf_save_location = os.path.join(pdf_folder_path, f"{doc_id}.pdf")
                    asyncio.get_event_loop().run_until_complete(download_pdf_from_html_text(pdf_link, pdf_save_location))

                # Append new data to the existing DataFrame
                df_existing = pd.concat([df_existing, df_row], ignore_index=True)

                connector.save_csv(df_existing, mode='w', header=True)
        except Exception:
            print("Error while generate_id_and_download_pdf ")
            
        

    def run(self,connector):
        logger.bind(phase="data_scrapping").info("In Data Pull Manager run method")
        scraper = self.get_scraper()
        df_new = scraper.get_new_df()

        self.generate_id_and_download_pdf(df_to_process=df_new,connector=connector, metadata_column = scraper.metadata_column)



