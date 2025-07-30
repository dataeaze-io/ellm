import React, { useEffect, useState } from 'react';
import axios from 'axios';
import config from "../../config";
import { FiLogOut } from "react-icons/fi"; 
import { MdAdminPanelSettings } from "react-icons/md"; 
import { BsClipboardData } from "react-icons/bs"; 
import DOMPurify from "dompurify";
import RegulatorDetails from './RegulatorDetails'; 
import './RegulatorList.css';
import MissingDocsDetails from './MissingDocsDetails';
import InvalidDocsDetails from './InvalidDocsDetails';

const DocSyncStatus = () => {
  const [regulatorData, setRegulatorData] = useState([]);
  const [selectedRegulator, setSelectedRegulator] = useState(null); 
  const [isPromptMode, setIsPromptMode] = useState(false);
  const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] = useState(false);
  const [isSuperAdmin, setIsSuperAdmin] = useState(false);
  const [isAuditAdmin, setIsAuditAdmin] = useState(false);
  const [regulators, setRegulators] = useState([]);
  const [showMissing, setShowMissing] = useState(false);
  const [showInvalid, setShowInvalid] = useState(false);
  const [userDetails, setUserDetails] = useState(null);
  const [publicregulatorList, setpublicRegulatorList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
    
  const handleDetailsClick = (regulatorName) => {
    setSelectedRegulator(regulatorName);
    setShowMissing(false);
    setShowInvalid(false);
  };

  const handleShowMissing = () => {
    setShowMissing(true);
    setShowInvalid(false);
  };

  const handleShowInvalid = () => {
    setShowInvalid(true);
    setShowMissing(false);
  };


  useEffect(() => {
    setLoading(true);
        setError(false);
    axios.get('/api/regulators/completeness')
      .then(response => {
        if (response.status === 200 && response.data.overall_completeness_data) {
          setRegulatorData(response.data.overall_completeness_data); 
        } else {
          setError(true);
        }
      })
      .catch(() => setError(true))
        .finally(() => setLoading(false));
  }, []);


   const fetchPublicRegulators = async () => {
        try {
          const response = await axios.get(config.GET_PUBLIC_REGULATOR);
          setpublicRegulatorList(response.data);
        } catch (error) {
          console.error("Error fetching regulator list", error);
        }
      };

  useEffect(() => {
    const fetchUserDetails = async () => {
      try {
        const response = await axios.get(config.GET_USERNAME_API);
        const data = response.data;
        setUserDetails(data);
      } catch (error) {
        console.error('Error fetching user details:', error);
      }
    };
    fetchUserDetails();
   fetchPublicRegulators();
  }, []);

const openPdfInMinimizedWindow3 = (htmlContent) => {
    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;

    const windowWidthPercentage = 60;
    const windowHeightPercentage = 60;

    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;

    const topPosition = screenHeight / 2 - windowHeight / 2;
    const leftPosition = screenWidth / 2 - windowWidth / 2;

    const newWindow = window.open(
      "",
      "_blank",
      `width=${windowWidth}, height=${windowHeight}, top=${topPosition}, left=${leftPosition}`
    );

    // if (newWindow) {
    //   newWindow.focus();
    //   newWindow.document.write(htmlContent);
    //   newWindow.document.close();
    // }
    if (newWindow) {
      newWindow.focus();
      const sanitizedHtmlContent = DOMPurify.sanitize(htmlContent);

      newWindow.document.write(sanitizedHtmlContent);
      // newWindow.document.write(htmlContent);
      newWindow.document.close();
    }
  };

  const toggleUserProfileDropdown = () => {
    setIsUserProfileDropdownOpen(!isUserProfileDropdownOpen);
  };


 const handleUserOptionClick = async (option) => {
    switch (option) {
      case "Logout":
        try {
          // Fetch the authentication type
          const authTypeResponse = await fetch(config.LOGOUT_API, {
            method: "POST",
            credentials: "include",
          });
          if (!authTypeResponse.ok) {
            throw new Error("Failed to get authentication type");
          }

          const authTypeData = await authTypeResponse.json();
          const authType = authTypeData.authentication_type;
          let logoutUrl;
          if (authType === "Microsoft") {
            logoutUrl = config.MICROSOFT_LOGOUT;
          } else if (authType === "Google") {
            logoutUrl = config.GOOGLE_LOGOUT;
          } else {
            throw new Error("Unknown authentication type");
          }

          const response = await fetch(logoutUrl, {
            method: "GET",
            credentials: "include",
          });
          if (response.ok) {
            window.location.href = config.LOGIN_PAGE;
          } else {
            console.error("Logout failed:", response);
          }
        } catch (error) {
          console.error("There was an error logging out", error);
        }
        break;
      case "Generate Token":
        fetch(config.GENERATE_TOKEN, {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({}),
        })
          .then((response) => response.json())
          .then((data) => {
            const token = data.token;
            let htmlContent = `
                  <!DOCTYPE html>
                  <html lang="en">
                  <head>
                      <meta charset="UTF-8">
                      <meta name="viewport" content="width=device-width, initial-scale=1.0">
                      <title>Token</title>
                      <style>
                          body {
                              font-family: 'Manrope';
                              margin: 0;
                              padding: 20px;
                              background-color: #f8f9fa;
                          }
                          h1 {
                              margin-top: 0;
                          }
                      </style>
                  </head>
                  <body>
                      <h1>Token</h1>
                      <p>${token}</p>
              `;

            if (token !== "Unable to generate token. Please try again.") {
              htmlContent += `
                      <p>Please copy this token as it won't be visible afterwards.</p>
                  `;
            }

            htmlContent += `
                  </body>
                  </html>
              `;

            openPdfInMinimizedWindow3(htmlContent);
          })
          .catch((error) => {
            console.error("Failed to generate token:", error);
          });
        break;

      case "Prompt":
        setIsPromptMode(true);
        break;

      case "Admin":
        window.location.href = config.ADMIN_PAGE;
        break;

      case "Data Completeness":
        window.location.href = config.DATA_COMPLETENESS;
        break;  

      case 'Audit Dashboard':
        window.location.href = config.AUDIT_DASHBOARD_PAGE;
        break;

      case "Browse":
        setIsPromptMode(false);
        break;

      // case 'Multiple Regulator':
      //   setIsUserProfileDropdownOpen(false);
      //   setShowRegulatorForm(true);
      //   break;

      default:
        break;
    }
  };

  const togglePromptMOde = () =>{
    setIsPromptMode(true)
  }
  const toggleBrowseMode = () => {
  setIsPromptMode(false)
  }


  const formatDate = (isoDate) => {
    const date = new Date(isoDate);
    return date.toLocaleDateString('en-GB');
  };

  return (
    <div
    className={`chat-container ${isPromptMode ? "dark-mode" : "light-mode"} `}
  >
    <div className="body-container">
    <div className="sidebar-container">
  <div className="complieaze-logo">
    <div className="logo">
      <span style={{ color: "#3F9BA1" }}>Compli</span>
      <span style={{ color: "#000" }}>eaze</span>
    </div>
    <h2 className="titlee">Regulatory compliance assistant</h2>
  </div>

  <div className={`sidebar ${isPromptMode ? "dark-mode" : "light-mode"}`}>
  </div>

  <div className="dataeaze-logo">
    product by{" "}
    <img
      src="/dataease-logo.png"
      className="footer-image-dataeaze"
      alt="User"
    />
  </div>
</div>
      <div className={`chat-content ${
          isPromptMode ? "dark-mode" : "light-mode"
        }  ${
          isPromptMode ? "chat-content-browse" : "chat-content"
        }`}
      >
        
            <div className="header-content">  
              <div className="user-profile-container">
            {userDetails ? (
              <>
                {/* <span className="user-name">
                  {userDetails.firstname}{" "}{userDetails.lastname}
                </span> */}
                <button
                  id="profile-btn"
                  className="user-profile-button"
                  type="button"
                  onClick={toggleUserProfileDropdown}
                >
                  <div className="user-profile-initials">
                    {userDetails.firstname[0].toUpperCase()}
                    {userDetails.lastname[0].toUpperCase()}
                  </div>
                  <div className="user-tooltip">
                          {userDetails.firstname} {userDetails.lastname}
                        </div>
                </button>
              </>
            ) : (
              <button
                id="profile-btn"
                className="user-profile-button"
                type="button"
                onClick={toggleUserProfileDropdown}
              >
                <div className="user-profile-initials">--</div>
              </button>
            )}
            
            {isUserProfileDropdownOpen && (
              <div className="user-profile-dropdown">
                <div onClick={() => handleUserOptionClick("Logout")}>
                <FiLogOut className="dropdown-icon" />
                  Logout
                </div>
                {isSuperAdmin && (
                  <div onClick={() => handleUserOptionClick("Admin")}>
                    <MdAdminPanelSettings className="dropdown-icon" />
                    Admin
                  </div>
                )}
                {(isSuperAdmin || isAuditAdmin) && (
                  <div onClick={() => handleUserOptionClick("Audit Dashboard")}>
                     <BsClipboardData className="dropdown-icon" />
                    Audit Dashboard
                  </div>
                )}
                <div onClick={() => handleUserOptionClick("Prompt")}>
                     <BsClipboardData className="dropdown-icon" />
                     Prompt
                  </div>
              </div>
            )}
          </div>

            </div>
            <div className="data-chat-details">
            <div className="doc-sync-container">
            {loading ? (
    <div className="centered-spinner">
      <div className="spinner" />
    </div>
  ) : error || !regulatorData.length ? (
    <div className="centered-message">No data found.</div>
  ) : (
    <div className="scrollable-table">
      <table className="doc-sync-table">
        <thead>
          <tr>
            <th>Regulator Name</th>
            <th>Last Updated</th>
            <th>Data Completeness</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {regulatorData.map((item, index) => (
            <tr key={index}>
              <td>{item.regulator.toUpperCase()}</td>
              <td>{formatDate(item.last_updated)}</td>
              <td>{item.completeness_percentage}%</td>
              <td>
                <button onClick={() => handleDetailsClick(item.regulator)} className="details-btn">
                  details
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
  )}
      {selectedRegulator && (
        <div>
          <RegulatorDetails
            regulatorName={selectedRegulator}
            onShowMissing={handleShowMissing}
            onShowInvalid={handleShowInvalid}
          />

          {showMissing && (
            <MissingDocsDetails regulatorName={selectedRegulator} />
          )}
          {showInvalid && (
            <InvalidDocsDetails regulatorName={selectedRegulator} />
          )}
        </div>
      )}
    </div>
              </div>
      </div>
    </div>
  </div>
    
    
  );
};

export default DocSyncStatus;