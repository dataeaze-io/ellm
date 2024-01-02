import requests
import urllib.request
from requests import HTTPError

def get_token():
    try:
        response = requests.put("http://169.254.169.254/latest/api/token", headers = {"X-aws-ec2-metadata-token-ttl-seconds": "21600"})
        # If the response was successful, no Exception will be raised
        response.raise_for_status()
    except HTTPError as http_err:
        print(f'HTTP error occurred: {http_err}')  # Python 3.6
    except Exception as err:
        print(f'Other error occurred: {err}')  # Python 3.6
    else:
        # print('Success!')
        return response.content

def get_metadata(token,key = "instance-type"):
    url = f"http://169.254.169.254/latest/meta-data/{key}"
    headers = {"X-aws-ec2-metadata-token": token}
    print(f"{url=}")
    print(f"{headers=}")
    try:
        response = requests.get(url, headers = headers)
        # If the response was successful, no Exception will be raised
        response.raise_for_status()

    except HTTPError as http_err:
        print(f'HTTP error occurred: {http_err}') 

    except Exception as err:
        print(f'Other error occurred: {err}')  

    else:
        # return response.content
        return str(response.content, encoding='utf-8')


def get_metadata_list(lis = ["instance-id", "ami-id", "instance-type"] ):
    # Fetching token
    token = get_token()
    # Fetching metadata
    dic = {}
    for key in lis:
        dic[key] = get_metadata(token, key = key)

    return dic

# metadata = get_metadata_list()
# print(metadata)