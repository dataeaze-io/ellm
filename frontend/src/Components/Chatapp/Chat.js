import React, { useState, useRef, useEffect } from 'react';
// import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
// import { faTrash } from '@fortawesome/free-solid-svg-icons';
import MobileMenu from './MobileMenu';
import ReactMarkdown from 'react-markdown';
import './Chat.css';

import { Graphviz } from 'graphviz-react';
import Viz from 'viz.js';
import { Module, render } from 'viz.js/full.render.js';
import * as popoto from 'popoto';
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
  const [suggestions, setSuggestions] = useState([]);
  const [suggestionsVisible, setSuggestionsVisible] = useState(false);
  const [allSuggestions, setAllSuggestions] = useState([
    '/search',
    '/new',
    '/compliance',
    '/references',
    '/relevance',
    '/changes',
    '/checklist',
    '/chat',
    '/help',
    'What is KYC?',
    'What is AML?',
    'What are the safeguards that banks should take for preventing misuse of lost/stolen cards?',
    'List the steps that banks with foreign branches should do to translate their financial statements',
    'What should banks do to obtain consent for sharing customer information?',
    'What should banks do to ensure that the consumer knows about the calculation of finance charges?',
    'What should banks do before reporting the default status of a credit card holder to CIBIL?',
    'What should banks do so that the identity of the person withdrawing cash from the ATM can be established?',
    'How should the request for closure of credit card be treated by the bank ?',
    '@Accounting Standards',
    '@Asset Liability Management',
    '@Financial statements',
    '@Credit card',
    '@global'

  ]);
  const handleButtonClick = (commandText) => {
    setInputText(commandText);
    setChatPlaceholder('');
  };

  const placeholderText = (
    <div>
      Hi, I am BankerEaze 🤖. These are some commands that you can use to control how I should respond to you.<br /><br />

      <strong>Switching the modes</strong><br />
      Following are the commands you can use to switch the modes:<br />
      <button onClick={() => handleButtonClick('/search')}>/search</button>: Enter into search mode<br />
      <button onClick={() => handleButtonClick('/chat')}>/chat</button>: Enter into chat mode<br />
      <button onClick={() => handleButtonClick('/compliance')}>/compliance</button>: Enter into compliance mode<br /><br />

      <strong>Helper commands</strong><br />
      Following are the commands you can use as helpers:<br />
      <button onClick={() => handleButtonClick('/checklist')}>/checklist</button>: Create a checklist out of your latest response<br />
      <button onClick={() => handleButtonClick('/new')}>/new</button>: Start a new chat with search mode enabled by default<br /><br />

      <strong>Topic commands</strong><br />
      While you are in search mode you can refine your search if you know the topic you want to search for. This will give you better responses.<br />
      Following are the topics which you can type to enter into a refined search mode:<br />
      <button onClick={() => handleButtonClick('@Accounting Standards')}>@Accounting Standards</button><br />
      <button onClick={() => handleButtonClick('@Credit card')}>@Credit card</button><br />
      <button onClick={() => handleButtonClick('@Asset Liability Management')}> @Asset Liability Management</button><br />
      <button onClick={() => handleButtonClick('@Financial statements')}>@Financial statements</button><br />
      <button onClick={() => handleButtonClick('@global')}>@global</button><br />
      {/* <button onClick={() => handleButtonClick('@Repo Transactions')}>@Repo Transactions</button><br /> */}
      {/* @Credit card<br />
      @Asset Liability Management<br />
      @Financial statements<br />
      @Repo Transactions */}
    </div>
  );
  const [chatPlaceholder, setChatPlaceholder] = useState(placeholderText);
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
    setSuggestionsVisible(newText.trim() !== '' && filteredSuggestions.length > 0);
    setChatPlaceholder(newText.trim() === '' ? placeholderText : '');
  };



  const handleSendMessage = async () => {
    if (inputText.trim() !== '') {
      const userMessage = { text: inputText, isUser: true };
  
      setMessages([...messages, userMessage]);
      // Handle your existing response structure
      const response = await fetch('/get_response', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ user_input: inputText }),
      });
      if (inputText.includes('/compliance')) {
    const ComplianceMessages = await response.json();
        const circular_list = ComplianceMessages['circular_list'];
        const date = ComplianceMessages['date_list'];
        const complianceMessage = ComplianceMessages['compliance_message'];
        const title = ComplianceMessages['title_list'];
        
  
        const circularTable = (
          <table className="compliance-table">
            <thead>
              <tr>
                <th>Circular</th>
                <th>Date</th>
                <th>Title</th>
              </tr>
            </thead>
            <tbody>
              {circular_list.map((circular, index) => (
                <tr key={index}>
                  <td>
                  <a href="#" onClick={(e) => handleCircularClick(e, circular)}>{circular}</a>
                  </td>
                  <td>{date[index]}</td>
                  <td>{title[index]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        );
  
        let botResponse = {
          text: (
            <div>
              <span>
              Welcome to compliance mode. These are some commands and guidelines you can use to control how I should assist you. <br />
              These are the 10 latest circulars from SEBI. Choose one from the list or you can search for a particular document with the following options:<br />
              <ul>
              <li>/search_number -- Search with the circular number.</li>
              <li>/search_title -- Search with the keyword from the title. </li>
              <li>/search_date -- Search with date of the circular. </li>
              </ul>

              After selecting a circular, you can perform any of the following actions: <br />
              <ul>
              <li>/relevance -- Who are the recipients of this circular? For whom is the circular relevant? </li>
              <li>/action -- What are the action items mentioned in the circular? What should be the action mitigation plan? </li>
              <li>/reference -- What all Circulars/Acts/Regulations are referred in this circular? </li>
              <li>/changes -- What are the new changes mentioned in this circular? </li>
              </ul>
              </span>
              <br />
              <span>Circulars:</span>
              {circularTable}
            </div>
          ),
          isTable: true,
        };
  
        setMessages((prevMessages) => [...prevMessages, botResponse]);
      } else if (inputText.includes('/search_date') || inputText.includes('/search_title') || inputText.includes('/search_number')) {
        const queryCirculars = await response.json();
        const circular_list = queryCirculars['circular_list'];
        const date = queryCirculars['date_list'];
        const title = queryCirculars['title_list'];
        
  
        const circularTable = (
          <table className="compliance-table">
            <thead>
              <tr>
                <th>Circular</th>
                <th>Date</th>
                <th>Title</th>
              </tr>
            </thead>
            <tbody>
              {circular_list.map((circular, index) => (
                <tr key={index}>
                  <td>
                  <a href="#" onClick={(e) => handleCircularClick(e, circular)}>{circular}</a>
                  </td>
                  <td>{date[index]}</td>
                  <td>{title[index]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        );
  
        let botResponse = {
          text: (
            <div>
              <span>Circulars:</span>
              {circularTable}
            </div>
          ),
          isTable: true,
        };
  
        setMessages((prevMessages) => [...prevMessages, botResponse]);
      } else if (inputText.includes('/references')) {
        // Code to render the graph
        const graphData_unparsed = await response.json();
        const graphData = JSON.parse(graphData_unparsed.asstresponse);
        
        function convertToDot(data) {
          let dot = `digraph G {
            node [shape=ellipse, color="#F0F8FF", fontname="Helvetica"];
            edge [color="#A9A9A9", fontname="Helvetica"];
            "${data.circular}" [shape=ellipse, style=filled, color=lightblue];\n`;

          for (let doc of data.referredDocuments) {
            dot += `    "${doc.document}" [tooltip="${doc.explanation}", style=filled] \n`;
            dot += `    "${data.circular}" -> "${doc.document}" [label="refers to", labeltooltip="${doc.specificPart}"]\n`;
          }
      
          dot += '}';
          return dot;
        }
      
        // Convert JSON to DOT format
        const dotString = convertToDot(graphData);
        console.log(dotString, "Dot String")
        let botResponse = {
          text: (
            <div style={{ border: "1px solid #ddd", borderRadius: "4px", overflow: "hidden", boxShadow: "0 2px 4px rgba(0,0,0,0.2)", width: '100vw', height: '100vh' }}>
              <Graphviz
                dot={dotString}
                options={{ height: '100%', width: '100%', fit: true, zoom: true }}
                style={{ width: 'auto', height: '80vh', margin: 'auto' }}
              />
            </div>
          ),
          isGraph: true,
        };
  
        setMessages((prevMessages) => [...prevMessages, botResponse]);
      }  else {
  
        const assistantMessages = await response.json();
     
        // Extract data for the existing response
        const pdfName = assistantMessages['pdf_name'];
        const pdfLink = assistantMessages['pdf_link'];
        const assistantResponse = assistantMessages['asstresponse'];
        const pageNum = assistantMessages['page_num'];
        const distance = assistantMessages['distance'];
  
        // Construct assistant's response messages
        let botResponse = {
          text: (
            <span>
              <div dangerouslySetInnerHTML={{ __html: assistantResponse }} />
              <br />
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
                      {pdfName.map((name, index) => (
                        <tr key={index}>
                          <td>{index + 1}</td>
                          <td>
                            <a
                              href={pdfLink[index]}
                              onClick={(e) => {
                                openPdfInMinimizedWindow(e, pdfLink[index]);
                              }}
                            >
                              {name}
                            </a>
                          </td>
                          <td>{pageNum[index]}</td>
                          <td>{distance[index]}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </span>
          ),
        };
  
        setMessages((prevMessages) => [...prevMessages, botResponse]);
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

  const handleCircularClick = (event, circularName) => {
    event.preventDefault();
  
    fetch('/update-session', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ circularName }),
    })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error! Status: ${response.status}`);
      }
      return response.json();
    })
    .then(data => {
      // Session variable updated, handle any client-side updates if necessary
      console.log(data);
    })
    .catch(error => {
      console.error('There was a problem with your fetch operation:', error);
    });
  };


  const handleInputKeyDown = (event) => {
    if (event.key === 'Enter') {
      console.log("getting called ")
      handleSendMessage();

    }
  };

  const handleNewChat = async () => {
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
    // const newChatCommand = { text: '/new', isUser: true };
    // console.log('New chat created!');
    // setMessages([...messages, newChatCommand]);
    setMessages([]);
    setActiveChatIndex(null);
    setChatPlaceholder(placeholderText);
    const response = await fetch('/get_response', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ user_input: '/new' })
    });
    const assistantMessages = await response.json();
    scrollToBottom();
  };

  const handleChatHistoryClick = (index) => {
    setActiveChatIndex(index);
    setMessages(chatHistory[index].messages);
    setChatPlaceholder('');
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
    //localStorage.removeItem('userToken');
    console.log("button clicked")
    window.location.href = '/logout';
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
      <div className="logo" >
        Banker Eaze
      </div>
      <h2 className="titlee">Regulatory compliance assistant</h2>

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
      <div className="bottom-left-section">
        <p className="bottom-left-text">Product From</p>
        <img src="dataease-logo.png" alt="Product Image" className="bottom-left-image" />
      </div>
      <div className="user-profile-container">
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
          <div className={`chat-placeholder ${chatPlaceholder ? 'visible' : ''}`}>
            {chatPlaceholder}
          </div>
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
          <div className={`suggestions-container ${suggestionsVisible ? 'visible' : ''}`}>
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
              <img src={process.env.PUBLIC_URL + '/paper-plane.png'} alt="User Profile" />
            </div>
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatUI;
