import React, { useState, useRef, useEffect } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faTrash } from '@fortawesome/free-solid-svg-icons';
import MobileMenu from './MobileMenu';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import './Chat.css';
import { Switch, Route, Routes, Link} from 'react-router-dom';
import 'font-awesome/css/font-awesome.min.css';
import { faEllipsisV } from '@fortawesome/free-solid-svg-icons';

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
  const [responseData, setResponseData] = useState(null);
  const [suggestionsVisible, setSuggestionsVisible] = useState(false);
  const [allSuggestions, setAllSuggestions] = useState([
    '/search',
    '/new',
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
  const [audioUrl, setAudioUrl] = useState('');
  const [assistantResponse, setAssistantResponse] = useState('');
  const handleButtonClick = (commandText) => {
    setInputText(commandText);
    setChatPlaceholder('');
  };
const [kebabMenuOpen, setKebabMenuOpen] = useState(false);
  const placeholderText = (
    <div>
      Hi, I am BankerEaze 🤖. These are some commands that you can use to control how I should respond to you.<br /><br />

      <strong>Switching the modes</strong><br />
      Following are the commands you can use to switch the modes:<br />
      <button onClick={() => handleButtonClick('/search')}> /search</button>: Enter into search mode<br />
      <button onClick={() => handleButtonClick('/chat')}>/chat</button>: Enter into chat mode<br /><br />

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
  const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const colors = ['orange', 'white', 'green'];
  const dotStyle = { marginRight: '5px' };
  const [dotSequence, setDotSequence] = useState(0);
  const [fetchAudioTrigger, setFetchAudioTrigger] = useState(false);
  useEffect(() => {
    let interval;
    if (isRecording) {
      interval = setInterval(() => {
        setDotSequence((dotSequence) => (dotSequence + 1) % 3);
      }, 500);
    } else {
      setDotSequence(0);
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  const handleRecordAndTranscribe = async () => {
    setIsRecording(true);
    try {
      const response = await axios.get('http://127.0.0.1:5000/asr');
      //setTranscript(response.data);
      setInputText(response.data);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setIsRecording(false);
    }
  };
const handleKebabMenuClick = (event) => {
    event.stopPropagation();
    setKebabMenuOpen(!kebabMenuOpen);
  };
useEffect(() => {
    const fetchAudio = async () => {
      try {
        const response = await axios.get('http://127.0.0.1:5000/tts', {
        params: { text: assistantResponse },
        responseType: 'blob',
      });
        console.log('TTS Response:', response);

        const blob = new Blob([response.data], { type: 'audio/mp3' });

        if (blob.size > 0) {
          setAudioUrl(URL.createObjectURL(blob));
          // Trigger audio playback immediately
          const audio = new Audio(URL.createObjectURL(blob));
          audio.play().catch((error) => console.error('Error playing audio:', error));
        } else {
          console.error('Empty audio received from the TTS service.');
        }
      } catch (error) {
        console.error('Error fetching audio', error);
      }
    };

  
    if (fetchAudioTrigger) {
      fetchAudio();
   
      setFetchAudioTrigger(false);
    }
  }, [assistantResponse, fetchAudioTrigger]);

  
  const handleOptionClick = (option, event) => {
    event.stopPropagation();
    console.log(`Option "${option}" clicked!`);
    setKebabMenuOpen(false);
  };
  const renderRecordingText = () => {
    let dots = [];
    for (let i = 0; i < dotSequence + 1; i++) {
      dots.push(
        <span key={i} style={{ ...dotStyle, color: colors[i] }}>
          •
        </span>
      );
    }
    return dots;
  };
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
    setSuggestionsVisible(newText.trim() !== '' && filteredSuggestions.length > 0);
    setChatPlaceholder(newText.trim() === '' ? placeholderText : '');
  };



  const handleSendMessage = async () => {
    if (inputText.trim() !== '') {
      const userMessage = { text: inputText, isUser: true };

      setMessages([...messages, userMessage]);
     
      const response = await fetch('http://localhost:5000/get_response', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
          // 'Content-Type': 'text/html'
        },
        body: JSON.stringify({ user_input: inputText })
      });

      

      console.log("function get called :")
      const assistantMessages = await response.json();
      console.log('Assistant Messages:', assistantMessages);
      const pdfName = assistantMessages['pdf_name'];
      console.log('this is pdf_name:', pdfName);
      const pdfLink = assistantMessages['pdf_link'];
      console.log('this is pdf_link:', pdfLink);
      const assistantResponse = assistantMessages['asstresponse'];
      const pageNum = assistantMessages['page_num'];
      console.log('this is page_number:', pageNum);
      const distance = assistantMessages['distance'];
      console.log('this is similarity score:', distance);
      

      const pdf_name = [

        <a
          href="/tmp/pdf_name"
          onClick={(e) => openPdfInMinimizedWindow(e, "/tmp/pdf_name")}
        >
          pdf
        </a>
        
      ];
     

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
<span
            onClick={() => {
              setFetchAudioTrigger(true); 
            }}
            style={{ cursor: 'pointer', color: 'blue' }}
          >
            🔊 Listen to Response
          </span>
          </span>
        )
      };

      
      console.log('bot Messages:', botResponse);
      
      setMessages((prevMessages) => [...prevMessages, botResponse]);
     

      if (activeChatIndex !== null) {
        const updatedHistory = [...chatHistory];
        const updatedChat = updatedHistory[activeChatIndex];
        if (updatedChat && updatedChat.messages) {
          updatedChat.messages = [...updatedChat.messages, userMessage, botResponse];
        setChatHistory(updatedHistory);
        if (assistantMessages.chatId && assistantMessages.chatName) {
        const saveChatResponse = await fetch('/save_chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            chatId: assistantMessages.chatId,
            chatName: assistantMessages.chatName,
            messages: updatedChat.messages
          })
        });
        console.log('Chat saved:', saveChatResponse);
      }
    }
  }

      setInputText('');
      scrollToBottom();
    }
  };
  const openPdfInMinimizedWindow = (e, pdfUrl) => {
    e.preventDefault();

    
    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;

    
    const windowWidthPercentage = 60;
    const windowHeightPercentage = 60;

    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;

    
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

  const handleNewChat = async () => {
    try {
      if (messages.length > 0) {
        let saveChatResponse = null;
        if (activeChatIndex !== null) {
          const updatedHistory = [...chatHistory];
          const updatedChat  = updatedHistory[activeChatIndex];
          
          if (updatedChat && updatedChat.id && updatedChat.name ) {
            updatedChat.messages = [...messages];
             saveChatResponse = await fetch('/save_chat', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify({
                chatId: updatedChat.id,
                chatName: updatedChat.name,
                messages: updatedChat.messages,
              }),
            
            });
             console.log('Chat messages:', updatedChat.messages);
            console.log('Chat updated:', saveChatResponse);
          }
          
          setChatHistory(updatedHistory);
          
        } else {
          const firstUserMessage = messages.find((message) => message.isUser);
          const chatName = firstUserMessage.text.split(' ').slice(0, 5).join(' ');
          const newChat = { name: chatName, messages: messages };
           saveChatResponse = await fetch('/save_chat', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({ chat: messages }),
          });
          setChatHistory([newChat, ...chatHistory]);
        }

        const savedChatData = await saveChatResponse.json();
        if (savedChatData && savedChatData.chatId) {
         
          await fetch(`/get_chatnames?chatId=${savedChatData.chatId}`, {
            method: 'GET',
            headers: {
              'Content-Type': 'application/json',
            },
          });
        }
  
       

        const getResponse = await fetch('http://localhost:3000/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ user_input: '/new' }),
        });
  
        const assistantMessages = await getResponse.json();
  
       
      }
      setResponseData(null);
        setMessages([]);
        setActiveChatIndex(null);
        setChatPlaceholder(placeholderText);
    } catch (error) {
      
      console.error('Error in handleNewChat:', error);
    }
    
  };
 
  useEffect(() => {
    const apiUrl = '/get_chatnames'; 
    fetch(apiUrl)
      .then((response) => response.json())
      .then((data) => {
        
        if (Array.isArray(data.chats)) {
          setChatHistory(data.chats);

          console.log(setChatHistory);
        } else {
          console.error('Invalid data format received from the API');
        }
      })
      .catch((error) => {
        console.error('Error fetching chat names:', error);
      });
  }, []);
  
 
  const handleChatHistoryClick = async (index) => {
    setActiveChatIndex(index);
    console.log("history method------")
    if (index >= 0 && index < chatHistory.length) {
      const selectedChat = chatHistory[index]; 
      const chatId = selectedChat.id;
    console.log('Selected Chat:', selectedChat); 
    const chatName = selectedChat.name; 
    console.log('Chat Name:', chatName);
      try {
        
        const response = await fetch('/get_chatnames_api', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({chatId, chatName }),
        });
  
        if (response.ok) {
         
          const secondApiResponse = await fetch('/get_messages', {
            method: 'GET',
          });
  
          if (secondApiResponse.ok) {
            const responseData = await secondApiResponse.json();
            console.log('Response Data from Second API:', responseData);

            setResponseData(responseData);
          } else {
            console.error('Error fetching response from the second API.');
          }
        } else {
          console.error('Error sending chat name to the first API.');
        }
      } catch (error) {
        console.error('Error handling chat history click:', error);
      }
    }
    setChatPlaceholder('');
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
      
      const deleteChatResponse = await fetch('/delete_chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          chatname: chatToDelete.name,
          chatid: chatToDelete.id,
        }),
      });
  
      console.log('Chat deleted:', deleteChatResponse);
      
    } 
    catch (error) {
      console.error('Error deleting chat:', error);   
    }
    
  };
  
  const handleUserOptionClick = (option) => {
    console.log(option);
    switch (option) {
      case 'Profile':
        console.log('Profile clicked');
        window.location.href = '/profile';
        break;
      case 'Logout':
        console.log('Logout clicked');
        fetch('/logout', {
          method: 'GET',
          credentials: 'include',
          
        })
        .then(response => {
          
          if (response.ok) {
            window.location.href = '/';
          } else {
            console.error('Logout failed:', response);
          }
        })
        .catch(error => {
          console.error('There was an error logging out', error);
        });
        break;
      case 'Sidebar Toggle':
        console.log('Sidebar Toggle clicked');
        window.location.href = '/linearChart';
        break;
      default:
        console.log('Default case');
        break;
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
          {chatHistory.map((chat, index) => (
            <div
            key={index}
            className={`chat-history-entry ${index === activeChatIndex ? 'active' : ''}`}
            onClick={() => handleChatHistoryClick(index)}>
              {chat.name}
              
              {index === activeChatIndex && (
            // <button className="delete-button" onClick={(event) => handleDeleteChat(index, event)}>
              //   <FontAwesomeIcon icon={faTrash} />
// </button>
            <div className="kebab-menu">
              <button className="kebab-button" onClick={(event) => handleKebabMenuClick(event)}>
                <FontAwesomeIcon icon={faEllipsisV} />
            </button>
{kebabMenuOpen && index === activeChatIndex && (
                <div className="kebab-menu-options">
                  <div onClick={(event) => handleOptionClick('Option 1', event)}>Delete</div>
                  <div onClick={(event) => handleOptionClick('Option 2', event)}>Filter</div>
                  <div onClick={(event) => handleOptionClick('Option 3', event)}>Edit</div>
                </div>
              )}
            </div>
          )}
            </div>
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
        <button className="user-profile-button" type="button"  onClick={toggleUserProfileDropdown}>
          <div className="user-profile-image">
            <img src={process.env.PUBLIC_URL + '/user-3-line.png'} alt="User Profile" />
          </div>
        </button>
        {/* {isLogoutVisible && (
          <button className="logout-button" onClick={handleLogout}>
            Logout
          </button>
        )} */}
        {isUserProfileDropdownOpen && (
        <div className="user-profile-dropdown">
          <div onClick={() => handleUserOptionClick('Profile')}>Profile</div>
          <div onClick={() => handleUserOptionClick('Logout')}>Logout</div>
          <div onClick={() => handleUserOptionClick('Sidebar Toggle')}>Dashboard</div>
        </div>
      )}
      </div>

      <div className={`chat-content ${isDarkMode ? 'dark-mode' : 'light-mode'}`}>
        <div className="header-buttons">
        <button className="clear-chat-button" onClick={() => { setResponseData([]); setMessages([]); }}>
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
          <div className="chat-history-response">
  {responseData && responseData.messages && responseData.messages.length > 0 ? (
    responseData.messages.map((messageGroup, groupIndex) => (
      <div key={groupIndex}>
        {messageGroup.chat.map((message, index) => (
          <div key={index} className={`message ${message.isUser ? 'user-message' : 'bot-message'}`}>
            <div className={`message-content ${message.isUser ? 'user-content' : 'bot-content'}`}>
              {message.isUser ? (
                <div className="user-icon">
                  <img src="/user-3-black.png" alt="User" />
                </div>
              ) : (
                <div className="bot-icon">
                  <img src="bot-removebg-preview.png" alt="Bot" />
                </div>
              )}
              <div className={`message-text ${message.isUser ? 'user-text' : 'bot-text'}`}>
                {message.isUser ? 
                  message.text
                  : 
                  message.text.type === 'span' ? (
                    <div 
                      dangerouslySetInnerHTML={{ __html: message.text.props.children[0].props.dangerouslySetInnerHTML.__html }}
                    />
                  ) : (
                    message.text
                  )
                }
              </div>
            </div>
            {message.isUser ? null : <hr className={`message-divider ${message.isUser ? 'user-divider' : 'bot-divider'}`} />}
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
        <button
        onClick={handleRecordAndTranscribe}
        className="microphone-button"
        disabled={isRecording}
      >
        {isRecording ? renderRecordingText() : <i className={`fa ${isListening ? 'fa-microphone-slash' : 'fa-microphone'}`}></i>}
      </button>
      {transcript && <div style={{ marginTop: '20px' }}>{transcript}</div>}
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