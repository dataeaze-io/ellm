# import boto3
# from datetime import datetime
# import pytz
# import functools
# from flask import jsonify, request
# import uuid
# from botocore.exceptions import EndpointConnectionError


# class LicenseManager:
#     """
#     A class to manage AWS License usage and validation.

#     Attributes:
#     ----------
#     config : dict
#         Configuration settings, including AWS License details.
#     session : dict
#         User session information containing authentication tokens.
#     sts_client : boto3.client
#         Boto3 STS client to assume roles with web identity.

#     Methods:
#     -------
#     license_period_validator(func):
#         Decorator to validate the license period and usage before processing a request.
#     __use_checkout_license(name):
#         Performs a license checkout operation for the given entitlement.
#     __is_count_exceeded():
#         Checks if the usage count of a specific license entitlement has been exceeded.
#     __get_aws_client():
#         Assumes a role and creates an AWS License Manager client.
#     """
#     def __init__(self, config, session) -> None:
#         """
#         Initializes the LicenseManager with configuration and session details.

#         Parameters:
#         ----------
#         config : dict
#             Configuration settings, including AWS License details.
#         session : dict
#             User session information containing authentication tokens.
#         """
#         self.config = config
#         self.session = session
#         self.sts_client = boto3.client('sts')


#     def license_validator(self, func):
#         """
#         Decorator to validate the license period and usage before processing a request.

#         Parameters:
#         ----------
#         func : function
#             The function to be decorated.

#         Returns:
#         -------
#         function
#             The wrapped function with license validation.
#         """
#         @functools.wraps(func)
#         def wrapper( *args, **kwargs):
#             try:
#                 client = self.__get_aws_client()
#                 response = client.get_license(LicenseArn=self.config['LICENSE']['LICENSEARN'])
#                 now_utc = datetime.now(pytz.utc)
#                 ist = pytz.timezone('Asia/Kolkata')
#                 now_ist = now_utc.astimezone(ist)
#                 api_endpoint = request.url
#                 print("api endpoint:", api_endpoint, flush=True)

#                 # Extract the begin and end dates from the response
#                 begin_date = response["License"]['Validity']['Begin']
#                 end_date = response["License"]['Validity']['End']
                
#                 # Convert the begin and end dates to datetime objects in UTC
#                 begin = datetime.strptime(begin_date, '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=pytz.utc)
#                 end = datetime.strptime(end_date, '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=pytz.utc)
                
#                 # Convert the begin and end times to IST
#                 begin_ist = begin#.astimezone(ist)
#                 end_ist = end#.astimezone(ist)
#                 now_ist_plus_one_day = now_ist #- timedelta(days=1)

#                 # Format the IST times as ISO strings
#                 iso_format_time_now_ist = now_ist_plus_one_day.strftime('%Y-%m-%dT%H:%M:%S.%fZ').replace('.000000Z', '.000Z')
#                 iso_format_time_ist_b = begin_ist.strftime('%Y-%m-%dT%H:%M:%S.%fZ').replace('.000000Z', '.000Z')
#                 iso_format_time_ist_e = end_ist.strftime('%Y-%m-%dT%H:%M:%S.%fZ').replace('.000000Z', '.000Z')

#                 # Check if the current IST time is within the range
#                 is_within_range = iso_format_time_ist_b <= iso_format_time_now_ist <= iso_format_time_ist_e
#                 print("!@#$%^", is_within_range, iso_format_time_now_ist, iso_format_time_ist_e, iso_format_time_ist_b, flush=True)
#                 name = api_endpoint.split("/")[-1]
#                 check_count = self.__is_count_exceeded(name)
#                 if check_count:
#                         return jsonify(
#                         {
#                             "content_type": "DzTextUiComponent",
#                             "content":{"asstresponse": f"Your license {name} count exceeded. Please renew it to continue the service."},
#                             },
#                             )
#                 elif not is_within_range:
#                     return jsonify(
#                         {
#                             "content_type": "DzTextUiComponent",
#                             "content":{"asstresponse": "Your license has expired. Please renew it to continue the service."},
#                             },
#                             )
#                 else:
#                     self.__use_checkout_license(name)
                
                
#                 return func(*args, **kwargs)
#             except EndpointConnectionError:
#                 return jsonify(
#                         {
#                             "content_type": "DzTextUiComponent",
#                             "content":{"asstresponse": "Cannot connect to the endpoint"},
#                             },
#                             )
        
