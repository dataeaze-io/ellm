import React from "react";
import "./Footer.css"; // Import your CSS file for styling

function Footer() {
  return (
    <footer className="footer">
      <div className="left-content">
        ©2023 bankereze, All rights reserved. A data product by dataeaze systems
      </div>
      <div className="right-content">
        <span>Terms & Conditions</span> | <span>Privacy Policy</span>
      </div>
    </footer>
  );
}

export default Footer;
