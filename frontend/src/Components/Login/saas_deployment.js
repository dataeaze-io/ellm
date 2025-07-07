import React from 'react'
import './saas_deployment.css';

function App() {
  return (
    <div className="saas-container">
      <div className="saas-content">
        <h1 className="saas-title">
          WELCOME TO COMPLIEAZE
        </h1>
        <p className="saas-message">
          We are validating & activating your SAAS Subscription, you'll shortly receive a invitation mail from us, once your subscription is activated!
        </p>
        <p className="saas-trial-note">
          Note: Trial plans are limited to one per user. If you've previously used a trial, please select from our paid subscription plans.
        </p>
        <p className="saas-note">
          Kindly check your spam emails as well!
        </p>
      </div>
    </div>
  )
}

export default App