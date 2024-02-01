import React, { useState, useRef, useEffect } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faTrash } from "@fortawesome/free-solid-svg-icons";
import MobileMenu from "./MobileMenu";
import ReactMarkdown from "react-markdown";
import "./Chat.css";
import GraphComponent from "./GraphComponent";
import { Link, useHistory, useLocation } from "react-router-dom";

const ChatUI = () => {
  // const fs = require('fs');
  const [messages, setMessages] = useState([]);
  const [chatHistory, setChatHistory] = useState([]);
  const [inputText, setInputText] = useState("");
  const [activeChatIndex, setActiveChatIndex] = useState(null);
  const chatContainerRef = useRef(null);
  const [isLogoutVisible, setIsLogoutVisible] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [isMobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [responseData, setResponseData] = useState(null);
  const [suggestionsVisible, setSuggestionsVisible] = useState(false);
  const [allSuggestions, setAllSuggestions] = useState([

  ]);

  const [reports, setReports] = useState([]);


  useEffect(() => {
    const fetchReports = async () => {
      try {
        const response = await fetch("/report_list");
        const data = await response.json();
        setReports(data);
      } catch (error) {
        console.error("Error fetching reports:", error);
      }
    };

    fetchReports();
  }, []);

  const handleButtonClick = (commandText) => {
    setInputText(commandText);
    setChatPlaceholder("");
  };

  // const [selectedOption, setSelectedOption] = useState(getDefaultOption());
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const handleOptionClick = (option) => {
    // setSelectedOption(option);
    setIsDropdownOpen(false);
    switch (option) {
      case "Prompt":
        window.location.href = "/chat";
        break;
      case "Similar Document":
        window.location.href = "/report";
        break;
      case "Checklist":
        window.location.href = "/insight";
        break;
      case "All Documents":
        window.location.href = "/all";
        break;
      // case 'Document':
      //   window.location.href = '/folder';;
      //   break;
      default:
        break;
    }
  };

  const placeholderText = (

    <div>Click On Any Report Name From Left Window</div>
  );
  const [chatPlaceholder, setChatPlaceholder] = useState(placeholderText);
  const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] =
    useState(false);
  const toggleUserProfileDropdown = () => {
    setIsUserProfileDropdownOpen(!isUserProfileDropdownOpen);
  };
  const toggleMobileMenu = () => {
    setMobileMenuOpen(!isMobileMenuOpen);
  };

  const handleInputChange = (event) => {
    const newText = event.target.value;
    setInputText(newText);
    const filteredSuggestions = allSuggestions.filter((suggestion) =>
      suggestion.toLowerCase().startsWith(newText.toLowerCase())
    );

    setSuggestions(filteredSuggestions);
    setSuggestionsVisible(
      newText.trim() !== "" && filteredSuggestions.length > 0
    );
    setChatPlaceholder(newText.trim() === "" ? placeholderText : "");
  };

  const handleSendMessage = async (inputTextParam) => {
    if (inputText.trim() !== "" || inputTextParam.trim() !== "") {
      const userMessage = {
        text: inputTextParam ? inputTextParam : inputText,
        isUser: true,
      };
      console.log("getting called ", userMessage);

      setMessages((messages) => [...messages, userMessage]);

      const response = await fetch("/get_response_report", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          // 'Content-Type': 'text/html'
        },
        body: JSON.stringify({
          user_input: inputTextParam ? inputTextParam : inputText,
        }),
      });

      console.log("function get called :");
      const assistantMessages = await response.json();
      console.log("Assistant Messages:", assistantMessages);
      const pdfName = assistantMessages["pdf_name"];
      console.log("this is pdf_name:", pdfName);
      const pdfLink = assistantMessages["pdf_link"];
      console.log("this is pdf_link:", pdfLink);
      const assistantResponse = assistantMessages["asstresponse"];
      const pageNum = assistantMessages["page_num"];
      console.log("this is page_number:", pageNum);
      const distance = assistantMessages["distance"];
      console.log("this is similarity score:", distance);
      const is_dataframe = assistantMessages["is_dataframe"];
      console.log("this is dataframe of not :", is_dataframe);

      const pdf_name = [
        <a
          href="/tmp/pdf_name"
          onClick={(e) => openPdfInMinimizedWindow(e, "/tmp/pdf_name")}
        >
          pdf
        </a>,
      ];

      let botResponse = {
        text: (
          <span>
            <br />
            {is_dataframe === true ? (
              <div>
                {assistantResponse.map((response, index) => (
                  <div key={index}>
                    <br />
                    <h3>{response.description}</h3>
                    <GraphComponent data={response.data} />
                  </div>
                ))}
              </div>
            ) : null}



            {pdfLink ? (
              <div>
                <table className="pdf-table">
                  <thead>
                    <tr>
                      <th>Sr. Number</th>
                      <th>PDF Name</th>
                      <th>Page Number</th>
                      <th>Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>1</td>
                      <td>
                        <a
                          href={pdfLink[0]}
                          onClick={(e) => {
                            openPdfInMinimizedWindow(e, pdfLink[0]);
                          }}
                        >
                          {pdfName[0]}
                        </a>
                      </td>
                      <td>{pageNum[0]}</td>
                      <td>{distance[0]}</td>
                    </tr>
                    <tr>
                      <td>2</td>
                      <td>
                        <a
                          href={pdfLink[1]}
                          onClick={(e) => {
                            openPdfInMinimizedWindow(e, pdfLink[1]);
                          }}
                        >
                          {pdfName[1]}
                        </a>
                      </td>
                      <td>{pageNum[1]}</td>
                      <td>{distance[1]}</td>
                    </tr>
                    <tr>
                      <td>3</td>
                      <td>
                        <a
                          href={pdfLink[2]}
                          onClick={(e) => {
                            openPdfInMinimizedWindow(e, pdfLink[2]);
                          }}
                        >
                          {pdfName[2]}
                        </a>
                      </td>
                      <td>{pageNum[2]}</td>
                      <td>{distance[2]}</td>
                    </tr>
                    <tr>
                      <td>4</td>
                      <td>
                        <a
                          href={pdfLink[3]}
                          onClick={(e) => {
                            openPdfInMinimizedWindow(e, pdfLink[3]);
                          }}
                        >
                          {pdfName[3]}
                        </a>
                      </td>
                      <td>{pageNum[3]}</td>
                      <td>{distance[3]}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            ) : null}
          </span>
        ),
      };

      console.log("bot Messages:", botResponse);

      setMessages((prevMessages) => [...prevMessages, botResponse]);

      if (activeChatIndex !== null) {
        const updatedHistory = [...chatHistory];
        const updatedChat = updatedHistory[activeChatIndex];
        if (updatedChat && updatedChat.messages) {
          updatedChat.messages = [
            ...updatedChat.messages,
            userMessage,
            botResponse,
          ];
          setChatHistory(updatedHistory);
          if (assistantMessages.chatId && assistantMessages.chatName) {
            const saveChatResponse = await fetch("/save_chat", {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify({
                chatId: assistantMessages.chatId,
                chatName: assistantMessages.chatName,
                messages: updatedChat.messages,
              }),
            });
            console.log("Chat saved:", saveChatResponse);
          }
        }
      }

      setInputText("");
      scrollToBottom();
    }
  };
  const openPdfInMinimizedWindow = (e, pdfUrl) => {
    e.preventDefault();

    // Calculate available screen width and height
    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;

    // Set the PDF window dimensions as a percentage of screen width and height
    const windowWidthPercentage = 60; // Adjust as needed
    const windowHeightPercentage = 60; // Adjust as needed

    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;

    // Calculate the top and left positions to center the window
    const topPosition = screenHeight / 2 - windowHeight / 2;
    const leftPosition = screenWidth / 2 - windowWidth / 2;

    const newWindow = window.open(
      pdfUrl,
      "_blank",
      `width=${windowWidth}, height=${windowHeight}, top=${topPosition}, left=${leftPosition}`
    );

    if (newWindow) {
      newWindow.focus();
    }
  };

  const handleInputKeyDown = (event) => {
    if (event.key === "Enter") {
      handleSendMessage();
    }
  };

  const handleNewChat = async () => {
    window.location.href = "/chat";

  };

  useEffect(() => {
    const apiUrl = "/get_chatnames";
    fetch(apiUrl)
      .then((response) => response.json())
      .then((data) => {
        if (Array.isArray(data.chats)) {
          setChatHistory(data.chats);

          console.log(setChatHistory);
        } else {
          console.error("Invalid data format received from the API");
        }
      })
      .catch((error) => {
        console.error("Error fetching chat names:", error);
      });
  }, []);

  const handleChatHistoryClick = async (index) => {
    setActiveChatIndex(index);
    console.log("history method------");
    if (index >= 0 && index < chatHistory.length) {
      const selectedChat = chatHistory[index];
      const chatId = selectedChat.id;
      console.log("Selected Chat:", selectedChat);
      const chatName = selectedChat.name;
      console.log("Chat Name:", chatName);
      try {
        const response = await fetch("/get_chatnames_api", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ chatId, chatName }),
        });

        if (response.ok) {
          const secondApiResponse = await fetch("/get_messages", {
            method: "GET",
          });

          if (secondApiResponse.ok) {
            const responseData = await secondApiResponse.json();
            console.log("Response Data from Second API:", responseData);

            setResponseData(responseData);
          } else {
            console.error("Error fetching response from the second API.");
          }
        } else {
          console.error("Error sending chat name to the first API.");
        }
      } catch (error) {
        console.error("Error handling chat history click:", error);
      }
    }
    setChatPlaceholder("");
  };

  const handleDeleteChat = async (index, event) => {
    event.stopPropagation();

    const updatedHistory = [...chatHistory];
    const chatToDelete = updatedHistory[index];

    updatedHistory.splice(index, 1);
    setChatHistory(updatedHistory);

    if (activeChatIndex === index) {
      setMessages([]);
      setActiveChatIndex(null);
      setResponseData([]);
      setChatPlaceholder(placeholderText);
    }

    try {
      const deleteChatResponse = await fetch("/delete_chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          chatname: chatToDelete.name,
          chatid: chatToDelete.id,
        }),
      });

      console.log("Chat deleted:", deleteChatResponse);
    } catch (error) {
      console.error("Error deleting chat:", error);
    }
  };

  const handleUserOptionClick = (option) => {
    console.log(option); // This will help you understand what is being clicked
    switch (option) {
      case "Profile":
        console.log("Profile clicked");
        window.location.href = "/profile";
        break;
      case "Logout":
        console.log("Logout clicked"); // Check if this logs when Logout is clicked
        fetch("/logout", {
          method: "GET", // or 'GET', depending on your backend setup
          credentials: "include", // if you need to include cookies for auth
          // headers: { ... } // if you need to set any headers
        })
          .then((response) => {
            // Redirect to login after successful logout
            if (response.ok) {
              window.location.href = "/";
            } else {
              console.error("Logout failed:", response);
            }
          })
          .catch((error) => {
            console.error("There was an error logging out", error);
          });
        break;
      case "Sidebar Toggle":
        console.log("Sidebar Toggle clicked");
        // Add your logic for sidebar toggle here
        break;
      default:
        console.log("Default case");
        break;
    }
  };

  const scrollToBottom = () => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop =
        chatContainerRef.current.scrollHeight;
    }
  };

  const handleLogout = () => {
    //localStorage.removeItem('userToken');
    console.log("button clicked");
    window.location.href = "/logout";
  };

  const toggleLogout = () => {
    setIsLogoutVisible(!isLogoutVisible);
  };

  const toggleDarkMode = () => {
    setIsDarkMode(!isDarkMode);
  };

  const handleSuggestionClick = (suggestion) => {
    setInputText(suggestion);
    setSuggestionsVisible(false);
  };

  const toggleDropdown = () => {
    setIsDropdownOpen(!isDropdownOpen);
  };
  // useEffect(() => {
  //   localStorage.setItem("selectedOption", selectedOption);
  // }, [selectedOption]);

  // function getDefaultOption() {
  //   const currentPathname = location.pathname;
  //   switch (currentPathname) {
  //     case "/chat":
  //       return "Prompt";
  //     case "/document":
  //       return "Similar Document";
  //     case "/checklist":
  //       return "Checklist";
  //     case "/all_documents":
  //       return "All Documents";
  //     default:
  //       return "Prompt";
  //   }
  // }

  return (
    <div
      className={`chat-container ${isDarkMode ? "dark-mode" : "light-mode"}`}
    >
      <button
        className={`hamburger-button ${isMobileMenuOpen ? "open" : ""}`}
        onClick={toggleMobileMenu}
      >
        <div className="hamburger-icon"></div>
        <div className="hamburger-icon"></div>
        <div className="hamburger-icon"></div>
      </button>

      {/* {isMobileMenuOpen && <MobileMenu isOpen={isMobileMenuOpen} toggleMenu={toggleMobileMenu} />} */}
      {/* {isMobileMenuOpen && (
        <MobileMenu isOpen={isMobileMenuOpen} toggleMenu={() => setMobileMenuOpen(!isMobileMenuOpen)} chatHistory={chatHistory} />
      )} */}
      {isMobileMenuOpen && (
        <MobileMenu
          chatHistory={chatHistory}
          isOpen={isMobileMenuOpen}
          toggleMenu={toggleMobileMenu}
          handleChatHistoryClick={handleChatHistoryClick}
          activeChatIndex={activeChatIndex}
          handleDeleteChat={handleDeleteChat}
        />
      )}
      {/* <div className="logo">DZ Data Assistant</div>
      <h2 className="titlee">AI Analytics</h2> */}
      <div className="logo">
        <span style={{ color: "#4FC2C9" }}>DZ</span>
        <span style={{ color: "#000" }}>Data Assistant</span>
      </div>
      <h2 className="titlee">AI Analytics</h2>

      <div className={`sidebar ${isDarkMode ? "dark-mode" : "light-mode"}`}>
        <div className="sidebar-header">
          <div className="recent-chat-labell">Existing Reports</div>
          <div className="divider-container">
            <hr className="divider-below-recent-chat" />
          </div>
        </div>
        {/* <div>
          <ReportList />
        </div> */}

        {/* <div>
          {Object.keys(reports).map((reportKey) => (
            <div
              key={reportKey}
              onClick={() => {
                setInputText(reports[reportKey].title);
                handleSendMessage(reports[reportKey].title);
              }}
            >
              <span>{reports[reportKey].title}</span>
              <br />
            </div>
          ))}
        </div> */}

        <div>
          <ul>
            {Object.keys(reports).map((reportKey) => (
              <li
                key={reportKey}
                onClick={() => {
                  setInputText(reportKey);
                  // handleSendMessage(reports[reportKey]);
                  handleSendMessage(reportKey);
                }}
              >
                <h6>{reportKey}</h6>
                {/* <p>{reports[reportKey]}</p> */}
              </li>
            ))}
          </ul>
        </div>

        {/* <div>
          <h1>Report List</h1>
          <ul>
            {reports.map((report, index) => (
              <li key={index}>
                <strong>{report.reportName}:</strong> {report.reportText}
              </li>
            ))}
          </ul>
        </div> */}

        {/* <div className="search-bar">
          <input
            type="text"
            value={searchInput}
            onChange={handleSearchInput}
            placeholder="Search folders"
            className="search-input"
          />
        </div> */}

        {/* {filteredFolderList.map((folder, index) => (
          <div
            key={index}
            className="folder-item"
            onClick={() => handleFolderClick(folder)}
          >
            {folder}
          </div>
        ))} */}
      </div>

      {/* <div className="bottom-left-section">
        Product From{" "}
        <span>
          {" "}
          <img
            src="dataease-logo.png"
            alt="Product Image"
            className="bottom-left-image"
          />{" "}
        </span>
      </div> */}
      <div className="user-profile-container">
        <div className="dropdownn">
          {/* <button className="dropbtn" onClick={toggleDropdown}>
        
            Action
          </button> */}
          {isDropdownOpen && (
            <div className="dropdown-content">
              <div onClick={() => handleOptionClick("Prompt")}>Chat</div>
              <div onClick={() => handleOptionClick("Similar Document")}>
                Report
              </div>
              <div onClick={() => handleOptionClick("Checklist")}>Insight</div>
              {/* <div onClick={() => handleOptionClick("All Documents")}>
                All Documents
              </div> */}
              {/* <div onClick={() => handleOptionClick('Document')}>Document</div> */}
            </div>
          )}
        </div>
        {/* <label className="mode-switch">
          <input
            type="checkbox"
            checked={isDarkMode}
            onChange={toggleDarkMode}
          />
          <span className="slider">
            <span className="mode-label light-label">Light</span>
            <span className="mode-label dark-label">Dark</span>
          </span>
        </label> */}
        <button
          className="user-profile-button"
          type="button"
          onClick={toggleUserProfileDropdown}
        >
          <div className="user-profile-image">
            <img
              src={process.env.PUBLIC_URL + "/user-3-line.png"}
              alt="User Profile"
            />
          </div>
        </button>
        {/* {isLogoutVisible && (
          <button className="logout-button" onClick={handleLogout}>
            Logout
          </button>
        )} */}

        {isUserProfileDropdownOpen && (
          <div className="user-profile-dropdown">
            <div onClick={() => handleUserOptionClick("Profile")}>Profile</div>
            <div onClick={() => handleUserOptionClick("Logout")}>Logout</div>
            <div onClick={() => handleUserOptionClick("Sidebar Toggle")}>
              Sidebar Toggle
            </div>
          </div>
        )}
      </div>

      <div
        className={`chat-content ${isDarkMode ? "dark-mode" : "light-mode"}`}
      >
        <div className="header-buttons">
          <button
            className="clear-chat-button"
            onClick={() => {
              setResponseData([]);
              setMessages([]);
            }}
          >
            Clear Chat
          </button>
          <button className="new-chat-button" onClick={handleNewChat}>
            DZ Assistant
          </button>
        </div>
        <div className="header-text">
          <div className="ask-question-text">DZ Data Assistant</div>
        </div>
        <hr className="divider" />
        <div className="chat-messages" ref={chatContainerRef}>
          <div
            className={`chat-placeholder ${chatPlaceholder ? "visible" : ""}`}
          >
            {chatPlaceholder}
          </div>
          <div className="chat-history-response">
            {responseData &&
            responseData.messages &&
            responseData.messages.length > 0 ? (
              responseData.messages.map((messageGroup, groupIndex) => (
                <div key={groupIndex}>
                  {messageGroup.chat.map((message, index) => (
                    <div
                      key={index}
                      className={`message ${
                        message.isUser ? "user-message" : "bot-message"
                      }`}
                    >
                      <div
                        className={`message-content ${
                          message.isUser ? "user-content" : "bot-content"
                        }`}
                      >
                        {message.isUser ? (
                          <div className="user-icon">
                            <img src="/user-3-black.png" alt="User" />
                          </div>
                        ) : (
                          <div className="bot-icon">
                            <img src="bot-removebg-preview.png" alt="Bot" />
                          </div>
                        )}
                        <div
                          className={`message-text ${
                            message.isUser ? "user-text" : "bot-text"
                          }`}
                        >
                          {message.isUser ? (
                            message.text
                          ) : message.text.type === "span" ? (
                            <div
                              dangerouslySetInnerHTML={{
                                __html:
                                  message.text.props.children[0].props
                                    .dangerouslySetInnerHTML.__html,
                              }}
                            />
                          ) : (
                            message.text
                          )}
                        </div>
                      </div>
                      {message.isUser ? null : (
                        <hr
                          className={`message-divider ${
                            message.isUser ? "user-divider" : "bot-divider"
                          }`}
                        />
                      )}
                    </div>
                  ))}
                </div>
              ))
            ) : (
              <div></div>
            )}
          </div>
          {messages.map((message, index) => (
            <div
              key={index}
              className={`message ${
                message.isUser ? "user-message" : "bot-message"
              }`}
            >
              <div
                className={`message-content ${
                  message.isUser ? "user-content" : "bot-content"
                }`}
              >
                {message.isUser ? (
                  <div className="user-icon">
                    <img src="/user-3-black.png" alt="User" />
                  </div>
                ) : (
                  // <div className="bot-icon">
                  //   <img src="bot-removebg-preview.png" alt="User" />
                  // </div>
                  <a></a>
                )}
                <div
                  className={`message-text ${
                    message.isUser ? "user-text" : "bot-text"
                  }`}
                >
                  {message.isUser ? (
                    message.text
                  ) : (
                    <>
                      <div className="bot-response">{message.text}</div>
                    </>
                  )}
                </div>
              </div>
              {message.isUser ? null : (
                <hr
                  className={`message-divider ${
                    message.isUser ? "user-divider" : "bot-divider"
                  }`}
                />
              )}
            </div>
          ))}
          <div ref={scrollToBottom}></div>
        </div>
        <div className="input-box-container">
          <input
            type="text"
            value={inputText}
            onChange={handleInputChange}
            onKeyDown={handleInputKeyDown}
            placeholder="Enter your query"
            className="input-box"
          />
          <div
            className={`suggestions-container ${
              suggestionsVisible ? "visible" : ""
            }`}
          >
            {suggestionsVisible && (
              <ul className="suggestions-list">
                {suggestions.map((suggestion, index) => (
                  <li
                    key={index}
                    className="suggestion-item"
                    onClick={() => handleSuggestionClick(suggestion)}
                  >
                    {suggestion}
                  </li>
                ))}
              </ul>
            )}
          </div>
          {/* {suggestionsVisible && (
            <div className="suggestions">
              {suggestions.map((suggestion, index) => (
                <div
                  key={index}
                  className="suggestion"
                  onClick={() => handleSuggestionClick(suggestion)}
                >
                  {suggestion}
                </div>
              ))}
            </div>
          )} */}
          <button onClick={handleSendMessage} className="send-button">
            <div className="send-button-image">
              <img
                src={process.env.PUBLIC_URL + "/paper-plane.png"}
                alt="User Profile"
              />
            </div>
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatUI;
