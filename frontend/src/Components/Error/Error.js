import React from 'react';
import './Error.css'; // Create this CSS file to style the page according to your existing design

const ErrorPage = () => {
    return (
        <div className="error-container">
            <div className="error-card">
            <img 
                    src="/denied_access.png" 
                    alt="Complieaze Logo" 
                    className="error-logo"
                />
            <div className="access-logo">
                <span style={{ color: "#3F9BA1" }}>Compli</span>
                <span style={{ color: "#000" }}>eaze</span>
              </div>
                <h1 className="error-title">Access Denied</h1>
                <p className="error-message">
                It appears that you do not have a valid SaaS subscription for our application.
                </p>
                <p className="error-message">
                To access and use the service, an active subscription is required.
                </p>
                <p className="error-message">
                Please visit the&nbsp;
                <a href="https://azuremarketplace.microsoft.com/" target="_blank" rel="noopener noreferrer">
                    Azure Marketplace
                </a>
                &nbsp;or click the button below to get your subscription plan.
                </p>
                <button
                    className="contact-button"
                    onClick={() => window.location.href = 'https://portal.azure.com/#view/Microsoft_Azure_Marketplace/GalleryItemDetailsBladeNopdl/id/dataeazesystemspvtltd1720620091242.complieaze_saas/selectionMode~/false/resourceGroupId//resourceGroupLocation//dontDiscardJourney~/false/selectedMenuId/privateOffers/launchingContext~/%7B%22galleryItemId%22%3A%22dataeazesystemspvtltd1720620091242.complieaze_saascomplieaze_saas_plan_id12345%22%2C%22source%22%3A%5B%22GalleryFeaturedMenuItemPart%22%2C%22VirtualizedTileDetails%22%5D%2C%22telemetryId%22%3A%2225b759cd-fcd5-4c8d-a433-4b746eb17ef8%22%7D'}
                >
                    Get Subscription Plan
                </button>
                
            </div>
        </div>
    );
};

export default ErrorPage;
