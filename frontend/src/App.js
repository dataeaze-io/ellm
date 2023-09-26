import React from 'react';
import { BrowserRouter as Router, Route, Switch } from 'react-router-dom';
// import Login from './Components/Login/Login';
import ChatUI from './Components/Chatapp/Chat';
// import SignInPage from './Components/Register/Register';

function App() {
  return (
    <div className="app">
      <Router>
        <Switch>
          {/* <Route path="/register" exact component={SignInPage} /> */}
          <Route path="/" exact component={ChatUI} />

          {/* <Route path="/login" component={Login} /> */}
        </Switch>
      </Router>
    </div>
  );
}

export default App;
