import React, { useState } from "react";
import "./Login.css";
localStorage.clear();
const Login = () => {
  const [action, setAction] = useState("Login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");

  const handleLogin = () => {
    // Validate fields
    let isValid = true;

    if (email.trim() === "") {
      setEmailError("Email is required");
      isValid = false;
    } else {
      setEmailError("");
    }

    if (password.trim() === "") {
      setPasswordError("Password is required");
      isValid = false;
    } else {
      setPasswordError("");
    }

    if (isValid) {
      // Perform login logic here
      fetch("/logindb", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          email: email,
          password: password,
        }),
      })
        .then((response) => response.json())
        .then((data) => {
          console.log(data);

          if (data.message === "Login successful") {
            if (action === "Login") {
              window.location.href = "/chat";
            } else {
              // Redirect to signup page
              window.location.href = "/signup"; // Change to your desired URL
            }
          } else {
            setEmailError("Invalid credentials");
            setPasswordError("Invalid credentials");
          }
        })
        .catch((err) => {
          setEmailError("Error logging in. Please try again.");
          setPasswordError("Error logging in. Please try again.");
        });
    }
  };
  const handleGoogleLogin = () => {
    window.location.href = "http://bankereaze.chat:5000/login"; // Redirect to your Flask Google OAuth route
  };

  return (
    <div className="container">
      <div className="header">
        <div className="text">{action}</div>
        <div className="underline"></div>
      </div>

      <div className="inputs">
        <div className="input">
          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => {
              setEmail(e.target.value);
              setEmailError("");
            }}
          />
          {emailError && <div className="error">{emailError}</div>}
        </div>

        <div className="input">
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => {
              setPassword(e.target.value);
              setPasswordError("");
            }}
          />
          {passwordError && <div className="error">{passwordError}</div>}
        </div>
      </div>

      {action === "Login" ? (
        <div className="forgot-password">
          Lost Password ?<span>Click here!</span>
        </div>
      ) : null}

      <div className="submit-container">
        <a
          href="/"
          className={action === "Login" ? "submit gray" : "submit"}
          onClick={(e) => {
            e.preventDefault();
            handleLogin();
          }}
        >
          {action}
        </a>
        <a
          href="/"
          className={action === "Login with google" ? "submit gray" : "submit"}
          onClick={(e) => {
            e.preventDefault();
            handleGoogleLogin();
          }}
        >
          {action === "Login with google"
            ? "Login with Google"
            : "log in with Google"}
        </a>
      </div>
    </div>
  );
};

export default Login;
