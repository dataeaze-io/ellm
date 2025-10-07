import React from 'react';
import { BrowserRouter as Router, Route, Switch } from 'react-router-dom';
import Login from './Components/Login/Login';
import ChatUI from './Components/Chatapp/Chat';
import Admin from './Components/Admin/Admin';
import LandingPage from './Components/Landing_Page/Landing_Page';
import ErrorPage from './Components/Error/Error';
import ErrorPageMarketplace from './Components/Error/marketplace_error';
import Audit from './Components/Audit/Audit';
import config from './config'
import DATA_COMPLETENESS from './Components/Data-Completeness/RegulatorList';
import Validation from './Components/Login/saas_deployment'; 

// import SignInPage from './Components/Register/Register';

function App() {
  return (
    <div className="app">
      <Router>
        <Switch>
          {/* <Route path="/register" exact component={SignInPage} /> */}
          <Route path={config.CHAT_PAGE}exact component={ChatUI} />
          {config.SAAS_DEPLOYMENT && (
          <Route path={config.ACCESS_DENIED_PAGE} exact component={ErrorPage} />
        )}
         {!config.SAAS_DEPLOYMENT && (
          <Route path={config.ACCESS_DENIED_PAGE} exact component={ErrorPageMarketplace} />
        )}
          <Route path={config.LANDING_PAGE}exact component={LandingPage} />
          <Route path={config.ADMIN_PAGE} exact component={Admin} />
          <Route path={config.AUDIT_DASHBOARD_PAGE} exact component={Audit}/>
          <Route path={config.DATA_COMPLETENESS} exact component={DATA_COMPLETENESS} />
          {config.SAAS_DEPLOYMENT && (
            <Route path={config.SAAS_VALIDATION} exact component={Validation} />
          )}
          <Route path={config.LOGIN_PAGE}component={Login} /> 
           

        </Switch>
      </Router>
    </div>
  );
}

export default App;
