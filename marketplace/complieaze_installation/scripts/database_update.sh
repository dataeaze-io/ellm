wget -O /home/azureuser/data.zip "https://enterprisellmstorage.blob.core.windows.net/complieaze-installation/data.zip?sp=r&st=2024-11-24T09:57:35Z&se=2025-02-01T17:57:35Z&spr=https&sv=2022-11-02&sr=b&sig=L%2FXwLcoPeareOo2KSH%2BYu4Fh642rlOvjZqqvQTR9cNQ%3D"

unzip /home/azureuser/data.zip -d /home/azureuser/

rm -r /home/azureuser/data.zip 

# # Data ingestion
sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "text"

sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector"

sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/sebi_data_ingestion_config.toml" -t "ingest_dump_data" -d "vector"
#
sudo /home/azureuser/complieaze-data-ingestion -c "/home/azureuser/config/rbi_data_ingestion_config.toml" -t "ingest_dump_data" -d "graph"




