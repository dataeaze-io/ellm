from abc import ABC, abstractmethod
from src.backend.license_manager.aws_license_manager import AWSLicenseManager
from src.backend.license_manager.azure_license_manager import AzureLicenseManager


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
        platform = cfg.get("LICENSE_PLATFORM", "AWS").upper()

        if platform == "AWS":
            return AWSLicenseManager(config=cfg, session=session)
        elif platform == "AZURE":
            return AzureLicenseManager(cfg=cfg, session=session, auth_handler=auth_handler, billing_guard=billing_guard, text_db=text_db)
        else:
            raise ValueError(f"Unsupported LICENSE_PLATFORM: {platform}")
