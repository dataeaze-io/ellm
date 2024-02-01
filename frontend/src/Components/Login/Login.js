//import React, { useState } from "react";
//import "./Login.css";
//import { useHistory } from "react-router-dom";
//import axios from "axios";
//import Dataeaze from "../../assets/Group 87.svg";
//// import google from "../../assets/google-d33f9eb20af60f124ea3de0def9116700064e558db8a63275354162d46ae09cb@2x.png";
//// import azure from "../../assets/RE1Mu3b.png";
//import google from "../../assets/web_light_sq_ctn.svg";
//import azure from "../../assets/ms-symbollockup_signin_light.png";
//import image from "../../assets/hero-img.png";
//
//
//// export default SignInPage;
//const SignInPage = () => {
//  const history = useHistory();
//
//  const handleLogin = () => {
//    window.location.href = "/login"; // Use history.push for client-side navigation
//  };
//  const GooglehandleLogin = () => {
//    window.location.href = "/login"; // Use history.push for client-side navigation
//  };
//  const AzurehandleLogin = () => {
//    window.location.href = "http://localhost:5000/azure-login"; // Use history.push for client-side navigation
//  };
//
//  return (
//    <div className="login-container-signup">
//      <div className="left-container">
//        <div className="signup-img">
//          <img src={Dataeaze} />
//        </div>
//        <div className="title">DZ Data Assistant</div>
//        <div className="subtitle-signup">
//          DZ Data Assistant is the ultimate NLP to SQL application,
//          effortlessly translating natural language queries into precise SQL commands.
//          Enjoy an intuitive interface, smart suggestions, and broad
//          database compatibility for efficient data retrieval
//        </div>
//
//        <div className="google-login">
//          {/* Use a button tag for Google login */}
//          <div className="google-login">
//            <img src={google} alt="Google Icon" onClick={GooglehandleLogin} />
//          </div>
//        </div>
//
//        <div className="azure-login">
//          <div className="azure-login">
//            <img src={azure} alt="Azure Icon" onClick={AzurehandleLogin} />
//          </div>
//        </div>
//      </div>
//      <div className="right-container">
//        <div className="sign-up-login">
//          <img src={image} alt="Azure Icon" />
//        </div>
//      </div>
//    </div>
//  );
//};
//
//export default SignInPage;


// import React, { useState } from "react";
import "./Login.css";
import { useHistory } from "react-router-dom";
import axios from "axios";
import Dataeaze from "../../assets/Group 87.svg";
//import google from "../../assets/google-d33f9eb20af60f124ea3de0def9116700064e558db8a63275354162d46ae09cb@2x.png";
//import azure from "../../assets/RE1Mu3b.png";
import google from "../../assets/web_light_sq_ctn.svg";
import azure from "../../assets/ms-symbollockup_signin_light.png";
import image from "../../assets/hero-img.png";


// export default SignInPage;
const SignInPage = () => {
  const history = useHistory();

  const handleLogin = () => {
    window.location.href = "/login"; // Use history.push for client-side navigation
  };
  const GooglehandleLogin = () => {
    window.location.href = "/login"; // Use history.push for client-side navigation
  };
  const AzurehandleLogin = () => {
    window.location.href = "http://localhost:5000/azure-login"; // Use history.push for client-side navigation
  };

  return (
    <div className="login-container-signup">
      <div className="left-container">
        <div className="signup-img">
          <img src={Dataeaze} />
        </div>
        <div className="title">DZ Data Assistant</div>
        <div className="subtitle-signup">
          DZ Data Assistant is the ultimate NLP to SQL application,
          effortlessly translating natural language queries into precise SQL commands.
          Enjoy an intuitive interface, smart suggestions, and broad
          database compatibility for efficient data retrieval
        </div>

        <div className="login" >
          <div className="google-login">
            <img src={google} alt="Google Icon" onClick={GooglehandleLogin} />
          </div>

          <div className="azure-login">
            <img src={azure} alt="Azure Icon" onClick={AzurehandleLogin} />
          </div>
          </div>
      </div>
      <div className="right-container">
        <div className="sign-up-login">
          <img src={image} alt="Azure Icon" />
        </div>
      </div>
    </div>
  );
};

export default SignInPage;
