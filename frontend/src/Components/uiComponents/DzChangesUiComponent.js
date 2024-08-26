import DzUiComponent from './DzUiComponent';
import { ChatUI } from '../Chatapp/Chat';
import {Graph} from './Graph'


      
export class DzChangesUiComponent extends DzUiComponent {
  constructor() {
    super();
  }

  transform(response) {
    const graphData_unparsed = response['content'];
    console.log(graphData_unparsed);
    let botResponse = "";
    const chatUIInstance = ChatUI();
    if (graphData_unparsed.asstresponse === "Error: No context provided.") {
      botResponse = chatUIInstance.setBotResponse(graphData_unparsed.asstresponse);
    } else if (graphData_unparsed.asstresponse.includes("No changes found")) {
      botResponse = chatUIInstance.setBotResponse("No changes for this document");
    } else {
      try {
        const graphData = JSON.parse(graphData_unparsed.asstresponse);
        const title = `Changes made by Circular No. ${graphData.circular[0].name}`;
        const graphComponent = <Graph title={title} jsonData={graphData} />;
        botResponse = chatUIInstance.setBotResponse(graphComponent, true);
      } catch (error) {
        botResponse = chatUIInstance.setBotResponse("No changes for this document");
        console.log(error);
      }
    }

    chatUIInstance.setMessages((prevMessages) => [...prevMessages, botResponse]);
    chatUIInstance.setLoading(false);
  }
}

export default DzChangesUiComponent;