#         return wrapper
    
#     def __use_checkout_license(self, name):
#         """
#         Performs a license checkout operation for the given entitlement.

#         Parameters:
#         ----------
#         name : str
#             The name of the entitlement to checkout.
#         """
#         client_token = str(uuid.uuid4())
#         try:
#             self.__get_aws_client().checkout_license(
#                 Beneficiary= self.config['LICENSE']["BENEFICIERY"],
#                 ProductSKU=self.config['LICENSE']["PRODUCT"],
#                 CheckoutType='PERPETUAL',
#                 Entitlements=[{
#                     'Name': name,
#                     'Value': '1',
#                     'Unit': 'Count'
#                 }],
#                 ClientToken=client_token,
#                 KeyFingerprint=self.config['LICENSE']["ISSUERKEY"]
#             )
#         except Exception:
#             print("Error while checkout")

#     def __is_count_exceeded(self, name):
#         """
#         Checks if the usage count of a specific license entitlement has been exceeded.

#         Returns:
#         -------
#         tuple
#             A tuple where the first element is a boolean indicating if the count has been exceeded,
#             and the second element is the name of the entitlement if exceeded.
#         """
#         a = self.__get_aws_client().get_license_usage(
#                                 LicenseArn=self.config['LICENSE']['LICENSEARN']
#                             )
#         for i in a["LicenseUsage"]["EntitlementUsages"]:
#             if i["Name"] == name:
#                 if int(i["ConsumedValue"]) == int(i["MaxCount"]):
#                     return True
#                 else:
#                     return False
#         return False





#     def __get_aws_client(self):
#         """
#         Assumes a role and creates an AWS License Manager client.

#         Returns:
#         -------
#         boto3.client
#             A boto3 client for AWS License Manager.
#         """
#         auth_header = request.headers.get('Authorization')
#         if auth_header:
#             parts = auth_header.split()
#             if len(parts) == 2 and parts[0].lower() == 'bearer':
#                 token = parts[1]
#         else:
#             token = self.session["id_token"]

#         response = self.sts_client.assume_role_with_web_identity(
#             RoleArn= self.config['LICENSE']['ROLEARN'], 
#             RoleSessionName='LicenseConsumptionSession',
#             WebIdentityToken=token
#         )
#         credentials = response['Credentials']
#         access_key = credentials['AccessKeyId']
#         secret_key = credentials['SecretAccessKey']
#         session_token = credentials['SessionToken']
#         client = boto3.client(
#                 'license-manager',region_name=self.config["LICENSE"]["REGION"],
#                 aws_access_key_id=access_key,
#                 aws_secret_access_key=secret_key,
#                 aws_session_token=session_token,
                    
#                 )
#         return client


























from abc import ABC, abstractmethod
from backend.license_manager.aws_license_manager import AWSLicenseManager
from backend.license_manager.azure_license_manager import AzureLicenseManager


class LicenseManager(ABC):
    """
    Abstract base class for cloud platform License Managers (AWS/Azure).
    """
    
    @abstractmethod
    def license_validator(self, func):
        pass


class LicenseManagerFactory:
    """
    Factory class to return the appropriate LicenseManager instance based on platform.
    """

    @staticmethod
    def get_license_manager(cfg, session, auth_handler, billing_guard, text_db):
        platform = cfg.get("PLATFORM", "AWS").upper()

        if platform == "AWS":
            return AWSLicenseManager(config=cfg, session=session)
        elif platform == "AZURE":
            return AzureLicenseManager(cfg=cfg, session=session, auth_handler=auth_handler, billing_guard=billing_guard, text_db=text_db)
        else:
            raise ValueError(f"Unsupported PLATFORM: {platform}")
