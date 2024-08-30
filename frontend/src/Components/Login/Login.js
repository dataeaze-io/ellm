import React from 'react';
import './Login.css';
import { useHistory } from 'react-router-dom';


const SignInPage = () => {

  const history = useHistory(); // Initialize useHistory
  
  const handleLogin = () => {
    window.location.href = '/chat';
  };
  
  const handleMicrosoftLogin = () => {
    window.location.href = "/microsoft/login";
  };

  return (
    <div className="login-container">
      <div className="left-container">
        <div className='left-container-content'>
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
        {/* <div className="subtitle">Ask your query about Credit Card compliance, we will get the best relevant compliance guideline from RBI</div> */}
      </div>
      <div className="right-container">
        <div className='sign-up'>
        <h2>Login</h2>
        {/* <label className="input-label">Email ID</label> */}
        <input className="email-input" type="text" placeholder="Enter your email" />
        {/* <label className="input-label">Password</label> */}
        <input className="password-input" type="password" placeholder="Password" />
        {/* <div className="password-links">
          <a className="signup-link" href="/register">Sign Up</a>
          <a className="reset-password-link" href="#resetpassword">Reset Password</a>
        </div> */}
       
        <div className="button-container">
      <div className="submit-container">
        <a href="/chat" className="submit-buttonn" onClick={handleLogin}>
          Login
        </a>
      </div>
      <div className="google-login-container">
        <button className="google-login-button" onClick={handleMicrosoftLogin}>
          <img src="/microsoft.png" alt="Google Icon" />
          Microsoft
        </button>
      </div>
    </div>
    </div>
    
       
        
      </div>
    </div>
  );
};

export default SignInPage;