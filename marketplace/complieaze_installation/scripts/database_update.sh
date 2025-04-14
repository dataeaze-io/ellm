
wget -O /home/azureuser/data.zip "https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/data.zip?sp=r&st=2025-01-10T12:33:12Z&se=2025-12-30T20:33:12Z&spr=https&sv=2022-11-02&sr=b&sig=43qSfg3pd%2BxqJehu%2BT6sEuHNtZ%2Bk78FjXXMgfjIPLlM%3D"

unzip -o /home/azureuser/data.zip -d /home/azureuser/

rm -r /home/azureuser/data.zip 

# Data ingestion
sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "text"

sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector"

sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/sebi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector"

sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "graph"






















