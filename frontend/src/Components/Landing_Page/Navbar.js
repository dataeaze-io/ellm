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
      <img
        src={logoImage}
        alt="Logo"
        style={{
          width: "auto",
          height: "auto",
          position: "absolute",
          left: "2%",
        }}
      />
      <div className="nav-name">
        <div className="nav-link" onClick={() => scrollToSection("home")}>
          Home
        </div>
        <div className="nav-link" onClick={() => scrollToSection("feature")}>
          Feature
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
