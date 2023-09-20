import React, { useState, useRef, useEffect } from 'react';
// import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
// import { faTrash } from '@fortawesome/free-solid-svg-icons';
import MobileMenu from './MobileMenu';
import ReactMarkdown from 'react-markdown';
import './Chat.css';

const ChatUI = () => {
  // const fs = require('fs');
  const [messages, setMessages] = useState([]);
  const [chatHistory, setChatHistory] = useState([]);
  const [inputText, setInputText] = useState('');
  const [activeChatIndex, setActiveChatIndex] = useState(null);
  const chatContainerRef = useRef(null);
  const [isLogoutVisible, setIsLogoutVisible] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [isMobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [suggestions, setSuggestions] = useState([
    'search',
    'new',
    'checklist',
    'clear',
    'help',
  ]);
  const [suggestionsVisible, setSuggestionsVisible] = useState(false);

  const toggleMobileMenu = () => {
    setMobileMenuOpen(!isMobileMenuOpen);
  };

  const handleInputChange = (event) => {
    const newText = event.target.value;
    setInputText(newText);

    // if (newText.startsWith('/')) {
    //   setSuggestionsVisible(true);
    // } else {
    //   setSuggestionsVisible(false);
    // }
  };

  const handleSendMessage = async () => {
    if (inputText.trim() !== '') {
      const userMessage = { text: inputText, isUser: true };

      setMessages([...messages, userMessage]);
      // const backendBaseUrl = 'http://bankereaze.chat:5000';

      // const apiEndpoint = '/get_response';
      // const response = await fetch(`${backendBaseUrl}${apiEndpoint}`, {
      //   method: 'POST',
      //   headers: {
      //     'Content-Type': 'application/json'
      //   },
      //   body: JSON.stringify({ user_input: inputText })
      // });
      const response = await fetch('/get_response', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
          // 'Content-Type': 'text/html'
        },
        body: JSON.stringify({ user_input: inputText })
      });

      // const apiEndpoint = 'http://bankereaze.chat:5000/get_response';
      // Set the session identifier in local storage

      // localStorage.setItem('sessionId', sessionId);
      // const sessionId = localStorage.getItem('sessionId');
      // const requestObject = {
      //   user_input: inputText,
      //   session_id: sessionId, 
      // };


      // const response = await fetch(`${apiEndpoint}`, {
      //   method: 'POST',
      //   headers: {
      //     'Content-Type': 'application/json',
      //   },
      //   body: JSON.stringify({ user_input: inputText }),
      //   // credentials: 'include',
      // });

      console.log("function get called :")
      const assistantMessages = await response.json();
      console.log('Assistant Messages:', assistantMessages);
      const pdfName = assistantMessages['pdf_name'];
      console.log('this is pdf_name:', pdfName);
      const pdfLink = assistantMessages['pdf_link'];
      console.log('this is pdf_link:', pdfLink);
      const assistantResponse = assistantMessages['asstresponse'];
      // Construct assistant's response messages

      const pdf_name = [

        <a
          href="/tmp/pdf_name"
          onClick={(e) => openPdfInMinimizedWindow(e, "/tmp/pdf_name")}
        >
          pdf
        </a>
        // `Mode: ${doc_name}`,
        // `histroy: ${page_no}`
      ];
      // const responseParts = [
      // `${assistantMessages['asstresponse']}`,
      // `${assistantMessages['pdf_name']}`,
      // pdf_name
      //   <a
      //   href="/tmp/pdf_name"
      //   onClick={(e) => openPdfInMinimizedWindow(e, "/tmp/pdf_name")}
      // >
      //   pdf
      // </a>
      // `Mode: ${doc_name}`,
      // `histroy: ${page_no}`
      // ];
      // const botResponseText = responseParts.join('\n');
      // let botResponse = {
      //   text: botResponseText,
      //   isUser: false,
      //   isTable: userMessage.isTable,
      // };

      // let botResponse = (
      //   <a href={`/tmp/${pdfName}`} onClick={(e) => openPdfInMinimizedWindow(e, `/tmp/${pdfName}`)}>Hello</a>
      // );
      // let botResponse = (
      //   <a href="/tmp/0.pdf" onClick={(e) => openPdfInMinimizedWindow(e, "/tmp/0.pdf")}>Hello</a>
      // );

      // let botResponse = {
      //   text: (
      //     <div>{assistantResponse}</div>
      //   )
      // };

      let botResponse = {
        text: (
          <span>
            <div>{assistantResponse}</div>
            {pdfLink ? (
              <div>
                <a
                  // href={`./bankereaze/${pdfName}`}
                  href={`${pdfLink}`}

                  onClick={(e) => {
                    // const fileList = fs.readdirSync('./bankereaze');

                    // console.log(fileList)
                    // openPdfInMinimizedWindow(e, `./bankereaze/${pdfName}`)
                    openPdfInMinimizedWindow(e, `${pdfLink}`)
                  }
                  }
                // href={`./${pdfName}`}
                // onClick={(e) => openPdfInMinimizedWindow(e, `./${pdfName}`)}
                >
                  {pdfName}
                </a>
              </div>
            ) : null}
          </span>
        )
      };

      //     let botResponse = {};

      // if (pdfName !== null && pdfName !== undefined) {
      //   botResponse.text = (
      //     <span>
      //       {assistantResponse}{' '}
      //       <a
      //         href={`./${pdfName}`}
      //         onClick={(e) => openPdfInMinimizedWindow(e, `./${pdfName}`)}
      //       >
      //         {pdfName}
      //       </a>
      //     </span>
      //   );
      // } else {
      //   botResponse.text = <span>{assistantResponse}</span>;
      // }
      console.log('bot Messages:', botResponse);
      // console.log('bot Messages:', botResponse);

      // setMessages((prevMessages) => [...prevMessages, botResponse]);
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      // setMessages((prevMessages) => [...prevMessages, botResponse]);

      if (activeChatIndex !== null) {
        const updatedHistory = [...chatHistory];
        const updatedChat = updatedHistory[activeChatIndex];
        updatedChat.messages = [...updatedChat.messages, userMessage, botResponse];
        setChatHistory(updatedHistory);
      }

      setInputText('');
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
    if (event.key === 'Enter') {
      console.log("getting called ")
      handleSendMessage();

    }
  };

  const handleNewChat = () => {
    if (messages.length > 0) {
      if (activeChatIndex !== null) {
        const updatedHistory = [...chatHistory];
        updatedHistory[activeChatIndex].messages = messages;
        setChatHistory(updatedHistory);
      } else {
        const firstUserMessage = messages.find((message) => message.isUser);
        const chatName = firstUserMessage.text.split(' ').slice(0, 5).join(' ');
        const newChat = { name: chatName, messages: messages };
        setChatHistory([...chatHistory, newChat]);
      }
    }

    setMessages([]);
    setActiveChatIndex(null);
  };

  const handleChatHistoryClick = (index) => {
    setActiveChatIndex(index);
    setMessages(chatHistory[index].messages);
  };

  const handleDeleteChat = (index, event) => {
    event.stopPropagation();

    const updatedHistory = [...chatHistory];
    updatedHistory.splice(index, 1);
    setChatHistory(updatedHistory);

    if (activeChatIndex === index) {
      setMessages([]);
      setActiveChatIndex(null);
    }
  };

  const scrollToBottom = () => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('userToken');
    window.location.href = '/login';
  };

  const toggleLogout = () => {
    setIsLogoutVisible(!isLogoutVisible);
  };

  const toggleDarkMode = () => {
    setIsDarkMode(!isDarkMode);
  };

  const handleSuggestionClick = (suggestion) => {
    setInputText(`/${suggestion}`);
    setSuggestionsVisible(false);
  };

  return (
    <div className={`chat-container ${isDarkMode ? 'dark-mode' : 'light-mode'}`}>
      <button
        className={`hamburger-button ${isMobileMenuOpen ? 'open' : ''}`}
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
      <img src="dataease-logo.png" alt="Logo" className="logo" />
      <h2 className="titlee">RBI Regulatory compliance assistant</h2>

      <div className={`sidebar ${isDarkMode ? 'dark-mode' : 'light-mode'}`}>
        <div className="sidebar-header">
          <div className="recent-chat-label">Recent Chat</div>
          <div className="divider-container">
            <hr className="divider-below-recent-chat" />
          </div>

          <div className="chat-history">
            {chatHistory.map((entry, index) => (
              <button
                key={index}
                className={`chat-history-entry ${index === activeChatIndex ? 'active' : ''
                  }`}
                onClick={() => handleChatHistoryClick(index)}
              >
                {entry.name}
                {index === activeChatIndex && (
                  <button
                    className="delete-button"
                    onClick={(event) => handleDeleteChat(index, event)}
                  >
                    {/* <FontAwesomeIcon icon={faTrash} /> */}
                  </button>
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="user-profile-container">
        <label className="mode-switch">
          <input
            type="checkbox"
            checked={isDarkMode}
            onChange={toggleDarkMode}
          />
          <span className="slider">
            <span className="mode-label light-label">Light</span>
            <span className="mode-label dark-label">Dark</span>
          </span>
        </label>
        <button className="user-profile-button" type="button" onClick={toggleLogout}>
          <div className="user-profile-image">
            <img src={process.env.PUBLIC_URL + '/user-3-line.png'} alt="User Profile" />
          </div>
        </button>
        {isLogoutVisible && (
          <button className="logout-button" onClick={handleLogout}>
            Logout
          </button>
        )}
      </div>

      <div className={`chat-content ${isDarkMode ? 'dark-mode' : 'light-mode'}`}>
        <div className="header-buttons">
          <button className="clear-chat-button" onClick={() => setMessages([])}>
            Clear Chat
          </button>
          <button className="new-chat-button" onClick={handleNewChat}>
            New Chat
          </button>
        </div>
        <div className="header-text">
          <div className="ask-question-text">Ask a question</div>
        </div>
        <hr className="divider" />
        <div className="chat-messages" ref={chatContainerRef}>
          {messages.map((message, index) => (
            <div
              key={index}
              className={`message ${message.isUser ? 'user-message' : 'bot-message'}`}
            >
              <div className={`message-content ${message.isUser ? 'user-content' : 'bot-content'}`}>
                {message.isUser ? (
                  <div className="user-icon">
                    <img src="/user-3-black.png" alt="User" />
                  </div>
                ) : (
                  <div className="bot-icon">
                    <img src="bot-removebg-preview.png" alt="User" />
                  </div>
                )}
                <div className={`message-text ${message.isUser ? 'user-text' : 'bot-text'}`}>
                  {message.isUser ? (
                    message.text
                  ) : (
                    <>
                      <div className="bot-response">
                        {message.text}
                      </div>
                    </>
                  )}
                </div>
              </div>
              {message.isUser ? null : <hr className={`message-divider ${message.isUser ? 'user-divider' : 'bot-divider'}`} />}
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
          {suggestionsVisible && (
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
          )}
          <button onClick={handleSendMessage} className="send-button">
            <div className="send-button-image">
              <img src={process.env.PUBLIC_URL + '/paper-plane.png'} alt="User Profile" />
            </div>
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatUI;
