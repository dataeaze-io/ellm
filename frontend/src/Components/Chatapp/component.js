import React from 'react';
// import setBotResponse from './Chat.js';
import Graph from './Chat.js';
import setMessages from './Chat.js'
import ComplianceMessages from './Chat.js'
import DataGrid from './Chat.js'
import CustomCell from './Chat.js'
import CustomToolbar from './Chat.js'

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

class DzUiComponent extends React.Component {

  prevMessages = "";

  constructor() {
    super();
    if (this.constructor === DzUiComponent) {
      throw new Error("Abstract classes can't be instantiated.");
    }
  }

  render(response) {
    return response;
    // throw new Error("Method 'render()' must be implemented.");
  }
  
}

export class DzGraphUiComponent extends DzUiComponent {

  async render(response) {
    const graphData_unparsed = await response.json();

    let botResponse = "";
    if (graphData_unparsed.asstresponse === "Error: No context provided.") {
      botResponse = setBotResponse(graphData_unparsed.asstresponse);
    } else if (graphData_unparsed.asstresponse === "No changes mentioned") {
      botResponse = setBotResponse(graphData_unparsed.asstresponse);
    } else {
      try {
        const graphData = JSON.parse(graphData_unparsed.asstresponse);
        const graphComponent = <Graph jsonData={graphData} />;
        botResponse = setBotResponse(graphComponent, true);
      } catch (error) {
        botResponse = setBotResponse("Error parsing graph data.");
      }
    }
    // setMessages((prevMessages) => [...prevMessages, botResponse]);
  }
}

export class DzActionUiComponent extends DzUiComponent {
  async render(response) {
    const actionCirculars = await response.json();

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
    // setMessages((prevMessages) => [...prevMessages, botResponse]);
  }
}

// export class DzReferencesUiComponent extends DzUiComponent {
//   async transform(response) {
//     const graphData_unparsed = await response.json();

//     let botResponse;
//     if (graphData_unparsed.asstresponse === "Error: No context provided.") {
//       botResponse = setBotResponse(graphData_unparsed.asstresponse);
//     } else if (graphData_unparsed.asstresponse === "No relationships for this document") {
//       botResponse = setBotResponse(graphData_unparsed.asstresponse);
//     } else {
//       try {
//         const graphData = JSON.parse(graphData_unparsed.asstresponse);
//         console.log("graphdata", graphData)
//         const graphComponent = <Graph jsonData={graphData} />;
//         console.log("graphComponent", graphComponent)
//         botResponse = setBotResponse(graphComponent, true);
//         console.log("botresponse", botResponse)
//         return botResponse;
//       } catch (error) {
//         console.log("Error in component")
//         console.log(error)
//         botResponse = setBotResponse("Error parsing graph data.");
//         return "";
//       }
//     }
//     // setMessages((prevMessages) => [...prevMessages, botResponse]);
//     // console.log(setMessages)
//   }
// }

export class DzReferencesUiComponent extends DzUiComponent {
  constructor(){
    super();
  }
  async transform(response) {
    try {
      const graphData_unparsed = await response.json();

      let botResponse;
      if (graphData_unparsed.asstresponse === "Error: No context provided.") {
        botResponse = setBotResponse(graphData_unparsed.asstresponse);
      } else if (graphData_unparsed.asstresponse === "No relationships for this document") {
        botResponse = setBotResponse(graphData_unparsed.asstresponse);
      } else {
        const graphData = JSON.parse(graphData_unparsed.asstresponse);
        console.log("graphdata", graphData)
        const graphComponent = <Graph jsonData={graphData} />;
        console.log("graphComponent", graphComponent)
        botResponse = setBotResponse(graphComponent, true);
        console.log("botresponse", botResponse)
      }
      return botResponse;
    } catch (error) {
      console.log("Error in component")
      console.log(error)
      return setBotResponse("Error parsing graph data.");
    }
  }
}

class DzTableComponent extends DzUiComponent {
  async render(response) {
    const circular_list = ComplianceMessages['circular_list'];
    const date = ComplianceMessages['date_list'];
    const title = ComplianceMessages['title_list'];
    const deadline = ComplianceMessages['deadline_list'];
    const status = ComplianceMessages['status_list'];
    const recipients = ComplianceMessages['recipient_list'];
    const sender = ComplianceMessages['sender_list'];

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
    // setMessages((prevMessages) => [...prevMessages, botResponse]);
  }
}
