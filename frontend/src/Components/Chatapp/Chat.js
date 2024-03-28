import React, { useState, useRef, useEffect, Component } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faTrash } from '@fortawesome/free-solid-svg-icons';
import MobileMenu from './MobileMenu';
import './Chat.css';
import { DataSet } from 'vis-data/peer/umd/vis-data.min.js';
import { Network } from 'vis-network';
import { readString } from 'react-papaparse';
import { faVolumeUp } from '@fortawesome/free-solid-svg-icons';
import { faMicrophone } from '@fortawesome/free-solid-svg-icons';
import { faCircleNotch } from '@fortawesome/free-solid-svg-icons';
import { useParams } from 'react-router-dom';
// import 'vis-network/styles/vis-network.css';
// import csvFile from '/home/ubuntu/bankereaze/frontend/src/circular_file_final.csv'
import csvFile from '../../circular_filenames_rbi_sebi_v6.csv'
import { DataGrid, GridToolbarExport } from "@mui/x-data-grid";
import Modal from './Modal';
// import { DzGraphUiComponent, DzActionUiComponent, DzReferencesUiComponent } from './component';
const ChatUI = () => {
  // const fs = require('fs');
  console.log(window.location.href, "LINK")
  const urlParams = new URLSearchParams(window.location.href);
  console.log("Parsed URL Parameters:", Object.fromEntries(urlParams));
  const obj = Object.fromEntries(urlParams);
  var cir_number = obj['https://complieaze.ai/chat?circular_number']
  var circularNumber = `/circular ${cir_number}`

  if (typeof cir_number === 'undefined'){
    var circularNumber = '';} 

  const [messages, setMessages] = useState([]);
  const [chatHistory, setChatHistory] = useState([]);
  const [inputText, setInputText] = useState(`${circularNumber}`);
  const [isLoading, setLoading] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [activeChatIndex, setActiveChatIndex] = useState(null);
  const chatContainerRef = useRef(null);
  const [isLogoutVisible, setIsLogoutVisible] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [isMobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [responseData, setResponseData] = useState(null);
  const [suggestionsVisible, setSuggestionsVisible] = useState(false);
  const [allSuggestions] = useState([
    '/search',
    '/new',
    '/compliance',
    '/references',
    // '/relevance',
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
    '@global',
    '@sebi'

  ]);
  // console.log(window.location.href, "LINK")
  // if (window.location.href.includes('circular_number')){
  //   setInputText('/circular')
  // }

//console.log("window.location.search:", window.location.search);
//  const urlParams = new URLSearchParams(window.location.href);
//  console.log("Parsed URL Parameters:", Object.fromEntries(urlParams));
//console.log(urlParams);
//
//if (urlParams.has('circular_number')) {
//    const circularNumber = urlParams.get('circular_number');
//    console.log("circularNumber",circularNumber)
//    setInputText(`/circular ${circularNumber}`);
//}

  const suggestionIndexRef = useRef(-1);
  const [selectedSuggestionIndex, setSelectedSuggestionIndex] = useState(-1);
  const inputRef = useRef(null);
  const handleButtonClick = (commandText) => {
    setInputText(commandText);
    setChatPlaceholder('');
  };
  const [modalOpen, setModalOpen] = useState(false);
  const [modalData, setModalData] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const placeholderText = (
    <div>
      Hi, I am Complieaze 🤖. These are some commands that you can use to control how I should respond to you.<br /><br />

      <strong>Command to switch the mode</strong><br />
      <br />
      <div class="button-containerr">
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('/search')}>/search</button>
          <p>Response with reference documents</p>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('/chat')}>/chat</button>
          <p>Response only</p>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('/compliance')}>/compliance</button>
          <p> Response, reference document, citation & knowledge graph.</p>
        </div>
      </div>
      </div>
      <br />

      <strong>Helper commands</strong><br />
       <br />
       <div class="button-containerr">
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('/checklist')}>/checklist</button>
          <p>Create a checklist based on the response.</p>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('/new')}>/new</button>
          <p>Clear all the responses and enter search mode</p>
        </div>
      </div>
      </div>
      <br />

      <strong>Topic commands</strong><br />
      Use the below commands for a refined search mode (Better accuracy):<br />
       <div class="button-containeri">
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@Accounting Standards')}>@Accounting Standards</button>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@Asset Liability Management')}>@Asset Liability Management</button>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@Financial statements')}>@Financial statements</button>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@Credit card')}>@Credit card</button>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@global')}>@global</button>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@sebi')}>@sebi</button>
        </div>
      </div>
      <div class="button-card">
        <div class="button-card-content">
          <button onClick={() => handleButtonClick('@payments')}>@payments</button>
        </div>
      </div>
      {/* <div class="button-card">
              <div class="button-card-content">
                <button onClick={() => handleButtonClick('@Repo Transactions')}>@Repo Transactions</button>
              </div>
            </div> */}
      {/* @Credit card<br />
            @Asset Liability Management<br />
            @Financial statements<br />
            @Repo Transactions */}
    </div>
     </div>

  );
  const [chatPlaceholder, setChatPlaceholder] = useState(placeholderText);
  const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  // const [isRecording, setIsRecording] = useState(false);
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

  // const handleRecordAndTranscribe = async () => {
  //   setIsRecording(true);
  //   try {
  //     const response = await axios.get('http://127.0.0.1:5000/asr');
  //     //setTranscript(response.data);
  //     setInputText(response.data);
  //   } catch (error) {
  //     console.error('Error:', error);
  //   } finally {
  //     setIsRecording(false);
  //   }
  // };
// const handleKebabMenuClick = (event) => {
//     event.stopPropagation();
//     setKebabMenuOpen(!kebabMenuOpen);
//   };
// useEffect(() => {
//     const fetchAudio = async () => {
//       try {
//         const response = await axios.get('http://127.0.0.1:5000/tts', {
//         params: { text: assistantResponse },
//         responseType: 'blob',
//       });
//         console.log('TTS Response:', response);

//         const blob = new Blob([response.data], { type: 'audio/mp3' });

//         if (blob.size > 0) {
//           setAudioUrl(URL.createObjectURL(blob));
//           // Trigger audio playback immediately
//           const audio = new Audio(URL.createObjectURL(blob));
//           audio.play().catch((error) => console.error('Error playing audio:', error));
//         } else {
//           console.error('Empty audio received from the TTS service.');
//         }
//       } catch (error) {
//         console.error('Error fetching audio', error);
//       }
//     };

  
//     if (fetchAudioTrigger) {
//       fetchAudio();
   
