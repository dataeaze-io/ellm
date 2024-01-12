import os
import subprocess
import boto3
import app.config.config as cfg
import shutil
import subprocess


class S3Connector:

    def __init__(self, access_key, secret_key, bucket_name, source_location, archive_location):
        self.access_key = access_key
        self.secret_key = secret_key
        self.bucket_name = bucket_name
        self.s3_client = self.create_s3_client()
        self.mount_s3(self.bucket_name, source_location)
        self.put_files_within_dir(source_location, archive_location)

    def create_s3_client(self):
        s3_client = boto3.client(
            's3',
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key
        )
        return s3_client
    
    def is_s3_bucket_mounted(self, local_mount_point):
        try:
            result = subprocess.run(['df', '-h'], stdout=subprocess.PIPE, text=True)
            output_lines = result.stdout.split('\n')

            for line in output_lines:
                if local_mount_point in line:
                    return True

            return False

        except Exception as e:
            print(f"Error checking if S3 bucket is mounted: {e}")
            return False
        
    def mount_s3(self, s3_bucket, local_mount_point):
        s3_bucket = s3_bucket 
        local_mount_point = local_mount_point 
        aws_access_key_id = self.access_key 
        aws_secret_access_key = self.secret_key 
        os.environ['AWS_ACCESS_KEY_ID'] = aws_access_key_id
        os.environ['AWS_SECRET_ACCESS_KEY'] = aws_secret_access_key
        if self.is_s3_bucket_mounted(local_mount_point):
            print(f"The S3 bucket is already mounted to {local_mount_point}")
        else:
            command = f"s3fs {s3_bucket} {local_mount_point}"
            try:
                subprocess.run(command, shell=True, check=True)
                print("Command executed successfully.")
            except subprocess.CalledProcessError as e:
                print(f"Error executing the command: {e}")

    def put_files_within_dir(self, source_dir, destination_dir):
        print("Files copying...")
        file_list = self.list_doc_dir(source_dir, True)
        for file_path in file_list:
            if os.path.isfile(file_path):
                relative_path = os.path.relpath(file_path, source_dir)
                destination_path = os.path.join(destination_dir, relative_path)
                os.makedirs(os.path.dirname(destination_path), exist_ok=True)
                shutil.copy(file_path, destination_path)


        print("Files copied successfully.")
    

    def list_doc_dir(self, Base_dir, recursive_flag):
        file_list = []

        for root, dirs, files in os.walk(Base_dir):
            for file in files:
                file_path = os.path.join(root, file)
                file_list.append(file_path)

            if not recursive_flag:
                break

        return file_list