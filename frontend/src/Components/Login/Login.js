import React, { useState, useEffect } from 'react';
import './Login.css';
import { useHistory } from 'react-router-dom';
import { toast, ToastContainer } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';
import config from '../../config';

const SignInPage = () => {
  const history = useHistory(); 
  
  const handleLogin = (e) => {
    e.preventDefault();
  };
  
  const handleMicrosoftLogin = () => {
    window.location.href = config.MICROSOFT_LOGIN;
  };
 
  
  return (
    <div className="login-container">
      <div className="left-container">
        <div className="left-container-content">
          <div className="complieaze-logo-login">
            <span style={{ color: "#3F9BA1" }}>Compli</span>
            <span style={{ color: "#000" }}>eaze</span>
          </div>
          <div className="title">Regulatory compliance assistant</div>
          <div className="footer-container">
            <a href="/PrivacyPolicy.pdf" target="_blank" rel="noopener noreferrer" className="footer-link">Privacy Policy</a>
            <span className="footer-separator"> | </span>
            <span className="footer-text">Product by</span>
            <img src="/dataease-logo.png" alt="Product Logo" className="footer-image" />
          </div>
        </div>
      </div>
      <div className="right-container">
        <div className="sign-up">
          <h2>Login</h2>
          {/* <input className="email-input disabled-input" type="text" placeholder="Enter your email" disabled />
          <input className="password-input disabled-input" type="password" placeholder="Password" disabled /> */}
          <div className="button-container">
            <div className="google-login-container">
              <button className="google-login-button disabled-input" onClick={handleLogin}disabled>
              <img src="/google_icon.png" alt="Microsoft Icon" />
              Google
              </button>
            </div>
            <div className="google-login-container">
              <button className="google-login-button" onClick={handleMicrosoftLogin}>
                <img src="/microsoft.png" alt="Microsoft Icon" />
                Microsoft
              </button>
            </div>
          </div>
        </div>
      </div>
      <ToastContainer position="top-center" autoClose={5000} hideProgressBar={false} newestOnTop={true} closeOnClick pauseOnHover draggable />
    </div>
  );
};

export default SignInPage;