//       setFetchAudioTrigger(false);
//     }
//   }, [assistantResponse, fetchAudioTrigger]);

  
//   const handleOptionClick = (option, event) => {
//     event.stopPropagation();
//     console.log(`Option "${option}" clicked!`);
//     setKebabMenuOpen(false);
//   };
//   const renderRecordingText = () => {
//     let dots = [];
//     for (let i = 0; i < dotSequence + 1; i++) {
//       dots.push(
//         <span key={i} style={{ ...dotStyle, color: colors[i] }}>
//           •
//         </span>
//       );
//     }
//     return dots;
//   };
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

  class DzUiComponent {

    constructor() {
      if (this.constructor === DzUiComponent) {
        throw new Error("Abstract classes can't be instantiated.");
      }
    }

    transform(response) {
      throw new Error("Not implemented");
    }

  }

  class DzChangesUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      const graphData_unparsed = response['content'];
      console.log(graphData_unparsed)
      let botResponse = "";
      if (graphData_unparsed.asstresponse === "Error: No context provided.") {
        botResponse = setBotResponse(graphData_unparsed);
      } else if (graphData_unparsed.asstresponse === "No changes mentioned") {
        botResponse = setBotResponse(graphData_unparsed);
      } else {
        try {
          const graphData = JSON.parse(graphData_unparsed);
          const graphComponent = <Graph title="Changes for circular" jsonData={graphData} />;
          botResponse = setBotResponse(graphComponent, true);
        } catch (error) {
          botResponse = setBotResponse("Error parsing graph data due to");
          console.log(error);
        }
      }
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      setLoading(false);
    }
  }

  class DzActionUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      const actionCirculars = response['content'];

      const action_required = actionCirculars["action"];
      const previous_deadline = actionCirculars["prevdeadline"];
      const new_deadline = actionCirculars["newdeadline"];
      const actionTable = (
        <table className="compliance-table">
          <thead>
            <tr>
              <th>Action Required</th>
              <th>Previous Deadline</th>
              <th>New Deadline </th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>{action_required}</td>
              <td>{previous_deadline}</td>
              <td>{new_deadline}</td>
            </tr>
          </tbody>
        </table>
      );

      let botResponse = {
        text: (
          <div>
            <span>Action Tables:</span>
            {actionTable}
          </div>
        ),
        isTable: true,
      };
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      setLoading(false);
    }
  }
  class DzTextUiComponent extends DzUiComponent {
    constructor() {
      super();
    }

    transform(res) {
      try {
        const content = res['content'];
        const asstResponse = content['asstresponse'];

        let botResponse = {
          text: (
            <span>
              <div dangerouslySetInnerHTML={{ __html: asstResponse }} />
            </span>
          ),
        };

        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming search UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }
  }
  class DzReferencesUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      try {
        const graphData_unparsed = response['content'];
        console.log(graphData_unparsed)
        let botResponse;
        if (graphData_unparsed.asstresponse === "Error: No context provided.") {
          botResponse = setBotResponse(graphData_unparsed);
        } else if (graphData_unparsed.asstresponse === "No relationships for this document") {
          botResponse = setBotResponse(graphData_unparsed);
        } else {
          const graphData = JSON.parse(graphData_unparsed);
          console.log("graphdata", graphData)
          const graphComponent = <Graph title="References for circular" jsonData={graphData} />;
          console.log("graphComponent", graphComponent)
          botResponse = setBotResponse(graphComponent, true);
          console.log("botresponse", botResponse)
        }
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
        return botResponse;
      } catch (error) {
        console.log("Error in component")
        console.log(error)
        return setBotResponse("Error parsing graph data.");
      }
    }
  }

  class DzSearchUiComponent extends DzUiComponent {
    constructor() {
      super();
    }

    transform(res) {
      try {
        const assistantMessages = res;
        console.log(assistantMessages)
        const content = assistantMessages['content'];
        console.log(content['asstresponse'])
        console.log(content['pdf_link'])

        // if (!content || !content['asstresponse'] || !content['pdf_link'] || !content['page_num'] || !content['distance']) {
        //   return setBotResponse("Error: Incomplete response data.");
        // }

        const asstResponse = content['asstresponse'];
        const pdfLinks = content['pdf_link'];
        const pageNumbers = content['page_num'];
        const distances = content['distance'];
        const pdfNames = content['pdf_name'] || []; // Using empty array as default if pdf_name is not provided

        let botResponse = {
          text: (
            <span>
              <div dangerouslySetInnerHTML={{ __html: asstResponse }} />
              <br />
              {pdfLinks && pdfLinks.length > 0 && (
                <div>
                  <table className="pdf-table">
                    <thead>
                      <tr>
                        <th>Sr. Number</th>
                        <th>PDF Name</th>
                        <th>Page Number</th>
                        <th>Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pdfLinks.map((pdfLink, index) => (
                        <tr key={index}>
                          <td>{index + 1}</td>
                          <td>
                            <a href={pdfLink} onClick={(e) => openPdfInMinimizedWindow(e, pdfLink)}>
                              {pdfNames[index] || `PDF ${index + 1}`}
                            </a>
                          </td>
                          <td>{pageNumbers[index]}</td>
                          <td>{distances[index]}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
               <FontAwesomeIcon
                  icon={isPlaying ? faCircleNotch : faVolumeUp}
                  spin={isPlaying}
                  onClick={() => {
                    const extractTextContent = (element) => {
                      if (typeof element === 'string') {
                        return element; 
                      } else if (Array.isArray(element)) {
                        return element.map(extractTextContent).join(' '); 
                      } else if (element.props && element.props.children) {
                        return extractTextContent(element.props.children); 
                      } else if (element.props && element.props.dangerouslySetInnerHTML) {
                        return element.props.dangerouslySetInnerHTML.__html; 
                      } else {
                        return ''; 
                      }
                    };

                    const textContent = extractTextContent(botResponse.text);
                    handleTextToSpeech(textContent);
                  }}
                  style={{ marginLeft: '5px', cursor: 'pointer', opacity: isPlaying ? 0.5 : 1 }}
                  disabled={isPlaying}
                />


            </span>
          ),
        };

        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming search UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }
  }


  class DzTableUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
    transform(response) {
      const responseData = response;
      const content = responseData['content'];
      const circular_list = content['circular_list'];
      const date = content['date_list'];
      const title = content['title_list'];
      const deadline = content['deadline_list'];
      const status = content['status_list'];
      const recipients = content['recipient_list'];
      const sender = content['sender_list'];

      const circularTableData = circular_list.map((circular, index) => ({
        id: index,
        Circular: circular,
        Date: date[index],
        Title: title[index],
        Deadline: deadline[index],
        Status: status[index],
        Recipients: recipients[index],
        Sender: sender[index]
      }));

      const circularTable = (
        <table className="compliance-table">
          <thead>
            <tr>
              <th>Circular</th>
              <th>Date</th>
              <th>Title</th>
              <th>Deadline</th>
              <th>Status</th>
              <th>Recipients</th>
              <th>Sender</th>
            </tr>
          </thead>
          <tbody>
            {circularTableData.map((row, index) => (
              <tr key={index}>
                <td>{row.Circular}</td>
                <td>{row.Date}</td>
                <td>{row.Title}</td>
                <td>{row.Deadline}</td>
                <td>{row.Status}</td>
                <td>{row.Recipients}</td>
                <td>{row.Sender}</td>
              </tr>
            ))}
          </tbody>
        </table>
      );
      const CustomToolbar = () => {
        return (
          <div style={{ padding: "10px" }}>
            <GridToolbarExport />
          </div>
        );
      };

      const CustomCell = (params) => (
        <div className="compliance-dropdown">
          <a href="#" onClick={(e) => {
            handleCircularClick2(params.value, params.row.Date);
            console.log('Circular:', params.value);
            console.log('Date:', params.row.Date);
            handleCircularClick(e, params.value, params.row.Date);
          }}>
            {params.value}
          </a>
          <div className="dropdown-content">
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handleCircularClick(e, params.value, params.row.Date);
                // const selectedOption = e.target.textContent;
                setInputText("/references");
                // var element = document.getElementById('autoclick');
                // console.log(element.className, "Class Name")
                // console.log(element.id, "ID")
                // simulateMouseClick(element);
                // document.getElementById("autoclick").click()
                // document.getElementById("autoclick").addEventListener("click", simulateClick);
              }}
            >
              What are the documents referred?
            </a>
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handleCircularClick(e, params.value, params.row.Date);
                // const selectedOption = e.target.textContent;
                setInputText("/changes");
              }}
            >
              What are the documents changed?
            </a>
            {/* <a
                        href="#"
                        onClick={(e) => {
                          e.preventDefault();
                          handleCircularClick(e, params.value);
                          // const selectedOption = e.target.textContent;
                          setInputText("/relevance");
                        }}
                      >
                        Who is it addressed to?
                      </a> */}
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handleCircularClick(e, params.value, params.row.Date);
                // const selectedOption = e.target.textContent;
                setInputText("/action");
              }}
            >
              What are the main action item(s)?
            </a>
          </div>
        </div>
      );
      let botResponse = {
        text: (
          <div>
            <span>
              Welcome to compliance mode. These are some commands you can use to control how I should assist you. <br />
              These are the 10 latest circulars from SEBI. Choose one from the list or you can search for a particular document with the following options:<br />
              After selecting a circular, you can perform any of the following actions: <br />
              <ul>
                <li>/action -- What are the action items mentioned in the circular? What should be the action mitigation plan? </li>
                <li>/reference -- What all Circulars/Acts/Regulations are referred in this circular? </li>
                <li>/changes -- What are the new changes mentioned in this circular? </li>
              </ul>
            </span>
            <br />
            <span className="headClass">Circulars:</span>
            <div style={{ height: 500, width: "100%" }}>
              <DataGrid
                rows={circularTableData}
                columns={[
                  {
                    field: "id",
                    headerName: "Sr.Number",
                    width: 80,
                    hide: true,
                    height: 100,
                  },
                  {
                    field: "Circular",
                    headerName: "Circular",
                    cellClassName: "circularStyle",
                    renderCell: CustomCell,
                    height: 100,
                    flex: 1,
                  },
                  {
                    field: "Date",
                    headerName: "Date",
                    width: 100,
                    type: "date",
                    height: 100,
                    valueGetter: (params) => {
                      const [day, month, year] = params.value.split("-");
                      return new Date(year, month - 1, day);
                    },
                  },
                  {
                    field: "Title",
                    headerName: "Title",
                    flex: 1,
                    height: 100,
                  },
                  {
                    field: "Deadline",
                    headerName: "Deadline",
                    flex: 1,
                    height: 100,
                  },
                  {
                    field: "Status",
                    headerName: "Status",
                    height: 100,
                    width: 80,
                  },
                  {
                    field: "Recipients",
                    headerName: "Recipients",
                    flex: 1,
                    height: 100
                  },
                  {
                    field: "Sender",
                    headerName: "Sender",
                    flex: 1,
                    height: 100,
                  },
                ]}
                pageSize={20}
                pagination={true}
                rowsPerPageOptions={[20, 50, 100]}
                onRowClick={(params) => { }}
                components={{
                  Toolbar: CustomToolbar,
                }}
              />
            </div>
          </div>
        ),
        isTable: true,
      };
      setMessages((prevMessages) => [...prevMessages, botResponse]);
      setLoading(false);
    }
  }
  class DzCircularUiComponent extends DzUiComponent {
    constructor() {
      super();
    }
  
    transform(response) {
      try {
        const content = response['content'];
        const circularMetadata = content['circular_metadata'];
        console.log("circularmetadata",circularMetadata)
        const referencesContent = content['references'];
        const changesContent = content['changes'];
        const actionContent = content['action'];
        console.log("referencesContent",referencesContent)
        const circularTable = (
          <div>
            <span className="headClass">Circular Metadata:</span>
            <div>
              <span>Name: {circularMetadata['name']}</span><br />
              <span>Date: {circularMetadata['date']}</span><br />
              <span>Subject: {circularMetadata['subject']}</span><br />
              <span>Summary: {circularMetadata['summary']}</span><br />
            </div>
          </div>
        );
  
        let botResponse = {
          text: (
            <div>
              {circularTable}
              <button onClick={() => this.handleReferencesClick(referencesContent)}>References</button>
              <button onClick={() => this.handleChangesClick(changesContent)}>Changes</button>
              <button onClick={() => this.handleActionClick(actionContent)}>Action</button>
            </div>
          ),
        };
  
        setMessages((prevMessages) => [...prevMessages, botResponse]);
        setLoading(false);
      } catch (error) {
        console.error("Error in transforming circular UI component:", error);
        return setBotResponse("Error: Failed to process response data.");
      }
    }
  
    handleReferencesClick(referencesContent) {
      // console.log("getting called")
      // console.log("References content:", referencesContent); 
      const referencesUiComponent = new DzReferencesUiComponent();
      referencesUiComponent.transform(referencesContent);
    }
  
    handleChangesClick(changesContent) {
      const changesUiComponent = new DzChangesUiComponent();
      changesUiComponent.transform(changesContent);
    }
  
    handleActionClick(actionContent) {
      const actionUiComponent = new DzActionUiComponent();
      actionUiComponent.transform(actionContent);
    }
  }
  
  // const handleSendMessage = async () => {
  //   if (inputText.trim() !== '') {
  //     const userMessage = { text: inputText, isUser: true };
  //     setMessages([...messages, userMessage]);
  //     setLoading(true);
  //     setInputText('');
  //     setSuggestionsVisible(false);

  //     const response = await fetch('/get_response', {
  //       method: 'POST',
  //       headers: {
  //         'Content-Type': 'application/json',
  //       },
  //       body: JSON.stringify({ user_input: inputText }),
  //     });
  //     console.log(response)
  //     console.log(inputText)
  //     const Response_body = await response.clone().json()
  //     const content = Response_body['content']
  //     const content_type = Response_body['content_type']

  //     console.log(content_type)
  //     Component = UIComponentFactory(content_type);
  //     console.log(Component)
  //     Component.transform(Response_body);
  //   }
  // };

  const handleSendMessage = async () => {
    try {
      if (inputText.trim() !== '') {
        const userMessage = { text: inputText, isUser: true };
        setMessages([...messages, userMessage]);
        setLoading(true);
        setInputText('');
        setSuggestionsVisible(false);
  
        const response = await fetch('/get_response', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ user_input: inputText }),
        });
        console.log(response)
            console.log(inputText)
        if (response.ok) {
          const Response_body = await response.json();
          const content = Response_body['content'];
          const content_type = Response_body['content_type'];
          console.log(content_type);
          Component = UIComponentFactory(content_type);
          console.log(Component);
          Component.transform(Response_body);
        } else if (response.status === 302) {
          // Handle redirection
          const redirectedUrl = response.headers.get('Location');
          console.log('Redirected URL:', redirectedUrl);
          // Fetch the redirected URL or handle it accordingly
        } else {
          console.error('Error:', response.statusText);
        }
      }
    } catch (error) {
      console.error('Error:', error);
    }
  };

   useEffect(() => {
      console.log("Before ")
      console.log(cir_number)
      if (cir_number !== 'undefined'){
       document.getElementById('autoclick').click();
      console.log("After ")
      console.log(cir_number)
     }
   },[]);
  
  function UIComponentFactory(content_type) {
    switch (content_type) {
      case "DzTableUiComponent":
        return new DzTableUiComponent();
        break;
      case "DzReferencesUiComponent":
        return new DzReferencesUiComponent();
        break;
      case "DzActionUiComponent":
        return new DzActionUiComponent();
        break;
      case "DzChangesUiComponent":
        return new DzChangesUiComponent();
        break;
      case "DzCircularUiComponent":
        return new DzCircularUiComponent();
        break;
      case "DzTextUiComponent":
        return new DzTextUiComponent();
        break;
      default:
        return new DzSearchUiComponent();
        break;
    }
  };


  // const handleSendMessage = async () => {
  //   if (inputText.trim() !== '') {
  //     const userMessage = { text: inputText, isUser: true };

  //     setMessages([...messages, userMessage]);
  //     setInputText('');
  //     const response = await fetch('/get_response', {
  //       method: 'POST',
  //       headers: {
  //         'Content-Type': 'application/json',
  //       },
  //       body: JSON.stringify({ user_input: inputText }),
  //     });

  //     if (inputText.includes('/compliance')) {
  //       const ComplianceMessages = await response.json();
  //       console.log(ComplianceMessages)
  //       const circular_list = ComplianceMessages['circular_list'];
  //       const date = ComplianceMessages['date_list'];
  //       const title = ComplianceMessages['title_list'];
  //       const deadline = ComplianceMessages['deadline_list'];
  //       const status = ComplianceMessages['status_list'];
  //       const recipients = ComplianceMessages['recipient_list'];
  //       const sender = ComplianceMessages['sender_list'];

  //       const circularTableData = circular_list.map((circular, index) => ({
  //         id: index,
  //         Circular: circular,
  //         Date: date[index],
  //         Title: title[index],
  //         Deadline: deadline[index],
  //         Status: status[index],
  //         Recipients: recipients[index],
  //         Sender: sender[index]
  //       }));

  //       const circularTable = (
  //         <table className="compliance-table">
  //           <thead>
  //             <tr>
  //               <th>Circular</th>
  //               <th>Date</th>
  //               <th>Title</th>
  //               <th>Deadline</th>
  //               <th>Status</th>
  //               <th>Recipients</th>
  //               <th>Sender</th>
  //             </tr>
  //           </thead>
  //           <tbody>
  //             {circularTableData.map((row, index) => (
  //               <tr key={index}>
  //                 <td>{row.Circular}</td>
  //                 <td>{row.Date}</td>
  //                 <td>{row.Title}</td>
  //                 <td>{row.Deadline}</td>
  //                 <td>{row.Status}</td>
  //                 <td>{row.Recipients}</td>
  //                 <td>{row.Sender}</td>
  //               </tr>
  //             ))}
  //           </tbody>
  //         </table>
  //       );

  //       const CustomToolbar = () => {
  //         return (
  //           <div style={{ padding: "10px" }}>
  //             <GridToolbarExport />
  //           </div>
  //         );
  //       };

  //       const CustomCell = (params) => (
  //         <div className="compliance-dropdown">
  //           <a href="#" onClick={(e) => {
  //             handleCircularClick2(params.value);
  //             handleCircularClick(e, params.value);
  //           }}>
  //             {params.value}
  //           </a>
  //           <div className="dropdown-content">
  //             <a
  //               href="#"
  //               onClick={(e) => {
  //                 e.preventDefault();
  //                 handleCircularClick(e, params.value);
  //                 // const selectedOption = e.target.textContent;
  //                 setInputText("/references");
  //               }}
  //             >
  //               What are the documents referred?
  //             </a>
  //             <a
  //               href="#"
  //               onClick={(e) => {
  //                 e.preventDefault();
  //                 handleCircularClick(e, params.value);
  //                 // const selectedOption = e.target.textContent;
  //                 setInputText("/changes");
  //               }}
  //             >
  //               What are the documents changed?
  //             </a>
  //             {/* <a
  //               href="#"
  //               onClick={(e) => {
  //                 e.preventDefault();
  //                 handleCircularClick(e, params.value);
  //                 // const selectedOption = e.target.textContent;
  //                 setInputText("/relevance");
  //               }}
  //             >
  //               Who is it addressed to?
  //             </a> */}
  //             <a
  //               href="#"
  //               onClick={(e) => {
  //                 e.preventDefault();
  //                 handleCircularClick(e, params.value);
  //                 // const selectedOption = e.target.textContent;
  //                 setInputText("/action");
  //               }}
  //             >
  //               What are the main action item(s)?
  //             </a>
  //           </div>
  //         </div>
  //       );

  //       let botResponse = {
  //         text: (
  //           <div>
  //             <span>
  //               Welcome to compliance mode. These are some commands you can use to control how I should assist you. <br />
  //               These are the 10 latest circulars from SEBI. Choose one from the list or you can search for a particular document with the following options:<br />
  //               After selecting a circular, you can perform any of the following actions: <br />
  //               <ul>
  //                 {/* <li>/relevance -- Who are the recipients of this circular? For whom is the circular relevant? </li> */}
  //                 <li>/action -- What are the action items mentioned in the circular? What should be the action mitigation plan? </li>
  //                 <li>/reference -- What all Circulars/Acts/Regulations are referred in this circular? </li>
  //                 <li>/changes -- What are the new changes mentioned in this circular? </li>
  //               </ul>
  //             </span>
  //             <br />
  //             <span className="headClass">Circulars:</span>
  //             <div style={{ height: 500, width: "100%" }}>
  //               <DataGrid
  //                 rows={circularTableData}
  //                 columns={[
  //                   {
  //                     field: "id",
  //                     headerName: "Sr.Number",
  //                     width: 80,
  //                     hide: true,
  //                     height: 100,
  //                   },
  //                   {
  //                     field: "Circular",
  //                     headerName: "Circular",
  //                     cellClassName: "circularStyle",
  //                     renderCell: CustomCell,
  //                     height: 100,
  //                     flex: 1,
  //                   },
  //                   {
  //                     field: "Date",
  //                     headerName: "Date",
  //                     width: 100,
  //                     type: "date",
  //                     height: 100,
  //                     // valueGetter: (params) => {
  //                     //   const date = new Date(params.value);
  //                     //   const day = String(date.getDate()).padStart(2, '0');
  //                     //   const month = String(date.getMonth() + 1).padStart(2, '0'); // Months are zero-based
  //                     //   const year = date.getFullYear();
  //                     //   return `${day}-${month}-${year}`;
  //                     // },
  //                     valueGetter: (params) => {
  //                       const [day, month, year] = params.value.split("-");
  //                       return new Date(year, month - 1, day); // Months are zero-based in JavaScript
  //                     },
  //                     // valueGetter: (params) => new Date(params.value),
  //                     // valueGetter: (params) => {
  //                     //   const date = new Date(params.value);
  //                     //   return date.toLocaleString("en-US", { month: "long" });
  //                     // },
  //                   },
  //                   {
  //                     field: "Title",
  //                     headerName: "Title",
  //                     flex: 1,
  //                     height: 100,
  //                   },
  //                   {
  //                     field: "Deadline",
  //                     headerName: "Deadline",
  //                     flex: 1,
  //                     height: 100,
  //                   },
  //                   {
  //                     field: "Status",
  //                     headerName: "Status",
  //                     height: 100,
  //                     width: 80,
  //                   },
  //                   {
  //                     field: "Recipients",
  //                     headerName: "Recipients",
  //                     flex: 1,
  //                     height: 100
  //                   },
  //                   {
  //                     field: "Sender",
  //                     headerName: "Sender",
  //                     flex: 1,
  //                     height: 100,
  //                   },
  //                 ]}
  //                 pageSize={20}
  //                 pagination={true}
  //                 rowsPerPageOptions={[20, 50, 100]}
  //                 onRowClick={(params) => { }}
  //                 components={{
  //                   Toolbar: CustomToolbar,
  //                 }}
  //               />
  //             </div>
  //           </div>
  //         ),
  //         isTable: true,
  //       };
  //       setMessages((prevMessages) => [...prevMessages, botResponse]);
  //     } else if (inputText.includes('/references')) {
  //       // Code to render the graph
  //       const graphData_unparsed = await response.json();
  //       console.log(graphData_unparsed.asstresponse)

  //       // Main logic to check the type of response and set the bot message accordingly.
  //       let botResponse;
  //       if (graphData_unparsed.asstresponse === "Error: No context provided.") {
  //         // It's an error message string.
  //         botResponse = setBotResponse(graphData_unparsed.asstresponse);
  //       } else if (graphData_unparsed.asstresponse === "No relationships for this document") {
  //         botResponse = setBotResponse(graphData_unparsed.asstresponse);
  //       } else {
  //         // It's a valid object with circulars and referredDocuments.
  //         const graphData = JSON.parse(graphData_unparsed.asstresponse);
  //         const graphComponent = <Graph jsonData={graphData} />;
  //         //         const dotString = convertToDot(graphData);
  //         //         console.log(dotString)
  //         //         const graphComponent = (
  //         //           <Graphviz
  //         //   dot={dotString}
  //         //   options={{ height: 'auto', width: '80vh', fit: true, zoom: true }}
  //         //   style={{
  //         //     height: '60vh', // Responsive height based on the viewport height
  //         //     maxHeight: '500px', // Maximum height to ensure the graph is not too large
  //         //     minHeight: '300px', // Minimum height to ensure the graph is not too small
  //         //   }}
  //         // />
  //         //         );
  //         botResponse = setBotResponse(graphComponent, true);
  //       }
  //       // Set the messages with the new bot response.
  //       setMessages((prevMessages) => [...prevMessages, botResponse]);
  //     } else if (inputText.includes("/action")) {
  //       const actionCirculars = await response.json();
  //       const action_required = actionCirculars["action"];
  //       const previous_deadline = actionCirculars["prevdeadline"];
  //       const new_deadline = actionCirculars["newdeadline"];
  //       const actionTable = (
  //         <table className="compliance-table">
  //           <thead>
  //             <tr>
  //               <th>Action Required</th>
  //               <th>Previous Deadline</th>
  //               <th>New Deadline </th>
  //             </tr>
  //           </thead>
  //           <tbody>
  //             <tr>
  //               <td>{action_required}</td>
  //               <td>{previous_deadline}</td>
  //               <td>{new_deadline}</td>
  //             </tr>
  //           </tbody>
  //         </table>
  //       );
  //       let botResponse = {
  //         text: (
  //           <div>
  //             <span>Action Tables:</span>
  //             {actionTable}
  //           </div>
  //         ),
  //         isTable: true,
  //       };
  //       setMessages((prevMessages) => [...prevMessages, botResponse]);
  //     } else if (inputText.includes('/changes')) {
  //       // Code to render the graph
  //       const graphData_unparsed = await response.json();
  //       // console.log(graphData_unparsed.asstresponse)
  //       // Main logic to check the type of response and set the bot message accordingly.
  //       let botResponse;
  //       if (graphData_unparsed.asstresponse === "Error: No context provided.") {
  //         // It's an error message string.
  //         botResponse = setBotResponse(graphData_unparsed.asstresponse);
  //       } else if (graphData_unparsed.asstresponse === "No changes mentioned") {
  //         botResponse = setBotResponse(graphData_unparsed.asstresponse);
  //       } else {
  //         // It's a valid object with circulars and referredDocuments.
  //         const graphData = JSON.parse(graphData_unparsed.asstresponse);
  //         const graphComponent = <Graph jsonData={graphData} />;
  //         //         const dotString = convertToDot(graphData);
  //         //         console.log(dotString)
  //         //         const graphComponent = (
  //         //           <Graphviz
  //         //   dot={dotString}
  //         //   options={{ height: 'auto', width: '80vh', fit: true, zoom: true }}
  //         //   style={{
  //         //     height: '60vh', // Responsive height based on the viewport height
  //         //     maxHeight: '500px', // Maximum height to ensure the graph is not too large
  //         //     minHeight: '300px', // Minimum height to ensure the graph is not too small
  //         //   }}
  //         // />
  //         //         );
  //         botResponse = setBotResponse(graphComponent, true);
  //       }
  //       // Set the messages with the new bot response.
  //       setMessages((prevMessages) => [...prevMessages, botResponse]);
  //     } else {
  //       console.log("function get called :")
  //       const assistantMessages = await response.json();
  //       console.log('Assistant Messages:', assistantMessages);
  //       const pdfName = assistantMessages['pdf_name'];
  //       console.log('this is pdf_name:', pdfName);
  //       const pdfLink = assistantMessages['pdf_link'];
  //       console.log('this is pdf_link:', pdfLink);
  //       const assistantResponse = assistantMessages['asstresponse'];
  //       const pageNum = assistantMessages['page_num'];
  //       console.log('this is page_number:', pageNum);
  //       const distance = assistantMessages['distance'];
  //       console.log('this is similarity score:', distance);
  //       // Construct assistant's response messages

  //       const pdf_name = [

  //         <a
  //           href="/tmp/pdf_name"
  //           onClick={(e) => openPdfInMinimizedWindow(e, "/tmp/pdf_name")}
  //         >
  //           pdf
  //         </a>

  //       ];


  //       let botResponse = {
  //         text: (
  //           <span>
  //             <div dangerouslySetInnerHTML={{ __html: assistantResponse }} />
  //             <br />
  //             {pdfLink ? (
  //               <div>
  //                 <table className="pdf-table">
  //                   <thead>
  //                     <tr>
  //                       <th>Sr. Number</th>
  //                       <th>PDF Name</th>
  //                       <th>Page Number</th>
  //                       <th>Date</th>
  //                     </tr>
  //                   </thead>
  //                   <tbody>
  //                     <tr>
  //                       <td>1</td>
  //                       <td>
  //                         <a
  //                           href={pdfLink[0]}
  //                           onClick={(e) => {
  //                             openPdfInMinimizedWindow(e, pdfLink[0]);
  //                           }}
  //                         >
  //                           {pdfName[0]}
  //                         </a>
  //                       </td>
  //                       <td>{pageNum[0]}</td>
  //                       <td>{distance[0]}</td>
  //                     </tr>
  //                     <tr>
  //                       <td>2</td>
  //                       <td>
  //                         <a
  //                           href={pdfLink[1]}
  //                           onClick={(e) => {
  //                             openPdfInMinimizedWindow(e, pdfLink[1]);
  //                           }}
  //                         >
  //                           {pdfName[1]}
  //                         </a>
  //                       </td>
  //                       <td>{pageNum[1]}</td>
  //                       <td>{distance[1]}</td>
  //                     </tr>
  //                     <tr>
  //                       <td>3</td>
  //                       <td>
  //                         <a
  //                           href={pdfLink[2]}
  //                           onClick={(e) => {
  //                             openPdfInMinimizedWindow(e, pdfLink[2]);
  //                           }}
  //                         >
  //                           {pdfName[2]}
  //                         </a>
  //                       </td>
  //                       <td>{pageNum[2]}</td>
  //                       <td>{distance[2]}</td>
  //                     </tr>
  //                     <tr>
  //                       <td>4</td>
  //                       <td>
  //                         <a
  //                           href={pdfLink[3]}
  //                           onClick={(e) => {
  //                             openPdfInMinimizedWindow(e, pdfLink[3]);
  //                           }}
  //                         >
  //                           {pdfName[3]}
  //                         </a>
  //                       </td>
  //                       <td>{pageNum[3]}</td>
  //                       <td>{distance[3]}</td>
  //                     </tr>
  //                   </tbody>
  //                 </table>
  //               </div>
  //             ) : null}
  //           </span>
  //         )
  //       };
  //       console.log('bot Messages:', botResponse);
  //       setMessages((prevMessages) => [...prevMessages, botResponse]);
  //       if (activeChatIndex !== null) {
  //         const updatedHistory = [...chatHistory];
  //         const updatedChat = updatedHistory[activeChatIndex];
  //         if (updatedChat && updatedChat.messages) {
  //           updatedChat.messages = [...updatedChat.messages, userMessage, botResponse];
  //           setChatHistory(updatedHistory);
  //           if (assistantMessages.chatId && assistantMessages.chatName) {
  //             const saveChatResponse = await fetch('/save_chat', {
  //               method: 'POST',
  //               headers: {
  //                 'Content-Type': 'application/json'
  //               },
  //               body: JSON.stringify({
  //                 chatId: assistantMessages.chatId,
  //                 chatName: assistantMessages.chatName,
  //                 messages: updatedChat.messages
  //               })
  //             });
  //             console.log('Chat saved:', saveChatResponse);
  //           }
  //         }
  //       }

  //       // setInputText('');
  //       scrollToBottom();
  //     }
  //   };
  // };

  const openPdfInMinimizedWindow2 = (pdfUrl) => {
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

  const parseDate = (dateString) => {
    if (dateString.includes('-')) {
      // Assume the date format in the CSV row is "d-m-yyyy"
      const [day, month, year] = dateString.split('-');
      return new Date(`${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`);
    } else {
      // Assume the date format is "yyyy"
      return parseInt(dateString);
    }
  };
  const handleCircularClick2 = (nodeId, nodeDate) => {
    const papaConfig = {
      complete: (results, file) => {
        if (results.errors.length === 0) {
          const parsedData = results.data;
          const prefixPath = 'Circular_Files'
          const nodeIDstrp = nodeId.trim()
          console.log(nodeId, 'This is the node id')
          // Find the index of the row where the "nodeId" matches the provided value
          const matchingRows = parsedData.filter((row) => row[0] === nodeIDstrp);

          if (matchingRows.length > 0) {
            matchingRows.forEach((row) => {
              console.log("Date", nodeDate)
              const rowDate = parseDate(row[3]); // Parse the date from the CSV row
              const providedDate = parseDate(nodeDate); // Parse the provided nodeDate
              console.log("rowDate", rowDate)
              console.log("providedDate", providedDate)
              // Check if the date in the fourth column (index 3) matches the provided nodeDate
              if (rowDate.getTime() === providedDate.getTime()) {
                // Extract the "File_Name" from the matching row
                const filename = row[1]; // Assuming "File_Name" is in the second column (index 1)
                const fileurl = `${prefixPath}/${filename}`;
  
                console.log('Filename for Node ID', nodeId, 'and Date', nodeDate, ':', filename, 'File path: ', fileurl);
                openPdfInMinimizedWindow2(fileurl);
              }
            });
          } else {
            console.log('Node ID not found in CSV data:', nodeId);
          }
        } else {
          console.error('Parsing Errors:', results.errors);
        }
      },
      download: true,
      error: (error, file) => {
        console.log('Error while parsing:', error, file);
      },
    };

    readString(csvFile, papaConfig);
    console.log(nodeId)
  };

  const handleCircularClick = (event, circularName, circularDate) => {
    event.preventDefault();

    fetch('/update-session', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ circularName, circularDate }),
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }
        return response.json();
      })
      .then(data => {

        console.log(data);
      })
      .catch(error => {
        console.error('There was a problem with your fetch operation:', error);
      });
  };

  const determineGroup = (doc) => {
    const label = doc.Nodelabel[0];

    if (label.toLowerCase().includes('circular')) {
      return 'group3'; 
    } else if (label.toLowerCase().includes('act')) {
      return 'group2';
    } else if (label.toLowerCase().includes('direction')) {
      return 'group1';
    } else {
      return 'group0'
    }
  };

  const handleTextToSpeech = async (text) => {
    if (!isPlaying) {
      setIsPlaying(true);
      console.log(isPlaying)
    
    try {
      const response = await fetch('https://api.openai.com/v1/audio/speech', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer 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',
        },
        body: JSON.stringify({
          input: text,
          model: 'tts-1',
          voice: 'alloy',
        }),
      });
  
      if (!response.ok) {
        throw new Error(`HTTP error! Status: ${response.status}`);
      }
  
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.startsWith('audio')) {
        // Handle audio response
        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);
        audio.play();
        audio.onended = () => setIsPlaying(false);
      } else {
        // Handle JSON response
        const data = await response.json();
        console.log('OpenAI API response:', data);
        setIsPlaying(false);
      }
    } catch (error) {
      console.error('Error occurred while converting text to speech:', error);
      setIsPlaying(false);
    }
  }
  };

  const handleRecordAndTranscribe = async () => {
    if (!isRecording) {
      setIsRecording(true);
  
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const mediaRecorder = new MediaRecorder(stream);
        const chunks = [];
  
        mediaRecorder.addEventListener("dataavailable", event => {
          chunks.push(event.data);
        });
  
        mediaRecorder.addEventListener("stop", async () => {
          const blob = new Blob(chunks, { type: 'audio/wav' });
  
        
          const formData = new FormData();
          formData.append('file', blob); 
          formData.append('model', 'whisper-1');
  
          try {
            const response = await fetch('https://api.openai.com/v1/audio/transcriptions', {
              method: 'POST',
              body: formData,
              headers: {
                'Authorization': 'Bearer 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',
              },
            });
  
            const data = await response.json();
            console.log("Response:", data); 
  
            if (data && data.text) {
              // setTranscript(data.text);
              setInputText(data.text)
              setChatPlaceholder("");
              console.log("Transcription:", data.text); 
            } else {
              console.log("No transcription data found in the response");
            }
          } catch (error) {
            console.error('Error transcribing speech:', error);
          }
        });
  
        mediaRecorder.start();
        setTimeout(() => {
          mediaRecorder.stop();
          setIsRecording(false);
        }, 5000); 
      } catch (error) {
        console.error('Error starting recording:', error);
        setIsRecording(false);
      }
    }
  };

  const Graph = ({ jsonData, title }) => {
    console.log("title",title)
    const graphRef = useRef(null);

    useEffect(() => {

      // Function to transform JSON data to Vis.js format
      const menu = document.querySelector(".custom-menu");
      const transformData = (data) => {
        const nodes = [];
        const edges = [];

        // Add main circular node
        if (data.circular && data.circular.length > 0) {
          nodes.push({
            id: data.circular[0].name,
            label: data.circular[0].name,
            title:`${data.circular[0].CurrSubject} - Date: ${data.circular[0].date}`,
            norm: data.circular[0].norm_name,
            date: data.circular[0].date,
            group: 'group3',
            shape: 'dot',
            font: {
              color: 'black'
            },
            physics: false
          });
          let nodeid = 0
          // Add referred document nodes and edges
          data.referredDocuments.forEach((doc, index) => {
            const groupId = determineGroup(doc);
            const uniqueId = doc.document + nodeid++;
            nodes.push({
              id: uniqueId,
              docid: doc.document,
              label: doc.document,
              norm: doc.norm_name,
              date : doc.date,
              title: `${doc.ReferredSubject} - Date: ${doc.date}`,
              shape: 'box',
              group: groupId,
              margin: 20,
              fixedsize: true,
            });

            let edge = {
              from: data.circular[0].name,
              to: uniqueId,
              label: data.relationship
            };

            if (data.relationship === 'refers to') {
              edge.title = doc.explanation;
            }

            edges.push(edge);
          });
        }

        return { nodes: new DataSet(nodes), edges: new DataSet(edges) };
      };

      const { nodes, edges } = transformData(jsonData);

      // Network configuration
      const data = { nodes, edges };
      const options = {
        groups: {
          group1: {
            color: { background: '#ef898e', border: 'black' },
          },
          group2: {
            color: { background: '#80f5a0', border: 'black' },
          },
          group3: {
            color: { background: '#8ed8f3', border: 'black' }
          },
          group0: {
            color: { background: '#FFFFED', border: 'black' }
          }
        },
        nodes: {
          font: {
            color: 'black',
            face: 'Roboto',
          },
          size: 40,
          borderWidth: 2,
          shadow: true,
          shapeProperties: {
            useBorderWithImage: true
          }
        },
        edges: {
          width: 2,
          shadow: true,
          color: {
            color: '#848484',
            highlight: '#848484',
            hover: '#848484',
          },
          font: {

            face: 'Roboto',
          },
          arrows: {
            to: { enabled: true, scaleFactor: 1, type: 'arrow' }
          }
        },
        layout: {
          improvedLayout: true,
          hierarchical: {
            enabled: false
          }
        },
        physics: {
          barnesHut: {
            gravitationalConstant: -50000,
            centralGravity: 0,
            springLength: 200
          },
          maxVelocity: 10,
          minVelocity: 0,
          wind: {
            x: 0,
            y: 0
          }
        },
        interaction: {
          hover: true,
          tooltipDelay: 200,
          hoverConnectedEdges: true
        }
      }; // You can add options here

      // Initialize network
      const network = new Network(graphRef.current, data, options);
      network.stabilize();

      network.on("hoverEdge", function (params) {
        var edgeId = params.edge;
        var edgeData = network.body.edges[edgeId];
        if (edgeData.options.label === 'makes changes to') {
          network.canvas.body.container.style.cursor = 'pointer';
        }
      });
      network.on("blurEdge", function () {
        network.canvas.body.container.style.cursor = 'default';
      });

      network.on("click", function (params) {
        if (params.nodes.length > 0) {
          const nodeId = params.nodes[0];
          const nodeLabel = nodes.get(nodeId).norm;
          const nodeDate = nodes.get(nodeId).date;
          console.log(nodeLabel)
          console.log(nodeDate)
          handleNodeClick(nodeLabel, nodeDate);
        } else if (params.edges.length > 0) {
          var edgeId = params.edges[0]; // get the id of the clicked edge
          var edge = network.body.edges[edgeId];
          var edgeLabel = edge.options.label;
          if (edgeLabel === "makes changes to") {
            var startNodeId = edge.from; // get the id of the start node
            var endNodeId = edge.to;
            var startNode = network.body.data.nodes.get(startNodeId.id); // get the start node object
            var endNode = network.body.data.nodes.get(endNodeId.id);
            var data = {
              startNode: startNode.norm,
              endNode: endNode.norm
            };
            console.log(data)

            // Send data to backend
            fetch('/explanation', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json'
              },
              body: JSON.stringify(data)
            })
              .then(response => response.json())
              .then(data => {
                console.log("this is different data", data);
                setModalData(data);
                setModalOpen(true);
              })
              .catch((error) => {
                console.error('Error:', error);
              });
          }
        }
      });

      network.on("oncontext", function (params) {
        params.event.preventDefault();

        // Display the context menu
        const nodeId = network.getNodeAt(params.pointer.DOM);
        const docid = nodes.get(nodeId).norm;
        const nodeDate = nodes.get(nodeId).date;
        console.log(docid, "This is the DOC id")
        // Only show the context menu if a node was clicked
        if (nodeId) {
          // Display the context menu
          handleCircularClick(params.event, docid, nodeDate);
          menu.style.display = 'block';

          // Get the bounding rectangle of the graph container
          const x = params.event.clientX;
          const y = params.event.clientY;

          // Position the context menu
          menu.style.top = `${y}px`;
          menu.style.left = `${x}px`;


          // Add your custom logic here
        }


        // Add your custom logic here
      });

      document.getElementById('menu-option1').addEventListener('click', function () {
        console.log('Option 1 clicked');
        setInputText('/references')
        // Add your custom logic here
        menu.style.display = 'none';
      });

      document.getElementById('menu-option2').addEventListener('click', function () {
        console.log('Option 2 clicked');
        setInputText('/changes')
        // Add your custom logic here
        menu.style.display = 'none';
      });

      // document.getElementById('menu-option3').addEventListener('click', function() {
      //   console.log('Option 3 clicked');
      //   setInputText('/relevance')
      //   // Add your custom logic here
      //   menu.style.display = 'none';
      // });

      document.getElementById('menu-option4').addEventListener('click', function () {
        console.log('Option 4 clicked');
        setInputText('/action')
        // Add your custom logic here
        menu.style.display = 'none';
      });

      // Hide context menu when clicking anywhere else
      document.addEventListener('click', function (event) {
        if (event.target.closest('.custom-menu') === null) {
          menu.style.display = 'none';
        }
      });


    }, [jsonData,title]); // Make sure to include jsonData in the dependency array

    return (
      <div style={{ display: 'flex', justifyContent: 'center', flexDirection: 'column', alignItems: 'flex-start', height: '100%', width: '985px', transform: "none", transition: "none", overflow: "hidden" }}>
        {/* <div style={{ marginBottom: '20px', textAlign: 'left', padding: '10px', borderRadius: '5px', width: '300px' }}>
      <ul style={{marginBottom: '5px' }}>
        <li>Hover over nodes and edges for more information</li>
        <li>Right click for more information</li>
        <li>Left click to open PDF</li>
      </ul>
      </div> */}
       {title && <h2 style={{ marginBottom: '20px' }}>{title}</h2>}
        <div ref={graphRef} style={{ width: '100%', height: '600px' }} />
        <div class="custom-menu">
          <p id="menu-option1">/references</p>
          <p id="menu-option2">/changes</p>
          {/* <p id="menu-option3">/relevance</p> */}
          <p id="menu-option4">/action</p>
        </div>
      </div>

    );
  };

  const handleNodeClick = (nodeId, nodeDate) => {
    const papaConfig = {
      complete: (results, file) => {
        if (results.errors.length === 0) {
          const parsedData = results.data;
          const prefixPath = 'Circular_Files'
          // Find the index of the row where the "nodeId" matches the provided value
          console.log(nodeId, "Circular number")
          console.log(nodeDate, "nodeDate")
          const nodeIdWithHyphen = nodeId.replace(/–/g, '-');
          console.log(nodeIdWithHyphen, 'with hyphen')
          let parsedNodeDate;
          if (nodeDate && nodeDate.toLowerCase() !== 'none') {
            parsedNodeDate = parseDate(nodeDate);
          } else {
            parsedNodeDate = null; // Set parsedNodeDate to null if nodeDate is falsy or 'none'
          }

          // const rowIndex = parsedData.findIndex((row) => row[2] === nodeId);
          const matchingRowIndices = [];
          
          parsedData.forEach((row, index) => {
            if (row && row[2]) {
              const rowDate = row[3];
          
              if (rowDate && rowDate.toLowerCase() !== 'none') {
                const parsedRowDate = parseDate(rowDate);
          
                if (parsedNodeDate === null) {
                  // If nodeDate is falsy or 'none', match only based on nodeId or nodeIdWithHyphen
                  if (row[2] === nodeId) {
                    matchingRowIndices.push(index);
                  } else if (row[2].includes(nodeIdWithHyphen)) {
                    matchingRowIndices.push(index);
                  }
                } else {
                  // Match based on nodeId or nodeIdWithHyphen, and date comparison
                  if (row[2] === nodeId && parsedRowDate.getTime() === parsedNodeDate.getTime()) {
                    matchingRowIndices.push(index);
                  } else if (row[2].includes(nodeIdWithHyphen) && parsedRowDate.getTime() === parsedNodeDate.getTime()) {
                    matchingRowIndices.push(index);
                  }
                }
              } else {
                // If row[3] is falsy or 'none', skip date comparison
                if (row[2] === nodeId) {
                  matchingRowIndices.push(index);
                } else if (row[2].includes(nodeIdWithHyphen)) {
                  matchingRowIndices.push(index);
                }
              }
            }
          });

          if (matchingRowIndices.length > 0) {
            matchingRowIndices.forEach(rowIndex => {
              const filename = parsedData[rowIndex][1];
              const fileurl = `${prefixPath}/${filename}`;
              console.log('Filename for Node ID', nodeId, ':', filename, 'File path: ', fileurl);
              openPdfInMinimizedWindow2(fileurl);
            });
          } else {
            console.log('Node ID not found in CSV data:', nodeId);
          }
        } else {
          console.error('Parsing Errors:', results.errors);
        }
      },
      download: true,
      error: (error, file) => {
        console.log('Error while parsing:', error, file);
      },
    };

    readString(csvFile, papaConfig);
    console.log(nodeId)
  };

  // function simulateClick() {
  //   const btn_element = document.getElementById("autoclick")
  //   let click_event = new MouseEvent("click", {
  //     bubbles: true,
  //     cancelable: true,
  //     view: window,
  //   });
  //   btn_element.dispatchEvent(click_event);
  // }

  const mouseClickEvents = ['mousedown', 'click', 'mouseup'];
  function simulateMouseClick(element){
    console.log(element.className, "Class Name mousce click")
    mouseClickEvents.forEach(mouseEventType =>
      element.dispatchEvent(
        new MouseEvent(mouseEventType, {
            view: window,
            bubbles: true,
            cancelable: true,
            buttons: 1
        })
      )
    );
  }
  // This function converts the JSON data to DOT format.
  function convertToDot(data) {
    let dot = `digraph G {
      node [shape=rectangle, color="#F0F8FF", fontname="Helvetica"];
      edge [color="#A9A9A9", fontname="Helvetica"];
      "${data.circular[0].name}" [label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0"><TR><TD HREF="file:/home/ubuntu/pdf/0.pdf">${data.circular[0].name}</TD></TR></TABLE>>, style=filled, color=lightblue, tooltip="${data.circular[0].CurrSubject + ' - Date: ' + data.circular[0].date}"];\n`;

    for (let doc of data.referredDocuments) {
      dot += `    "${doc.document}" [label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0"><TR><TD HREF="www.google.com">${doc.document}</TD></TR></TABLE>>, tooltip="${doc.ReferredSubject + ' - Date: ' + doc.date}", style=filled] \n`;
      dot += `    "${data.circular[0].name}" -> "${doc.document}" [label="${data.relationship}", labeltooltip="${doc.specificPart}", headtooltip="${doc.explanation}"]\n`;
    }

    dot += '}';
    return dot;
  }

  // This function sets the bot response for errors or success.
  function setBotResponse(content, isGraph = false) {
    return {
      text: (

        <div style={{
          border: '1px solid #ddd',
          borderRadius: '4px',
          overflow: 'hidden', // Use 'auto' if you want to allow scrolling
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
          maxWidth: '90vw', // The graph can now go up to 90% of the viewport width
          width: '100%', // The div will take the full width of its container
          margin: '20px auto', // Centers the div on the page with some margin from the top and bottom
          padding: '10px', // Optional: adds some space inside the div, around the Graphviz component
          backgroundColor: '#fff', // Optional: sets a background color for the div that contains the graph
        }}>
          {content}
        </div>
      ),
      isGraph: isGraph,
    };
  }

  // const handleInputKeyDown = (event) => {
  //   if (event.key === 'Enter') {
  //     console.log("getting called ")
  //     handleSendMessage();

  //   }
  // };
  // const handleInputKeyDown = (event) => {
  //   if (event.key === 'Enter') {
  //     if (suggestionsVisible && suggestionIndexRef.current !== -1) {
  //       event.preventDefault();
  //       handleSuggestionClick(suggestions[suggestionIndexRef.current]);
  //       setSuggestionsVisible(false);
  //       suggestionIndexRef.current = -1;
  //     } else {
  //       handleSendMessage();
  //     }
  //   } else if (event.key === 'ArrowUp') {
  //     event.preventDefault();
  //     suggestionIndexRef.current = Math.max(0, suggestionIndexRef.current - 1);
  //   } else if (event.key === 'ArrowDown') {
  //     event.preventDefault();
  //     suggestionIndexRef.current = Math.min(suggestions.length - 1, suggestionIndexRef.current + 1);
  //   }
  // };
  
  const handleInputKeyDown = (event) => {
    if (event.key === 'Enter') {
      if (suggestionsVisible && selectedSuggestionIndex !== -1) {
        event.preventDefault();
        handleSuggestionClick(suggestions[selectedSuggestionIndex]);
        setSuggestionsVisible(false);
        setSelectedSuggestionIndex(-1);
      } else {
        handleSendMessage();
      }
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setSelectedSuggestionIndex((prevIndex) => Math.max(0, prevIndex - 1));
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      setSelectedSuggestionIndex((prevIndex) => Math.min(suggestions.length - 1, prevIndex + 1));
    }
  };
  
  const handleNewChat = async () => {
    try {
      if (messages.length > 0) {
        let saveChatResponse = null;
        if (activeChatIndex !== null) {
          const updatedHistory = [...chatHistory];
          const updatedChat = updatedHistory[activeChatIndex];

          if (updatedChat && updatedChat.id && updatedChat.name) {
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



        const getResponse = await fetch('/get_response', {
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
          body: JSON.stringify({ chatId, chatName }),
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
  const openPdfInMinimizedWindow3 = (htmlContent) => {
    const screenWidth = window.screen.availWidth;
    const screenHeight = window.screen.availHeight;
  
    const windowWidthPercentage = 60;
    const windowHeightPercentage = 60;
  
    const windowWidth = (screenWidth * windowWidthPercentage) / 100;
    const windowHeight = (screenHeight * windowHeightPercentage) / 100;
  
    const topPosition = screenHeight / 2 - windowHeight / 2;
    const leftPosition = screenWidth / 2 - windowWidth / 2;
  
    const newWindow = window.open(
      '',
      '_blank',
      `width=${windowWidth}, height=${windowHeight}, top=${topPosition}, left=${leftPosition}`
    );
  
    if (newWindow) {
      newWindow.focus();
      newWindow.document.write(htmlContent);
      newWindow.document.close();
    }
  };
  
  const handleUserOptionClick = async (option) => {
    console.log(option); 
    switch (option) {
      case 'Profile':
        console.log('Profile clicked');
        window.location.href = '/profile';
        break;
      case 'Logout':
        console.log('Logout clicked'); 
        try {
          const response = await fetch('/logout', {
            method: 'GET', 
            credentials: 'include', 
          });
          if (response.ok) {
            window.location.href = '/';
          } else {
            console.error('Logout failed:', response);
          }
        } catch (error) {
          console.error('There was an error logging out', error);
        }
        break;
        case 'Generate Token':
          console.log('Generate Token clicked');
          fetch('/generate_token', {
            method: 'POST', 
            credentials: 'include', 
            headers: {
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({})
          })
          .then(response => response.json())
          .then(data => {
            const token = data.token;
            const htmlContent = `
              <!DOCTYPE html>
              <html lang="en">
              <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Token</title>
                <style>
                  body {
                    font-family: Arial, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: #f8f9fa;
                  }
                  h1 {
                    margin-top: 0;
                  }
                </style>
              </head>
              <body>
                <h1>Token</h1>
                <p>${token}</p>
                <p>Please copy this token as it won't be visible afterwards.</p>
              </body>
              </html>
            `;
            openPdfInMinimizedWindow3(htmlContent);
          })
          .catch(error => {
            console.error('Failed to generate token:', error);
          });
          break;
        
      case 'Sidebar Toggle':
        console.log('Sidebar Toggle clicked');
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
    suggestionIndexRef.current = -1;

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
        <span style={{ color: "#4FC2C9" }}>Compli</span><span style={{ color: "#000" }}>eaze</span>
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
                  <button className="delete-button" onClick={(event) => handleDeleteChat(index, event)}>
                    <FontAwesomeIcon icon={faTrash} />
                  </button>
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
        <button id="profile-btn" className="user-profile-button" type="button" onClick={toggleUserProfileDropdown}>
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
            <div onClick={() => handleUserOptionClick('Generate Token')}>Generate Token</div>
            <div onClick={() => handleUserOptionClick('Sidebar Toggle')}>Sidebar Toggle</div>
          </div>
        )}
      </div>
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} data={modalData} />
      <div className={`chat-content ${isDarkMode ? 'dark-mode' : 'light-mode'}`}>
        <div className="header-buttons">
          <button className="clear-chat-button" onClick={() => { setResponseData([]); setMessages([]); }}>
            Clear Chat
          </button>
          <button id ="newchat" className="new-chat-button" onClick={handleNewChat}>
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
        {isLoading && (
            <div className="loader-container">
              <div className="loader"></div>
            </div>
          )}
        <div className="input-box-container">
        <button
        onClick={handleRecordAndTranscribe}
        disabled={isRecording}
        className="microphone-button"
      >
         <FontAwesomeIcon icon={isRecording ? faCircleNotch : faMicrophone} spin={isRecording} />
      </button>
          <input
            ref={inputRef}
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
                    className={`suggestion-item ${index === selectedSuggestionIndex ? 'selected-suggestion' : ''}`}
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
          <button id="autoclick" onClick={handleSendMessage} className="send-button">
            <div className="send-button-image">
              <img src={process.env.PUBLIC_URL + '/paper-plane.png'} alt="User Profile" />
            </div>
          </button>
        </div>
      </div>
      <div className="bottom-left-secton">
        {/* <p className="bottom-left-text">Powered By</p> */}
        <a href="https://aws.amazon.com/what-is-cloud-computing" target="_blank" rel="noopener noreferrer">
          <img src="https://d0.awsstatic.com/logos/powered-by-aws.png" alt="Powered by AWS Cloud Computing" className="bottom-left-imge" />
        </a>

      </div>
    </div>
//  <script>
//     if (typeof cir_number  !== 'undefined'){
//       document.getElementById("autoclick").click()} </script>
  );

};



export default ChatUI;
