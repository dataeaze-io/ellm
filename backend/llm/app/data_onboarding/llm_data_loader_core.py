from app.data_onboarding.connector import S3Connector
from app.data_onboarding.reader import Reader
import app.config.config as cfg


class LLMDataLoaderCore:

    def __init__(self, connector_type, source_location, archive_location, bucket_name = None):
        self.connector_type = connector_type
        self.connector_object = None
        # self.reader_type = reader_type
        # self.reader_object = reader_object
        self.source_location = source_location
        self.archive_location = archive_location
        if bucket_name is not None:
            self.bucket_name = bucket_name

        self.load_configuration()

    def load_configuration(self):
        if self.connector_type == 's3':
            self.connector_object = S3Connector(cfg.AWS_ACCESS_KEY_ID, cfg.AWS_SECRET_ACCESS_KEY, self.bucket_name, self.source_location, self.archive_location)

    # def load_data_for_filepath(self):
    #     self.connector_object.mount_s3(cfg.BUCKET_NAME+':/'+cfg.S3_PREFIX, cfg.S3_MOUNT)
    #     self.connector_object.put_file(self.source_location, self.archive_location)



        

    