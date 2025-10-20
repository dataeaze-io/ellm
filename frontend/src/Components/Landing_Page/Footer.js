import React from "react";
import "./Footer.css"; 

function Footer() {
  return (
    <footer className="footer">
      <div className="left-content">
        ©2023 complieaze, All rights reserved. A data product by 
        <a href="https://www.dataeaze.io/" target="_blank" rel="noopener noreferrer">
        <img src="dataease-logo.png" alt="Product Image" className="bottom-left-image" />
        </a>
      </div>

      <div className="right-content">
        <span>Terms & Conditions</span> | <span>Privacy Policy</span>
      </div>
    </footer>
  );
}

export default Footer;
