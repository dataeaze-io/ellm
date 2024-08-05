from pathlib import Path
import pandas as pd

from backend.non_functional_block.data_pipeline.core.abstract_connector import AbstractConnector

class LocalConnector(AbstractConnector):
    def __init__(self,config):
        self.config = config
        
        self.destination_folder_path = self.config['LOCAL']['DESTINATION_FOLDER_PATH']
        csv_file_name = self.config['LOCAL']['CSV_FILE_NAME'] 
        pdf_folder_name = self.config['LOCAL']['PDF_FOLDER_NAME'] 
        
        self.csv_file_name = self.ensure_csv_extension(csv_file_name)
        self.csv_file_path = self.destination_folder_path + "/" + self.csv_file_name
        
        self.landing_folder_path = self.destination_folder_path + "/" + pdf_folder_name
        self.processed_pdf_folder_path = self.destination_folder_path + "/" + self.config['LOCAL']['PROCESSED_PDF_FOLDER'] 
        self.create_folder_if_not_exists(self.landing_folder_path)
        self.create_folder_if_not_exists(self.processed_pdf_folder_path)        
                    
    def ensure_csv_extension(self,filename):
        if not filename.lower().endswith('.csv'):
            filename += '.csv'
        return filename
    
    def path_exists(self,path):
        return Path(path).exists()
    
    def read_csv(self):
        return pd.read_csv(self.csv_file_path)
    
    def save_csv(self, df,mode='w',header=True):
        df.to_csv(self.csv_file_path, mode=mode, header=header, index=False)
        
    def get_destination_folder_path(self):
        return self.destination_folder_path
    
    def get_destination_pdf_folder_path(self):
        return self.landing_folder_path
    
    def get_processed_pdf_folder_path(self):
        return self.processed_pdf_folder_path
    
    
    def get_csv_file_path(self):
        return self.csv_file_path
    
    def create_folder_if_not_exists(self,folder_path):
        path = Path(folder_path)
        # Create the directory if it does not exist
        path.mkdir(parents=True, exist_ok=True)
    
    # def create_csv_if_not_exits(self,csv_path):
    #     if not self.path_exists(self.csv_file_path):  
    #         columns = self.config['MERGE_COLUMNS']
    #         df = pd.DataFrame(columns=columns)
    #         self.save_csv(df)
        

        
# connector = LocalConnector(config=test_config)


    