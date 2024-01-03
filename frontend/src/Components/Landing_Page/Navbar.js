import React from "react";
import "./Navbar.css";
import logoImage from "../../assets/banereazeIcon.jpg";

function NavbarComponent() {
  const scrollToSection = (sectionId) => {
    const element = document.getElementById(sectionId);
    if (element) {
      element.scrollIntoView({ behavior: "smooth" });
    }
  };
  const handleDemoButtonClick = () => {
    
    window.location.href = '/login';
  };

  return (
    <nav className="navbar">
      <div
  style={{
    position: "absolute",
    left: "2%",
    fontSize: "50px",
    fontWeight: "bold",
  }}
>
  <span style={{ color: "#4FC2C9" }}>Compli</span>e<span style={{ color: "#000" }}>aze</span>
</div>
      <div className="nav-name">
        <div className="nav-link" onClick={() => scrollToSection("home")}>
          Home
        </div>
        <div className="nav-link" onClick={() => scrollToSection("feature")}>
          Features
        </div>
        <div className="nav-link" onClick={() => scrollToSection("pricing")}>
          Pricing
        </div>
        <div className="nav-link" onClick={() => scrollToSection("contact")}>
          Contact Us
        </div>
      </div>
      <button className="demo-button" onClick={() => handleDemoButtonClick()}>
        Get a Demo
      </button>
    </nav>
  );
}
function handleDemoButtonClick() {}

export default NavbarComponent;
