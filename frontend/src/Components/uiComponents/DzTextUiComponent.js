// import DzUiComponent from './DzUiComponent';
// import ReactMarkdown from 'react-markdown';


// const [messages, setMessages] = useState([]);
// const [isLoading, setLoading] = useState(false);
// function setBotResponse(content, isGraph = false) {
//     return {
//       text: (

//         <div style={{
//           border: '1px solid #ddd',
//           borderRadius: '4px',
//           overflow: 'hidden', 
//           boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
//           maxWidth: '90vw', 
//           width: '100%', 
//           margin: '20px auto', 
//           padding: '10px', 
//           backgroundColor: '#fff', 
//         }}>
//           {content}
//         </div>
//       ),
//       isGraph: isGraph,
//     };
//   }
// class DzTextUiComponent extends DzUiComponent {
//   constructor() {
//     super();
//   }

//   async transform(res) {
//     try {
//       const content = res['content'];
//       const asstResponse = content['asstresponse'];

//       console.log(`asstResponse ${asstResponse}`);

//       let botResponse = {};
//       if (asstResponse.includes('<script')) {
//         const scriptUrlRegex = /<script.*?src=["'](.*?)["']/;
//         const match = asstResponse.match(scriptUrlRegex);
//         if (match) {
//           const scriptUrl = match[1];
//           const proxyUrl = 'https://cors.bridged.cc/';
//           const response = await fetch(proxyUrl + scriptUrl);
//           const scriptContent = await response.text();

//           botResponse = {
//             text: (
//               <span>
//                 <ReactMarkdown>{scriptContent}</ReactMarkdown>
//               </span>
//             ),
//           };
//         } else {
//           console.error('Script URL not found in the response');
//           botResponse = {
//             text: (
//               <span>
//                 <div dangerouslySetInnerHTML={{ __html: asstResponse }} />
//               </span>
//             ),
//           };
//         }
//       } else {
//         console.error("Gist file not found");
//         botResponse = {
//           text: (
//             <span>
//               <div dangerouslySetInnerHTML={{ __html: asstResponse }} />
//             </span>
//           ),
//         };
//       }
//       setMessages((prevMessages) => [...prevMessages, botResponse]);
//       setLoading(false);
//     } catch (error) {
//       console.error("Error in transforming search UI component:", error);
//       return setBotResponse("Error: Failed to process response data.");
//     }
//   }
// }

// export default DzTextUiComponent;
